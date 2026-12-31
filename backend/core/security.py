import hmac
import os
from typing import Optional
from fastapi import Header, HTTPException, status
from backend.config.config import get_settings


def get_password_hash(password: str) -> str:
    """Authentication is not implemented in this deployment."""
    raise NotImplementedError("User authentication is disabled.")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Authentication is not implemented in this deployment."""
    raise NotImplementedError("User authentication is disabled.")


def verify_telemetry_access(x_telemetry_key: Optional[str] = Header(None)) -> bool:
    """
    Enforces fail-closed access control on diagnostic telemetry endpoints.
    - If TELEMETRY_API_KEY is configured, require a valid X-Telemetry-Key header (constant-time match).
    - If in production (DEBUG=False) and no key is configured, deny public access (HTTP 403).
    - If in local development (DEBUG=True) and no key is configured, permit local access.
    """
    settings = get_settings()
    configured_key = getattr(settings, "TELEMETRY_API_KEY", None) or os.getenv("TELEMETRY_API_KEY")
    if configured_key:
        if not x_telemetry_key or not hmac.compare_digest(x_telemetry_key, configured_key):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access to diagnostic telemetry requires a valid X-Telemetry-Key header."
            )
        return True

    if not settings.DEBUG:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Diagnostic telemetry endpoint is disabled in production without TELEMETRY_API_KEY."
        )
    return True


def verify_history_access(x_history_key: Optional[str] = Header(None)) -> bool:
    """
    Prevents public access to shared prediction history across users.
    - If HISTORY_API_KEY is configured, require a valid X-History-Key header (constant-time match).
    - Else if ALLOW_PUBLIC_HISTORY is explicitly enabled or DEBUG=True (local dev), permit access.
    - Otherwise fail closed (HTTP 403) because per-user authentication is not implemented.
    """
    settings = get_settings()
    configured_key = getattr(settings, "HISTORY_API_KEY", None) or os.getenv("HISTORY_API_KEY")
    if configured_key:
        if not x_history_key or not hmac.compare_digest(x_history_key, configured_key):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Shared prediction history is protected. Provide a valid X-History-Key header."
            )
        return True

    if getattr(settings, "ALLOW_PUBLIC_HISTORY", False) or settings.DEBUG:
        return True

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "Prediction history is disabled for public access because individual user accounts "
            "are not enabled in this deployment."
        )
    )
