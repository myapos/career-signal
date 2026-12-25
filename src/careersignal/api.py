"""Local market API with optional operator-controlled refresh."""

import asyncio
import logging
import os
import re
import secrets
import threading
import time
from collections.abc import AsyncIterator, Iterator, Mapping
from contextlib import asynccontextmanager, contextmanager, suppress
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
import psycopg
from authlib.integrations.base_client.errors import (
    OAuthError,
)
from fastapi import (
    Body,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
)
from fastapi.responses import RedirectResponse, Response
from psycopg import Connection
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)
from starlette.middleware.sessions import SessionMiddleware

from careersignal.candidate_auth import (
    AuthConfigurationError,
    GoogleAuthSettings,
    google_auth_settings,
    google_oauth,
    require_csrf,
    session_account_id,
)
from careersignal.candidate_documents import (
    CandidateDocumentError,
    fictional_document_text,
)
from careersignal.candidate_profile import (
    CandidateDraft,
    fictional_candidate_preview,
)
from careersignal.candidate_profile_repository import (
    account_exists,
    create_or_get_account,
    delete_account,
    get_profile,
    save_profile,
)
from careersignal.candidate_skill_catalog import CANDIDATE_SKILL_CATALOG
from careersignal.cv_import import preview_cv
from careersignal.cv_worker import MAX_FILE
from careersignal.data_quality import quality_report
from careersignal.llm_gateway import (
    CloudflareSettings,
    GenerationUnavailable,
    OpenRouterSettings,
    plan_job_search,
)
from careersignal.provider_status import ATTRIBUTION, provider_status
from careersignal.read_models import (
    SALARY_SAMPLE_MINIMUM,
    JobFilters,
    count_current_jobs,
    current_career_guidance,
    current_career_roles,
    current_jobs,
    current_skill_investment,
    current_skill_matches,
    eligibility_options,
    job_detail,
    market_breakdowns,
    market_salary_groups,
    market_skill_relationships,
)
from careersignal.refresh import RefreshCoordinator, RefreshRun


async def scheduled_refresh(
    coordinator: RefreshCoordinator,
    interval: int,
) -> None:
    """Start a batch each interval and skip ticks while a batch is active."""
    while True:
        await asyncio.sleep(interval)
        coordinator.start(uuid4())


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Start local refresh state and stop scheduling on shutdown."""
    url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    keywords = os.getenv("CAREERSIGNAL_JOOBLE_KEYWORDS", "FastAPI")
    interval = (
        int(os.getenv("CAREERSIGNAL_REFRESH_INTERVAL_SECONDS", "0"))
        if url
        else 0
    )
    if interval < 0:
        raise ValueError("Refresh interval must be zero or positive")
    coordinator = RefreshCoordinator(url, keywords) if url else None
    application.state.refresh = coordinator
    scheduler = (
        asyncio.create_task(scheduled_refresh(coordinator, interval))
        if coordinator and interval
        else None
    )
    try:
        yield
    finally:
        if scheduler:
            scheduler.cancel()
            with suppress(asyncio.CancelledError):
                await scheduler
        if coordinator:
            await asyncio.to_thread(coordinator.close)


app = FastAPI(title="CareerSignal", lifespan=lifespan)
logger = logging.getLogger("uvicorn.error")
Database = Connection[tuple[object, ...]]
configured_session_secret = os.getenv("CAREERSIGNAL_SESSION_SECRET")
session_secret = configured_session_secret or secrets.token_urlsafe(nbytes=32)
cookie_secure = (
    os.getenv("CAREERSIGNAL_SESSION_COOKIE_SECURE", "false").strip().casefold()
)
if cookie_secure not in {"true", "false"}:
    raise ValueError(
        "CAREERSIGNAL_SESSION_COOKIE_SECURE must be true or false"
    )
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    session_cookie="careersignal_session",
    max_age=43_200,
    same_site="lax",
    https_only=cookie_secure == "true",
)


def read_database() -> Iterator[Database]:
    """Open one read-only database transaction for a request."""
    url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    if not url:
        raise HTTPException(503, "Database configuration is missing")
    try:
        with psycopg.connect(url, connect_timeout=3) as connection:
            connection.execute(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )
            connection.execute("SET LOCAL statement_timeout = '5s'")
            yield connection
    except psycopg.Error as error:
        logger.warning(
            "Database read failed (sqlstate=%s)",
            error.sqlstate or "unavailable",
        )
        detail = "Database read unavailable"
        if error.sqlstate in {"42P01", "42703"}:
            detail = "Database schema is outdated. Apply the local migrations."
        elif error.sqlstate == "42501":
            detail = "Database role is missing read access."
        raise HTTPException(503, detail) from None


ReadDatabase = Annotated[Database, Depends(read_database)]


def write_database() -> Iterator[Database]:
    """Open one bounded write transaction for a request."""
    url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    if not url:
        raise HTTPException(503, "Database configuration is missing")
    try:
        with psycopg.connect(url, connect_timeout=3) as connection:
            connection.execute("SET LOCAL statement_timeout = '5s'")
            yield connection
    except psycopg.Error as error:
        logger.warning(
            "Database write failed (sqlstate=%s)",
            error.sqlstate or "unavailable",
        )
        detail = "Database write unavailable"
        if error.sqlstate in {"42P01", "42703"}:
            detail = "Database schema is outdated. Apply the local migrations."
        elif error.sqlstate == "42501":
            detail = "Database role is missing write access."
        raise HTTPException(503, detail) from None


WriteDatabase = Annotated[Database, Depends(write_database)]


def authenticated_read_database(request: Request) -> Iterator[Database]:
    """Require sign-in before opening a profile read transaction."""
    if session_account_id(request, configured_google_auth()) is None:
        raise HTTPException(401, "Sign in to access your local profile.")
    yield from read_database()


CandidateReadDatabase = Annotated[
    Database, Depends(authenticated_read_database)
]


def authenticated_write_database(request: Request) -> Iterator[Database]:
    """Require sign-in before opening a profile write transaction."""
    if session_account_id(request, configured_google_auth()) is None:
        raise HTTPException(401, "Sign in to access your local profile.")
    yield from write_database()


CandidateWriteDatabase = Annotated[
    Database, Depends(authenticated_write_database)
]


def configured_google_auth() -> GoogleAuthSettings | None:
    """Load auth settings and surface partial local configuration."""
    try:
        return google_auth_settings()
    except AuthConfigurationError as error:
        raise HTTPException(503, str(error)) from error


def disable_response_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def require_current_account(database: Database, request: Request) -> UUID:
    """Verify that the session's local account has not been deleted."""
    account_id = session_account_id(request, configured_google_auth())
    if account_id is None or not account_exists(database, account_id):
        request.session.clear()
        raise HTTPException(401, "Sign in to access your local profile.")
    return account_id


