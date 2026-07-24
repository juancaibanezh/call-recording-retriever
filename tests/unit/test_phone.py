from call_recording_retriever.domain.phone import normalize_phone, phones_equal


def test_normalizes_ten_digit_nanp_number() -> None:
    assert normalize_phone("(847) 555-1212") == "18475551212"


def test_phone_matching_is_exact_not_substring_based() -> None:
    assert not phones_equal("5551212", "+1 847 555 1212")
