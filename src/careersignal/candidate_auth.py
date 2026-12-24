"""Google OIDC and browser-session helpers for local candidate profiles."""

import hmac
import os
from dataclasses import dataclass
from urllib.parse import urlsplit
from uuid import UUID

from authlib.integrations.starlette_client import (
    OAuth,
)
from fastapi import HTTPException, Request

GOOGLE_METADATA_URL = (
    "https://accounts.google.com/.well-known/openid-configuration"
)


class AuthConfigurationError(ValueError):
    """Raised when Google sign-in configuration is incomplete or invalid."""


def _validate_http_url(
    value: str, label: str, *, origin_only: bool = False
) -> str:
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise AuthConfigurationError(
            f"{label} must be an absolute HTTP(S) URL."
        ) from None
    if (
        parsed.scheme not in {"http", "https"}
        or not hostname
        or port == 0
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or (origin_only and (parsed.path not in {"", "/"} or parsed.query))
    ):
        raise AuthConfigurationError(
            f"{label} must be an absolute HTTP(S) URL."
        )
    if parsed.scheme == "http" and hostname.casefold() not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise AuthConfigurationError(
            f"{label} must use HTTPS outside loopback."
        )
    return value


@dataclass(frozen=True)
class GoogleAuthSettings:
    """Operator-provided configuration required for Google sign-in."""

    client_id: str
    client_secret: str
    allowed_email: str
    redirect_uri: str
    web_origin: str


def google_auth_settings() -> GoogleAuthSettings | None:
    """Load Google settings or reject partial configuration."""
    client_id = os.getenv("CAREERSIGNAL_GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.getenv("CAREERSIGNAL_GOOGLE_CLIENT_SECRET", "").strip()
    allowed_email = os.getenv("CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL", "").strip()
    session_secret = os.getenv("CAREERSIGNAL_SESSION_SECRET", "").strip()
    if not any((client_id, client_secret, allowed_email, session_secret)):
        return None
    if not all((client_id, client_secret, allowed_email, session_secret)):
        raise AuthConfigurationError(
            "Google sign-in configuration is incomplete."
        )
    if len(session_secret) < 32:
        raise AuthConfigurationError(
            "The session secret must contain at least 32 characters."
        )
    redirect_uri = (
        os.getenv("CAREERSIGNAL_GOOGLE_REDIRECT_URI", "").strip()
        or "http://127.0.0.1:8000/api/v1/auth/google/callback"
    )
    web_origin = os.getenv("CAREERSIGNAL_WEB_ORIGIN", "").strip() or (
        "http://127.0.0.1:5173"
    )
    redirect_uri = _validate_http_url(redirect_uri, "Google redirect URI")
    web_origin = _validate_http_url(
        web_origin.rstrip("/"), "Web origin", origin_only=True
    )
    callback_parts = urlsplit(redirect_uri)
    web_origin_parts = urlsplit(web_origin)
    if (
        callback_parts.scheme != web_origin_parts.scheme
        or callback_parts.hostname != web_origin_parts.hostname
    ):
        raise AuthConfigurationError(
            "Google callback and web origin must share a host and scheme."
        )
    cookie_secure = (
        os.getenv("CAREERSIGNAL_SESSION_COOKIE_SECURE", "false")
        .strip()
        .casefold()
    )
    if cookie_secure not in {"true", "false"}:
        raise AuthConfigurationError(
            "CAREERSIGNAL_SESSION_COOKIE_SECURE must be true or false."
        )
    if cookie_secure != "true" and any(
        urlsplit(url).scheme == "https"
        or urlsplit(url).hostname not in {"localhost", "127.0.0.1", "::1"}
        for url in (redirect_uri, web_origin)
    ):
        raise AuthConfigurationError(
            "Secure session cookies are required for HTTPS or non-loopback."
        )
    return GoogleAuthSettings(
        client_id=client_id,
        client_secret=client_secret,
        allowed_email=allowed_email.casefold(),
        redirect_uri=redirect_uri,
        web_origin=web_origin,
    )


def google_oauth(settings: GoogleAuthSettings) -> OAuth:
    """Create an OIDC client for the configured server-side flow."""
    oauth = OAuth()
    oauth.register(
        name="google",
        client_id=settings.client_id,
        client_secret=settings.client_secret,
        server_metadata_url=GOOGLE_METADATA_URL,
        client_kwargs={"scope": "openid email"},
    )
    return oauth


def session_account_id(
    request: Request, settings: GoogleAuthSettings | None
) -> UUID | None:
    """Read the authenticated account id from the signed session."""
    value = request.session.get("candidate_account_id")
    if not isinstance(value, str):
        return None
    if settings is None or (
        request.session.get("verified_email") != settings.allowed_email
    ):
        request.session.clear()
        return None
    try:
        return UUID(value)
    except ValueError:
        request.session.clear()
        return None


def require_csrf(request: Request, supplied_token: str | None) -> None:
    """Reject state-changing requests without the session's CSRF token."""
    expected_token = request.session.get("csrf_token")
    if (
        not isinstance(expected_token, str)
        or supplied_token is None
        or not supplied_token.isascii()
        or not hmac.compare_digest(expected_token, supplied_token)
    ):
        raise HTTPException(403, "CSRF validation failed.")