class CandidateCareerRole(BaseModel):
    """A current role group with description evidence coverage."""

    value: str
    label: str
    jobs: int
    covered_jobs: int
    oldest_observation: datetime
    latest_observation: datetime


class CandidateCareerSkillSource(BaseModel):
    """An attributed current listing supporting one role skill."""

    title: str
    source_url: str
    provider_id: str
    observed_at: datetime
    attribution: str = ""


class CandidateCareerSkill(BaseModel):
    """Distinct-job counts and source examples for a role skill."""

    label: str
    jobs: int
    required_jobs: int
    preferred_jobs: int
    selected: bool
    examples: list[CandidateCareerSkillSource]


class CandidateCareerPath(BaseModel):
    """A role's evidence-backed skill profile."""

    value: str
    label: str
    jobs: int
    covered_jobs: int
    oldest_observation: datetime
    latest_observation: datetime
    skills: list[CandidateCareerSkill]


class CandidateCareerGuidance(BaseModel):
    """Compared paths with explainable skill evidence."""

    roles: list[CandidateCareerPath]


class CandidateCareerGuidanceRequest(BaseModel):
    """Selected candidate skills and up to three current role groups."""

    skills: list[str] = Field(
        min_length=1, max_length=len(CANDIDATE_SKILL_CATALOG)
    )
    roles: list[Annotated[str, Field(min_length=1, max_length=400)]] = Field(
        min_length=1, max_length=3
    )

    @field_validator("roles")
    @classmethod
    def reject_null_role_characters(cls, roles: list[str]) -> list[str]:
        if any("\x00" in role for role in roles):
            raise ValueError(
                "Candidate roles must not contain null characters."
            )
        return roles


