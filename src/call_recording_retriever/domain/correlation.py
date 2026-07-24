"""Pure functions for call matching and session correlation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .models import Direction, SessionKeys
from .phone import phones_equal

Record = Mapping[str, Any]


def record_matches_search(record: Record, phone: str, direction: Direction) -> bool:
    if str(record.get("direction") or "").lower() != direction.value:
        return False
    side = "from" if direction is Direction.INBOUND else "to"
    party = record.get(side) or {}
    return isinstance(party, Mapping) and phones_equal(party.get("phoneNumber"), phone)


def collect_session_keys(records: Iterable[Record]) -> SessionKeys:
    session_ids: set[str] = set()
    telephony_session_ids: set[str] = set()
    for record in records:
        _collect_from_item(record, session_ids, telephony_session_ids)
        for leg in record.get("legs", []) or []:
            if isinstance(leg, Mapping):
                _collect_from_item(leg, session_ids, telephony_session_ids)
    return SessionKeys(frozenset(session_ids), frozenset(telephony_session_ids))


def belongs_to_session(record: Record, keys: SessionKeys) -> bool:
    if _item_matches(record, keys):
        return True
    return any(
        isinstance(leg, Mapping) and _item_matches(leg, keys)
        for leg in (record.get("legs", []) or [])
    )


def _collect_from_item(
    item: Record,
    session_ids: set[str],
    telephony_session_ids: set[str],
) -> None:
    if value := item.get("sessionId"):
        session_ids.add(str(value))
    if value := item.get("telephonySessionId"):
        telephony_session_ids.add(str(value))


def _item_matches(item: Record, keys: SessionKeys) -> bool:
    return (
        str(item.get("sessionId")) in keys.session_ids
        or str(item.get("telephonySessionId")) in keys.telephony_session_ids
    )
