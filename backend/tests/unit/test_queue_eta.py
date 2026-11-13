import asyncio

import pytest

from app.services.queue import QaQueue, QueueFull, estimate_eta_seconds


def test_no_history_is_15_seconds_per_position() -> None:
    assert [estimate_eta_seconds(p, []) for p in (1, 2, 8)] == [15, 30, 120]


def test_mean_of_history_matches_contract_example() -> None:
    # sse_answered.txt: mean 14.19 s of the official test => position 2 -> 29 s, position 1 -> 15 s.
    assert estimate_eta_seconds(2, [14190.0]) == 29
    assert estimate_eta_seconds(1, [14190.0]) == 15


def test_only_last_20_answers_count() -> None:
    newest_first = [1000.0] * 20 + [1_000_000.0] * 5
    assert estimate_eta_seconds(3, newest_first) == 3


async def test_fifo_positions_and_handoff() -> None:
    queue = QaQueue(concurrency=1, max_queue=8, max_wait_seconds=150)
    first = queue.enter()
    assert first.holding
    seen: dict[str, list[tuple[int, int]]] = {"b": [], "c": []}
    second, third = queue.enter(), queue.enter()
    b = asyncio.create_task(queue.wait(second, lambda p, e: seen["b"].append((p, e))))
    c = asyncio.create_task(queue.wait(third, lambda p, e: seen["c"].append((p, e))))
    await asyncio.sleep(0)
    assert seen == {"b": [(1, 15)], "c": [(2, 30)]}

    queue.record(4000.0)
    queue.leave(first)
    await b
    assert second.holding and not c.done()
    assert seen["c"][-1] == (1, 4)
    queue.leave(second)
    await c
    queue.leave(third)
    assert queue.enter().holding  # slot is free again


async def test_cancelled_waiter_leaves_line() -> None:
    queue = QaQueue(concurrency=1, max_queue=8, max_wait_seconds=150)
    running = queue.enter()
    waiting, behind = queue.enter(), queue.enter()
    positions: list[int] = []
    task = asyncio.create_task(queue.wait(waiting, lambda p, e: None))
    later = asyncio.create_task(queue.wait(behind, lambda p, e: positions.append(p)))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    queue.leave(waiting)
    assert positions == [2, 1]
    queue.leave(running)
    await later
    assert behind.holding


async def test_busy_when_line_full_or_wait_too_long() -> None:
    full = QaQueue(concurrency=1, max_queue=2, max_wait_seconds=150)
    full.enter()
    full.enter()
    full.enter()
    with pytest.raises(QueueFull) as error:
        full.enter()
    assert (error.value.waiting, error.value.retry_after) == (2, 15)

    slow = QaQueue(concurrency=1, max_queue=8, max_wait_seconds=150, history=[60_000.0])
    slow.enter()
    slow.enter()  # position 1: 60 s
    slow.enter()  # position 2: 120 s
    with pytest.raises(QueueFull):  # position 3: 180 s > 150 s
        slow.enter()
