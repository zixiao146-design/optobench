"""Deterministic prompt redaction helpers for opt-in LLM previews."""

from __future__ import annotations

import re


REDACTION_TOKEN = "<redacted>"

_ENV_SECRET_RE = re.compile(
    r"\b(?P<name>[A-Z][A-Z0-9_]*(?:API_KEY|TOKEN|SECRET))\s*=\s*(?P<value>[^\s\"'`]+)",
)
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}", re.IGNORECASE)
_SK_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_HIGH_ENTROPY_RE = re.compile(
    r"\b(?=[A-Za-z0-9_-]{32,}\b)(?=[A-Za-z0-9_-]*[A-Z])"
    r"(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{32,}\b"
)


def redact_secrets(text: str) -> str:
    """Redact common secret-like values while preserving useful env var names."""

    redacted = _ENV_SECRET_RE.sub(lambda match: f"{match.group('name')}={REDACTION_TOKEN}", text)
    redacted = _BEARER_RE.sub(f"Bearer {REDACTION_TOKEN}", redacted)
    redacted = _SK_RE.sub(REDACTION_TOKEN, redacted)
    redacted = _HIGH_ENTROPY_RE.sub(REDACTION_TOKEN, redacted)
    return redacted


def redacted_preview(text: str, *, max_chars: int = 600) -> str:
    """Return a compact redacted preview suitable for API responses and logs."""

    compact = " ".join(redact_secrets(text).split())
    if len(compact) <= max_chars:
        return compact
    return compact[: max_chars - 1].rstrip() + "…"
