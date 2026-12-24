"""Build review drafts from bundled fictional candidate evidence."""

from dataclasses import dataclass

from careersignal.skill_evidence import match_skill_labels

FICTIONAL_CV = (
    "Candidate: Alex Demo\n"
    "Experience: Built reporting tools for a fictional logistics team.\n"
    "Skills: Python, FastAPI, SQL\n"
    "Skills: Docker and Python\n"
)


@dataclass(frozen=True)
class SkillEvidence:
    """A skill mention traceable to a line of extracted text."""

    skill: str
    line: int
    excerpt: str


@dataclass(frozen=True)
class CandidateDraft:
    """Candidate skill claims awaiting human review."""

    source: str
    review_status: str
    skills: tuple[SkillEvidence, ...]


def extract_declared_skills(text: str) -> tuple[SkillEvidence, ...]:
    """Collect recognized skill mentions from explicit Skills lines."""
    evidence: list[SkillEvidence] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        field, separator, value = line.partition(":")
        if separator and field.strip().casefold() == "skills":
            evidence.extend(
                SkillEvidence(skill, line_number, line.strip())
                for skill in match_skill_labels(value)
            )
    return tuple(evidence)


def fictional_candidate_preview(
    text: str = FICTIONAL_CV, source: str = "fictional-cv-v1"
) -> CandidateDraft:
    """Create an unreviewed draft from the supplied fictional sample."""
    return CandidateDraft(
        source=source,
        review_status="needs_review",
        skills=extract_declared_skills(text),
    )
