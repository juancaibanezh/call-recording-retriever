"""Phone-number normalization and matching."""

from __future__ import annotations

import re


def normalize_phone(value: object) -> str:
    """Return digits only, adding country code 1 for ten-digit NANP numbers."""
    if value is None:
        return ""
    digits = re.sub(r"\D", "", str(value))
    return f"1{digits}" if len(digits) == 10 else digits


def phones_equal(left: object, right: object) -> bool:
    """Compare normalized phone numbers exactly to avoid substring false positives."""
    left_normalized = normalize_phone(left)
    right_normalized = normalize_phone(right)
    return bool(left_normalized) and left_normalized == right_normalized
