from app.services.queue import estimate_eta_seconds


def test_no_history_is_15_seconds_per_position() -> None:
    assert [estimate_eta_seconds(p, []) for p in (1, 2, 8)] == [15, 30, 120]


def test_mean_of_history_matches_contract_example() -> None:
    # sse_answered.txt: mean 14.19 s of the official test => position 2 -> 29 s, position 1 -> 15 s.
    assert estimate_eta_seconds(2, [14190.0]) == 29
    assert estimate_eta_seconds(1, [14190.0]) == 15


def test_only_last_20_answers_count() -> None:
    newest_first = [1000.0] * 20 + [1_000_000.0] * 5
    assert estimate_eta_seconds(3, newest_first) == 3