class CandidateProfileData(BaseModel):
    """Structured, locally persisted candidate profile fields."""

    skills: list[str] = Field(
        default_factory=list, max_length=len(CANDIDATE_SKILL_CATALOG)
    )
    experience: str = Field(default="", max_length=5000)
    experience_years: Annotated[
        int | None, Field(strict=True, ge=0, le=60)
    ] = None
    seniority: Literal[
        "",
        "entry",
        "junior",
        "mid",
        "senior",
        "lead",
        "principal",
        "executive",
    ] = ""
    domain: str = Field(default="", max_length=500)
    goals: str = Field(default="", max_length=5000)
    location: str = Field(default="", max_length=120)
    work_policy: Literal["", "remote", "hybrid", "onsite"] = ""
    employment_type: Literal[
        "",
        "full_time",
        "part_time",
        "contract",
        "freelance",
        "internship",
        "temporary",
    ] = ""

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, skills: list[str]) -> list[str]:
        if len(skills) != len(set(skills)):
            raise ValueError("Skill selections must be unique.")
        if any(skill not in CANDIDATE_SKILL_CATALOG for skill in skills):
            raise ValueError("Choose recognized skill labels.")
        return skills

    @field_validator("experience_years", mode="before")
    @classmethod
    def normalize_empty_experience_years(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("experience", "domain", "goals", "location")
    @classmethod
    def reject_null_characters(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("Text fields must not contain null characters.")
        return value


@app.get("/api/v1/auth/session")
def auth_session(request: Request, response: Response) -> dict[str, object]:
    """Report sign-in availability and the current same-origin CSRF token."""
    disable_response_cache(response)
    settings = configured_google_auth()
    enabled = settings is not None
    if not enabled:
        request.session.clear()
    account_id = session_account_id(request, settings)
    csrf_token = request.session.get("csrf_token")
    return {
        "enabled": enabled,
        "authenticated": account_id is not None,
        "email": settings.allowed_email if settings and account_id else None,
        "csrf_token": (
            csrf_token if account_id and isinstance(csrf_token, str) else None
        ),
    }


@app.get("/api/v1/auth/google")
async def google_login(request: Request) -> Response:
    """Start Google's server-side OIDC authorization-code flow."""
    settings = configured_google_auth()
    if settings is None:
        raise HTTPException(503, "Google sign-in is not configured.")
    client = google_oauth(settings).create_client("google")
    if client is None:
        raise HTTPException(503, "Google sign-in is unavailable.")
    response = await client.authorize_redirect(request, settings.redirect_uri)
    if not isinstance(response, Response):
        raise HTTPException(503, "Google sign-in is unavailable.")
    disable_response_cache(response)
    return response


@app.get("/api/v1/auth/google/callback")
async def google_callback(
    request: Request, database: WriteDatabase
) -> RedirectResponse:
    """Verify Google's OIDC response and establish a local session."""
    settings = configured_google_auth()
    if settings is None:
        raise HTTPException(503, "Google sign-in is not configured.")
    client = google_oauth(settings).create_client("google")
    if client is None:
        raise HTTPException(503, "Google sign-in is unavailable.")
    try:
        token = await client.authorize_access_token(request)
    except OAuthError:
        raise HTTPException(
            401, "Google sign-in could not be verified."
        ) from None
    userinfo = token.get("userinfo")
    if not isinstance(userinfo, Mapping):
        raise HTTPException(401, "Google sign-in could not be verified.")
    subject = userinfo.get("sub")
    email = userinfo.get("email")
    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 255
        or not isinstance(email, str)
        or userinfo.get("email_verified") is not True
        or email.strip().casefold() != settings.allowed_email
    ):
        raise HTTPException(403, "This Google account is not authorized.")
    account_id = create_or_get_account(database, subject)
    request.session.clear()
    request.session["verified_email"] = settings.allowed_email
    request.session["candidate_account_id"] = str(account_id)
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    response = RedirectResponse(
        f"{settings.web_origin}/candidate", status_code=303
    )
    disable_response_cache(response)
    return response


@app.post("/api/v1/auth/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> None:
    """End the local browser session after CSRF validation."""
    require_csrf(request, x_csrf_token)
    request.session.clear()
    response.status_code = 204
    disable_response_cache(response)


@app.get("/api/v1/candidate/profile/skills")
def candidate_profile_skills() -> list[str]:
    """List skills available for explicit candidate profile selection."""
    return list(CANDIDATE_SKILL_CATALOG)


@app.get(
    "/api/v1/candidate/profile",
    response_model=CandidateProfileData | None,
)
def candidate_profile(
    request: Request, response: Response, database: CandidateReadDatabase
) -> CandidateProfileData | None:
    """Return only the signed-in account's locally saved profile."""
    disable_response_cache(response)
    account_id = require_current_account(database, request)
    profile = get_profile(database, account_id)
    return CandidateProfileData.model_validate(profile) if profile else None


@app.put(
    "/api/v1/candidate/profile",
    response_model=CandidateProfileData,
)
def save_candidate_profile(
    profile: CandidateProfileData,
    request: Request,
    response: Response,
    database: CandidateWriteDatabase,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> CandidateProfileData:
    """Save reviewed structured fields for the signed-in local account."""
    disable_response_cache(response)
    require_csrf(request, x_csrf_token)
    account_id = require_current_account(database, request)
    saved = save_profile(database, account_id, profile.model_dump())
    return CandidateProfileData.model_validate(saved)


@app.delete("/api/v1/candidate/profile", status_code=204)
def delete_candidate_profile(
    request: Request,
    response: Response,
    database: CandidateWriteDatabase,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> None:
    """Delete the local account and its profile, then end the session."""
    require_csrf(request, x_csrf_token)
    account_id = require_current_account(database, request)
    delete_account(database, account_id)
    request.session.clear()
    response.status_code = 204
    disable_response_cache(response)


@app.post("/api/v1/candidate/cv/{kind}")
async def candidate_cv(
    kind: Literal["pdf", "docx", "odt"],
    request: Request,
    response: Response,
    database: CandidateReadDatabase,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> CandidateDraft:
    """Preview one document without saving it or changing a profile."""
    disable_response_cache(response)
    require_csrf(request, x_csrf_token)
    await asyncio.to_thread(require_current_account, database, request)
    media = {
        "pdf": "application/pdf",
        "docx": (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        "odt": "application/vnd.oasis.opendocument.text",
    }
    if request.headers.get("content-type") != media[kind]:
        raise HTTPException(415, "Choose a PDF, DOCX, or ODT file.")
    size = request.headers.get("content-length", "0")
    if not size.isdecimal() or len(size) > 8 or int(size) > MAX_FILE:
        raise HTTPException(413, "CV exceeds 2 MiB.")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_FILE:
            raise HTTPException(413, "CV exceeds 2 MiB.")
        data.extend(chunk)
    try:
        return await asyncio.to_thread(preview_cv, bytes(data), kind)
    except CandidateDocumentError:
        raise HTTPException(
            422, "Choose a valid PDF, DOCX, or ODT with selectable text."
        ) from None


@app.get("/api/v1/candidate/fictional")
async def fictional_candidate() -> CandidateDraft:
    """Return skill evidence for a bundled sample."""
    try:
        text = fictional_document_text("docx")
    except CandidateDocumentError as error:
        raise HTTPException(503, "Sample CV unavailable") from error
    return fictional_candidate_preview(text, source="fictional-cv-v1.docx")


@app.get(
    "/api/v1/candidate/fictional/career-roles",
    response_model=list[CandidateCareerRole],
)
def fictional_candidate_career_roles(
    database: ReadDatabase,
    q: Annotated[str, Query(max_length=120)] = "",
) -> list[CandidateCareerRole]:
    """List or search current healthy roles with usable skill descriptions."""
    query = q.strip()
    if "\x00" in query:
        raise HTTPException(
            422, "Role search must not contain null characters."
        )
    if query and len(query) < 2:
        raise HTTPException(
            422, "Search for at least two role-title characters"
        )
    return [
        CandidateCareerRole.model_validate(role)
        for role in current_career_roles(database, query)
    ]


@app.post(
    "/api/v1/candidate/fictional/career-guidance",
    response_model=CandidateCareerGuidance,
)
def fictional_candidate_career_guidance(
    database: ReadDatabase,
    selection: CandidateCareerGuidanceRequest,
) -> CandidateCareerGuidance:
    """Compare selected roles using distinct current job evidence."""
    if any(label not in CANDIDATE_SKILL_CATALOG for label in selection.skills):
        raise HTTPException(422, "Choose recognized skill labels")
    skills = sorted(set(selection.skills))
    roles = list(dict.fromkeys(selection.roles))
    role_rows = current_career_guidance(database, skills, roles)
    guidance = CandidateCareerGuidance(
        roles=[CandidateCareerPath.model_validate(role) for role in role_rows]
    )
    if {role.value for role in guidance.roles} != set(roles):
        raise HTTPException(
            422, "Choose current roles with usable description evidence"
        )
    for role in guidance.roles:
        for skill in role.skills:
            for source in skill.examples:
                source.attribution = ATTRIBUTION.get(
                    source.provider_id, (source.provider_id, "")
                )[0]
    return guidance


class CandidateMatchRequest(BaseModel):
    """Reviewed skills and optional listing preferences."""

    skills: list[str] = Field(
        min_length=1, max_length=len(CANDIDATE_SKILL_CATALOG)
    )
    work_policy: Literal["remote", "hybrid", "onsite"] | None = None
    target_seniority: (
        Literal[
            "entry",
            "junior",
            "mid",
            "senior",
            "lead",
            "principal",
            "executive",
        ]
        | None
    ) = None
    eligibility: str | None = Field(default=None, max_length=120)
    target_role: str | None = Field(default=None, min_length=1, max_length=400)
    experience_years: Annotated[int | None, Field(ge=0, le=60)] = None
    employment_type: (
        Literal[
            "full_time",
            "part_time",
            "contract",
            "freelance",
            "internship",
            "temporary",
        ]
        | None
    ) = None

    @field_validator("experience_years", mode="before")
    @classmethod
    def normalize_empty_experience_years(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("eligibility", "target_role")
    @classmethod
    def reject_null_filter_characters(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:
            raise ValueError(
                "Candidate filters must not contain null characters."
            )
        return value


class CandidateSkillInvestmentRequest(CandidateMatchRequest):
    """Proposed catalog skills and the current target roles to compare."""

    proposed_skill: str | None = None
    proposed_skills: list[str] | None = Field(
        default=None, min_length=1, max_length=len(CANDIDATE_SKILL_CATALOG)
    )
    roles: list[Annotated[str, Field(min_length=1, max_length=400)]] = Field(
        min_length=1, max_length=3
    )

    @field_validator("roles")
    @classmethod
    def reject_null_role_characters(cls, roles: list[str]) -> list[str]:
        if any("\x00" in role for role in roles):
            raise ValueError(
                "Candidate roles must not contain null characters."
            )
        return roles


class CandidateSkillInvestmentExample(BaseModel):
    """An attributed current listing newly matched by a proposed skill."""

    title: str
    company: str | None
    source_url: str
    provider_id: str
    observed_at: datetime
    attribution: str


class CandidateSkillInvestment(BaseModel):
    """Exact current-listing counts for proposed skills."""

    proposed_skill: str | None
    proposed_skills: list[str]
    roles: list[str]
    basis: Literal["current_listings"] = "current_listings"
    baseline_matches: int
    after_matches: int
    newly_matching: int
    examples: list[CandidateSkillInvestmentExample]


@app.post("/api/v1/candidate/fictional/matches")
def fictional_candidate_matches(
    database: ReadDatabase,
    selection: Annotated[
        CandidateMatchRequest
        | Annotated[
            list[str],
            Field(min_length=1, max_length=len(CANDIDATE_SKILL_CATALOG)),
        ],
        Body(),
    ],
) -> dict[str, object]:
    """Compare reviewed candidate choices with current job evidence."""
    skills = selection if isinstance(selection, list) else selection.skills
    preference = None if isinstance(selection, list) else selection.work_policy
    if any(label not in CANDIDATE_SKILL_CATALOG for label in skills):
        raise HTTPException(422, "Choose recognized skill labels")
    target = (
        None if isinstance(selection, list) else selection.target_seniority
    )
    eligibility = (
        None if isinstance(selection, list) else selection.eligibility
    )
    experience_years = (
        None if isinstance(selection, list) else selection.experience_years
    )
    employment_type = (
        None if isinstance(selection, list) else selection.employment_type
    )
    target_role = (
        None if isinstance(selection, list) else selection.target_role
    )
    matches = current_skill_matches(
        database,
        sorted(set(skills)),
        preference,
        target,
        (eligibility or "").strip() or None,
        experience_years,
        employment_type,
        target_role=target_role,
    )
    for match in matches:
        provider_id = str(match["display_provider_id"])
        match["attribution"] = ATTRIBUTION.get(provider_id, (provider_id, ""))[
            0
        ]
    return {"matches": matches}


@app.post(
    "/api/v1/candidate/fictional/skill-investment",
    response_model=CandidateSkillInvestment,
)
def fictional_candidate_skill_investment(
    database: ReadDatabase,
    selection: CandidateSkillInvestmentRequest,
) -> CandidateSkillInvestment:
    """Compare exact current-job matches after adding role-gap skills."""
    skills = sorted(set(selection.skills))
    if any(label not in CANDIDATE_SKILL_CATALOG for label in skills):
        raise HTTPException(422, "Choose recognized skill labels")
    if (selection.proposed_skill is None) == (
        selection.proposed_skills is None
    ):
        raise HTTPException(422, "Choose one or more proposed skills")
    if selection.proposed_skills is not None:
        proposed = list(dict.fromkeys(selection.proposed_skills))
    else:
        assert selection.proposed_skill is not None
        proposed = [selection.proposed_skill]
    if any(label not in CANDIDATE_SKILL_CATALOG for label in proposed):
        raise HTTPException(422, "Choose recognized proposed skills")
    if any(label in skills for label in proposed):
        raise HTTPException(422, "A proposed skill is already selected")
    roles = list(dict.fromkeys(selection.roles))
    role_rows = current_career_guidance(database, skills, roles)
    guidance = CandidateCareerGuidance(
        roles=[CandidateCareerPath.model_validate(role) for role in role_rows]
    )
    if {role.value for role in guidance.roles} != set(roles):
        raise HTTPException(
            422, "Choose current roles with usable description evidence"
        )
    gap_skills = {
        skill.label
        for role in guidance.roles
        for skill in role.skills
        if not skill.selected
    }
    if not set(proposed).issubset(gap_skills):
        raise HTTPException(
            422, "Choose an unselected skill from the selected target roles"
        )

    result = current_skill_investment(
        database,
        skills,
        proposed,
        roles,
        selection.work_policy,
        selection.target_seniority,
        (selection.eligibility or "").strip() or None,
        selection.experience_years,
        selection.employment_type,
    )

    def count(name: str) -> int:
        value = result.get(name)
        if not isinstance(value, int):
            raise TypeError(f"Skill investment result has invalid {name}")
        return value

    raw_examples = result.get("examples")
    if not isinstance(raw_examples, list):
        raise TypeError("Skill investment result has invalid examples")
    examples: list[CandidateSkillInvestmentExample] = []
    for raw_example in raw_examples:
        if not isinstance(raw_example, dict):
            raise TypeError("Skill investment example is not an object")
        provider_id = raw_example.get("provider_id")
        if not isinstance(provider_id, str):
            raise TypeError("Skill investment example has invalid provider")
        attribution = ATTRIBUTION.get(provider_id, (provider_id, ""))[0]
        examples.append(
            CandidateSkillInvestmentExample.model_validate(
                {
                    **raw_example,
                    "attribution": attribution,
                }
            )
        )
    return CandidateSkillInvestment(
        proposed_skill=proposed[0] if len(proposed) == 1 else None,
        proposed_skills=proposed,
        roles=roles,
        baseline_matches=count("baseline_matches"),
        after_matches=count("after_matches"),
        newly_matching=count("newly_matching"),
        examples=examples,
    )


class AssistantSearchRequest(BaseModel):
    """One explicitly approved cloud search and its recent question context."""

    model_config = ConfigDict(extra="forbid")
    questions: list[str] = Field(min_length=1, max_length=5)
    cloud_approved: Literal[True]
    dry_run: bool = False

    @field_validator("questions")
    @classmethod
    def valid_questions(cls, questions: list[str]) -> list[str]:
        if any(
            not q.strip() or len(q) > 500 or "\x00" in q for q in questions
        ):
            raise ValueError("Questions must be 1–500 characters")
        return [q.strip() for q in questions]


class AssistantSearchFilters(BaseModel):
    """Validate the model's untrusted proposed tool arguments."""

    model_config = ConfigDict(extra="forbid", strict=True)
    query: str = Field(default="", max_length=120)
    skill: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=120)
    role_family: Literal[
        "",
        "family:ai-ml-engineer",
        "family:data-engineer",
        "family:frontend-engineer",
        "family:platform-engineer",
    ] = ""
    eligibility: str = Field(default="", max_length=120)
    work_policy: Literal["", "remote", "hybrid", "onsite"] = ""
    unsupported: list[Annotated[str, Field(max_length=120)]] = Field(
        default_factory=list, max_length=5
    )

    @field_validator("query", "skill", "location", "eligibility")
    @classmethod
    def valid_filter(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("Invalid filter")
        return value.strip()

    @field_validator("unsupported")
    @classmethod
    def valid_unsupported(cls, values: list[str]) -> list[str]:
        if any("\x00" in value for value in values):
            raise ValueError("Invalid filter")
        return [value.strip() for value in values if value.strip()]


_assistant_requests: dict[UUID, float] = {}
_assistant_lock = threading.Lock()
_assistant_safe_errors = frozenset(
    {
        "OpenRouter rejected the API key",
        "OpenRouter denied the request; check account settings",
        "OpenRouter rejected the request due to account limits",
        "OpenRouter rate limit reached; try again later",
        "OpenRouter account rate limit reached; wait and retry",
        "The free model is busy; wait and retry",
        "OpenRouter or its model is rate-limited; wait and retry",
        "The selected free model is currently unavailable",
        "OpenRouter is unavailable; try again later",
        "No eligible free model is available",
        "Configured model must be free",
        "Model could not plan this search",
        "Model catalog is unavailable",
        "Cloudflare Workers AI is not configured",
        "Cloudflare Workers AI rejected the API token or permissions",
        "Cloudflare Workers AI did not return the required search tool call",
        "Cloudflare Workers AI free quota or request rate limit reached; "
        "wait and retry",
        "Cloudflare Workers AI is unavailable; try again later",
        "Cloudflare Workers AI returned an invalid response",
        "Cloudflare Workers AI did not return the required search tool call; "
        "OpenRouter backup is rate-limited; wait and retry.",
        "Cloudflare Workers AI did not return the required search tool call; "
        "OpenRouter backup could not complete the search.",
        "Cloudflare Workers AI was rate-limited; OpenRouter backup is "
        "rate-limited; wait and retry.",
        "Cloudflare Workers AI was rate-limited; OpenRouter backup could not "
        "complete the search.",
    }
)


@app.post("/api/v1/assistant/search")
def assistant_search(
    payload: AssistantSearchRequest,
    request: Request,
    idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
) -> dict[str, object]:
    """Plan one read-only job search; never accept model-supplied SQL."""
    origin = request.headers.get("origin", "")
    allowed_origin = os.getenv(
        "CAREERSIGNAL_WEB_ORIGIN", "http://127.0.0.1:5173"
    ).rstrip("/")
    if origin.rstrip("/") != allowed_origin:
        raise HTTPException(403, "Assistant requests require the local UI")
    cloudflare_settings = CloudflareSettings(
        account_id=os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip(),
        api_token=os.getenv("CLOUDFLARE_API_TOKEN", "").strip(),
        free_plan_confirmed=(
            os.getenv(
                "CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED", ""
            ).lower()
            == "true"
        ),
    )
    if payload.dry_run:
        return {
            "dry_run": True,
            "provider": (
                "cloudflare_workers_ai"
                if cloudflare_settings.enabled
                else "openrouter"
            ),
        }
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key and not cloudflare_settings.enabled:
        raise HTTPException(503, "OpenRouter API key is not configured")
    with _assistant_lock:
        now = time.monotonic()
        for old_key, created in list(_assistant_requests.items()):
            if now - created > 900:
                del _assistant_requests[old_key]
        if idempotency_key in _assistant_requests:
            raise HTTPException(409, "This request was already submitted")
        if len(_assistant_requests) >= 1000:
            raise HTTPException(503, "Assistant is busy; try again later")
        _assistant_requests[idempotency_key] = now
    settings = OpenRouterSettings(
        api_key=key,
        model=os.getenv("CAREERSIGNAL_OPENROUTER_MODEL", "").strip(),
        cloud_enabled=True,
    )
    try:
        with httpx.Client(follow_redirects=False) as client:
            plan = plan_job_search(
                settings,
                payload.questions,
                client=client,
                cloudflare_settings=cloudflare_settings,
                cloud_approved=payload.cloud_approved,
            )
        filters = AssistantSearchFilters.model_validate_json(plan.arguments)
    except GenerationUnavailable as error:
        detail = str(error)
        if detail not in _assistant_safe_errors:
            detail = (
                "The assistant could not plan this search. Please try again."
            )
        raise HTTPException(503, detail) from None
    except ValidationError:
        raise HTTPException(
            503, "The assistant could not plan this search. Please try again."
        ) from None
    with contextmanager(read_database)() as database:
        job_filters = JobFilters(
            search=filters.query,
            skill=filters.skill,
            role_family=filters.role_family,
            location=filters.location,
            eligibility=filters.eligibility,
            work_policy=filters.work_policy,
        )
        total = count_current_jobs(database, job_filters)
        results = current_jobs(database, limit=10, filters=job_filters)
    return {
        "filters": filters.model_dump(),
        "jobs": results,
        "total": total,
        "provider": plan.provider,
        "model": plan.model,
        "fallback_reason": plan.fallback_reason,
    }


@app.get("/api/v1/jobs")
def jobs(
    database: ReadDatabase,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
    q: Annotated[str, Query(max_length=120)] = "",
    company: str = "",
    role: str = "",
    role_family: str = "",
    skill: Annotated[str, Query(max_length=80)] = "",
    skill_with: Annotated[str, Query(max_length=80)] = "",
    provider: Annotated[str, Query(max_length=80)] = "",
    location: Annotated[str, Query(max_length=120)] = "",
    eligibility: str = "",
    work_policy: Literal["", "remote", "hybrid", "onsite", "unknown"] = "",
    seniority: Annotated[str, Query(max_length=80)] = "",
    employment_type: Annotated[str, Query(max_length=80)] = "",
    observed_within_days: Annotated[int | None, Query(ge=1, le=365)] = None,
    salary_minimum: Annotated[
        Decimal | None, Query(gt=0, max_digits=16, decimal_places=2)
    ] = None,
    salary_currency: Annotated[str, Query(pattern=r"^([A-Za-z]{3})?$")] = "",
    salary_period: Literal["", "hour", "day", "week", "month", "year"] = "",
) -> dict[str, object]:
    """List current canonical jobs with bounded pagination."""
    if any(
        "\x00" in value
        for value in (
            q,
            company,
            role,
            role_family,
            skill,
            skill_with,
            provider,
            location,
            eligibility,
            seniority,
            employment_type,
        )
    ):
        raise HTTPException(
            422, "Job filters must not contain null characters"
        )
    if bool(salary_currency) != bool(salary_period) or (
        salary_minimum is not None and not salary_currency
    ):
        raise HTTPException(
            422, "Set currency and pay period when filtering published pay."
        )
    search = q.strip()
    # A Greek keyboard can produce ΑΙ in an otherwise Latin keyword query.
    if re.search(r"[A-Za-z]", search):
        search = re.sub(r"(?<!\w)[Αα][Ιι](?!\w)", "AI", search)
    filters = JobFilters(
        search=search,
        company=company.strip(),
        role=role.strip(),
        role_family=role_family.strip(),
        skill=skill.strip(),
        skill_with=skill_with.strip(),
        provider=provider.strip(),
        location=location.strip(),
        eligibility=eligibility.strip(),
        work_policy=work_policy,
        seniority=seniority.strip().lower(),
        employment_type=employment_type.strip().lower(),
        observed_within_days=observed_within_days,
        salary_minimum=salary_minimum,
        salary_currency=salary_currency.upper(),
        salary_period=salary_period,
    )
    total = count_current_jobs(database, filters)
    rows = current_jobs(database, limit=limit, offset=offset, filters=filters)
    return {
        "jobs": rows,
        "total": total,
        "next_offset": offset + limit if offset + limit < total else None,
    }


@app.get("/api/v1/jobs/{job_id}")
def job(job_id: UUID, database: ReadDatabase) -> dict[str, object]:
    """Return the job and its stored source evidence."""
    try:
        return job_detail(database, job_id)
    except ValueError:
        raise HTTPException(404, "Canonical job not found") from None


@app.get("/api/v1/providers")
def providers(database: ReadDatabase) -> list[dict[str, object]]:
    """Show provider health, exclusions, retry times, and attribution."""
    return provider_status(database)


@app.get("/api/v1/market/summary")
def market_summary(database: ReadDatabase) -> dict[str, object]:
    """Show deterministic counts, coverage, freshness, and missing fields."""
    return {
        **quality_report(database),
        "breakdowns": market_breakdowns(database),
        "skill_relationships": market_skill_relationships(database),
        "salary": {
            "minimum_sample": SALARY_SAMPLE_MINIMUM,
            "groups": market_salary_groups(database),
        },
        "eligibility_options": eligibility_options(database),
    }


def local_refresh(request: Request) -> RefreshCoordinator:
    """Expose the operator controls only through the local host."""
    hosts = {"localhost", "127.0.0.1", "::1"}
    if (
        request.url.hostname not in hosts
        or not request.client
        or request.client.host not in hosts
    ):
        raise HTTPException(403, "Refresh is available on localhost only.")
    coordinator: RefreshCoordinator | None = getattr(
        request.app.state, "refresh", None
    )
    if coordinator is None:
        raise HTTPException(503, "Database configuration is missing.")
    return coordinator


LocalRefresh = Annotated[RefreshCoordinator, Depends(local_refresh)]


@app.get("/api/v1/refresh")
def refresh_status(coordinator: LocalRefresh) -> dict[str, object]:
    """Return the latest refresh progress."""
    return {"run": coordinator.latest()}


@app.post("/api/v1/refresh", status_code=202)
def start_refresh(
    coordinator: LocalRefresh,
    idempotency_key: Annotated[UUID, Header()],
    dry_run: bool = False,
    first_run: bool = False,
) -> RefreshRun | dict[str, object]:
    """Queue an explicit refresh or preview its scope without provider I/O."""
    if dry_run:
        return {"dry_run": True, "providers": list(ATTRIBUTION)}
    run = coordinator.start(idempotency_key, first_run=first_run)
    if run is None:
        raise HTTPException(409, "A refresh is already running.")
    return run
