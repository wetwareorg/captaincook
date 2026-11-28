"""Refuse flowsheets on Telegram (BIO ruling 1). Synthetic-only; never describe content."""

from __future__ import annotations

import re
from typing import Any

from . import annotate as annotate_mod

# Reuses figures' TRIPWIRE (wetwareorg/figures clean.py); no deletion claim.
INCIDENT_MESSAGE = (
    "Refused: this looks like real patient data. It has already been copied into this chat, "
    "so treat it as a privacy incident. Don't paste it again or anywhere else. Report it to your "
    "local privacy officer through your usual incident process, noting the time and where it was "
    "pasted. For real data, use the ward computer's file or clipboard path. I won't keep or use it."
)

_SEP = re.compile(r"\t|,|;|\||\s{2,}")
_DIGIT = re.compile(r"\d")
MIN_ROWS = 3


def looks_like_flowsheet(text: str | None) -> bool:
    """>=3 tabular rows (separator + digit). Single /measure lines never qualify."""
    if not text:
        return False
    rows = [ln for ln in text.splitlines() if ln.strip()]
    tabular = [ln for ln in rows if _SEP.search(ln.strip()) and _DIGIT.search(ln)]
    return len(tabular) >= MIN_ROWS


def is_annotate_upload(message: Any, user_data: dict[str, Any]) -> bool:
    """Legit /annotate intake: armed via annotate.is_armed, or the /annotate command itself."""
    if annotate_mod.is_armed(user_data):
        return getattr(message, "photo", None) in (None, [], ())
    text = (getattr(message, "text", None) or "").lstrip()
    return text.startswith("/annotate")


def should_refuse(message: Any, user_data: dict[str, Any]) -> bool:
    if message is None:
        return False
    if is_annotate_upload(message, user_data):
        return False
    if getattr(message, "photo", None):
        return True
    if getattr(message, "document", None) is not None:
        return True
    return looks_like_flowsheet(getattr(message, "text", None) or getattr(message, "caption", None))
