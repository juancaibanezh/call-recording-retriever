from call_recording_retriever.domain.correlation import (
    belongs_to_session,
    collect_session_keys,
    record_matches_search,
)
from call_recording_retriever.domain.models import Direction


def test_matches_inbound_caller_exactly() -> None:
    record = {"direction": "Inbound", "from": {"phoneNumber": "+1 (847) 555-1212"}}
    assert record_matches_search(record, "18475551212", Direction.INBOUND)


def test_correlates_using_leg_telephony_session_id() -> None:
    keys = collect_session_keys([{"legs": [{"telephonySessionId": "abc"}]}])
    assert belongs_to_session({"telephonySessionId": "abc"}, keys)
