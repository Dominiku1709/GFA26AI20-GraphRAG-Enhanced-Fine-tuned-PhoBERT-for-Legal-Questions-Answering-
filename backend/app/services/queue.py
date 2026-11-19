"""Question queue (PRD 11.2, D28; contract 8.9): at most `QA_MAX_CONCURRENCY` questions run at once, the rest wait
in FIFO order. A new question is refused with 503 `BUSY` when `QA_MAX_QUEUE` are already waiting or its estimated
wait is over `QA_MAX_WAIT_SECONDS`.

ETA per mode (D28): the wait of a question = the estimate of the running one + the estimates of those ahead of it,
each estimated from the last 20 non-cached answers of ITS mode (15 s for lookup / `CASE_DEFAULT_ETA_SECONDS` without
history). With lookup questions only this is position x mean, as before.

Single event loop only: every method runs on the loop thread, no locks needed.
"""

import asyncio
import math
from collections import deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field

ETA_HISTORY_SIZE = 20
DEFAULT_SECONDS_PER_POSITION = 15
LOOKUP = "lookup"

PositionCallback = Callable[[int, int], None]  # (queue_position, eta_seconds)


def estimate_eta_seconds(
    queue_position: int, recent_totals_ms: Sequence[float], default_seconds: float = DEFAULT_SECONDS_PER_POSITION
) -> int:
    """Contract 8.9: ceil(position x mean `timings_ms.total` of the last 20 non-cached answers / 1000).

    `recent_totals_ms` is newest first; with no history every position counts `default_seconds`.
    """
    return math.ceil(queue_position * _mean_seconds(recent_totals_ms, default_seconds))


def _mean_seconds(recent_totals_ms: Iterable[float], default_seconds: float) -> float:
    history = list(recent_totals_ms)[:ETA_HISTORY_SIZE]
    return sum(history) / len(history) / 1000 if history else default_seconds


class QueueFull(Exception):
    def __init__(self, waiting: int, retry_after: int, eta_seconds: int) -> None:
        super().__init__(f"queue full ({waiting} waiting)")
        self.waiting = waiting
        self.retry_after = retry_after
        self.eta_seconds = eta_seconds


@dataclass(eq=False)
class Ticket:
    """A question's place: it either holds a worker slot or waits for one."""

    holding: bool = False
    turn: asyncio.Future[None] | None = None
    on_position: PositionCallback | None = field(default=None, repr=False)
    mode: str = LOOKUP


class QaQueue:
    def __init__(
        self,
        concurrency: int,
        max_queue: int,
        max_wait_seconds: float,
        history: Iterable[float] = (),
        default_seconds: Mapping[str, float] | None = None,
    ):
        self._free = concurrency
        self._max_queue = max_queue
        self._max_wait = max_wait_seconds
        self._waiting: list[Ticket] = []
        self._running: list[Ticket] = []
        self._default = {LOOKUP: DEFAULT_SECONDS_PER_POSITION, **(default_seconds or {})}
        self._history = {mode: deque[float](maxlen=ETA_HISTORY_SIZE) for mode in self._default}  # newest first
        self._history[LOOKUP].extend(history)

    @property
    def waiting(self) -> int:
        return len(self._waiting)

    def _estimate(self, mode: str) -> float:
        return _mean_seconds(self._history[mode], self._default[mode])

    def eta_seconds(self, position: int, mode: str = LOOKUP) -> int:
        """`position` questions of `mode` ahead (mock queue simulation)."""
        return math.ceil(position * self._estimate(mode))

    def _eta_before(self, index: int) -> int:
        """Seconds until the question at waiting index `index` starts.
        shortcut: counts one running question (QA_MAX_CONCURRENCY = 1 on the demo GPU), revisit if that changes."""
        running = self._estimate(self._running[0].mode) if self._running else 0.0
        return math.ceil(running + sum(self._estimate(t.mode) for t in self._waiting[:index]))

    def record(self, total_ms: float, mode: str = LOOKUP) -> None:
        """Duration of a finished, non-cached answer (feeds the ETA of its mode)."""
        self._history[mode].appendleft(total_ms)

    def enter(self, mode: str = LOOKUP) -> Ticket:
        """Take a free slot or the last place in line. Raises QueueFull before anything is stored (PRD 5.2)."""
        if self._free > 0 and not self._waiting:
            self._free -= 1
            ticket = Ticket(holding=True, mode=mode)
            self._running.append(ticket)
            return ticket
        eta = self._eta_before(len(self._waiting))
        if len(self._waiting) >= self._max_queue or eta > self._max_wait:
            raise QueueFull(len(self._waiting), max(1, self._eta_before(0)), eta)
        ticket = Ticket(turn=asyncio.get_running_loop().create_future(), mode=mode)
        self._waiting.append(ticket)
        return ticket

    async def wait(self, ticket: Ticket, on_position: PositionCallback) -> None:
        """Report the position now and on every change, return when the ticket holds a slot."""
        if ticket.holding:
            return
        assert ticket.turn is not None
        ticket.on_position = on_position
        index = self._waiting.index(ticket)
        on_position(index + 1, self._eta_before(index))
        await ticket.turn

    def leave(self, ticket: Ticket) -> None:
        """Always called once per ticket (finally): frees the slot or the place in line."""
        if ticket.holding:
            ticket.holding = False
            self._running.remove(ticket)
            if self._waiting:
                following = self._waiting.pop(0)
                following.holding = True
                self._running.append(following)
                assert following.turn is not None
                following.turn.set_result(None)
                self._notify()
            else:
                self._free += 1
        elif ticket in self._waiting:
            self._waiting.remove(ticket)
            if ticket.turn is not None and not ticket.turn.done():
                ticket.turn.cancel()
            self._notify()

    def _notify(self) -> None:
        for index, ticket in enumerate(self._waiting):
            if ticket.on_position is not None:
                ticket.on_position(index + 1, self._eta_before(index))
