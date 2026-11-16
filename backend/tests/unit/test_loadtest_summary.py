from loadtest.run import percentile, summarise


def test_percentile_matches_percentile_cont() -> None:
    assert percentile([], 0.5) is None
    assert percentile([100, 1000, 3000], 0.5) == 1000
    assert percentile([100, 1000, 3000], 0.95) == 2800  # same value PostgreSQL gives in test_stats.py


def test_summarise_counts_outcomes_and_eta() -> None:
    def answer(cache_hit: bool, wall: float, total: float, wait: float, eta: int | None = None) -> dict:
        r = {"http": 200, "answer": "answered", "cache_hit": cache_hit, "wall_ms": wall, "started": 0,
             "repeat": cache_hit, "timings": {"total": total, "queue_wait": wait, "retrieval": 0}}  # fmt: skip
        return r | ({"eta_seconds": eta} if eta is not None else {})

    records = [
        answer(False, 10_000, 9_000, 0),
        answer(False, 20_000, 9_000, 10_000, eta=4),  # told 4 s, waited 10 s
        answer(True, 50, 15, 0),
        {"http": 429, "error": "RATE_LIMITED", "started": 100, "wall_ms": 20, "repeat": False},
        {"http": 503, "error": "BUSY", "started": 110, "wall_ms": 10, "repeat": False},
        {"http": 200, "error": "INTERNAL", "started": 119, "wall_ms": 1000, "repeat": False},  # ends at 120 s
    ]
    s = summarise(records, vram_peak_mb=5300)
    assert s["new_questions"] == 5
    assert (s["requests"], s["answers"], s["rate_limited"], s["busy"], s["other_errors"]) == (6, 3, 1, 1, 1)
    assert s["per_minute"] == 1.5 and round(s["cache_hit_rate"], 3) == 0.333
    assert s["miss_wall_p50"] == 15_000 and s["hit_wall_p50"] == 50
    assert (s["eta_samples"], s["eta_bias_s"], s["eta_abs_s"]) == (1, -6.0, 6.0)
