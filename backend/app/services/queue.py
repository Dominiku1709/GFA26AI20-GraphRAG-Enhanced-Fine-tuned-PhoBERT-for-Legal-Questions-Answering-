"""Queue helpers. The semaphore-based queue itself is S2 (PRD 13, task 2.3)."""

import math
from collections.abc import Sequence

ETA_HISTORY_SIZE = 20
DEFAULT_SECONDS_PER_POSITION = 15


def estimate_eta_seconds(queue_position: int, recent_totals_ms: Sequence[float]) -> int:
    """Contract 8.9: ceil(position x mean `timings_ms.total` of the last 20 non-cached answers / 1000).

    `recent_totals_ms` is newest first; with no history every position counts 15 s.
    """
    history = list(recent_totals_ms)[:ETA_HISTORY_SIZE]
    if not history:
        return queue_position * DEFAULT_SECONDS_PER_POSITION
    mean_ms = sum(history) / len(history)
    return math.ceil(queue_position * mean_ms / 1000)
