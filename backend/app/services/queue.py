"""Question queue (PRD 11.2, D28; contract 8.9): at most `QA_MAX_CONCURRENCY` questions run at once, the rest wait
in FIFO order. A new question is refused with 503 `BUSY` when `QA_MAX_QUEUE` are already waiting or its estimated
wait is over `QA_MAX_WAIT_SECONDS`. Only lookup questions exist so far, so there is one ETA history.

Single event loop only: every method runs on the loop thread, no locks needed.
"""

import asyncio
import math
from collections import deque
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field

ETA_HISTORY_SIZE = 20
DEFAULT_SECONDS_PER_POSITION = 15

PositionCallback = Callable[[int, int], None]  # (queue_position, eta_seconds)


def estimate_eta_seconds(queue_position: int, recent_totals_ms: Sequence[float]) -> int:
    """Contract 8.9: ceil(position x mean `timings_ms.total` of the last 20 non-cached answers / 1000).

    `recent_totals_ms` is newest first; with no history every position counts 15 s.
    """
    history = list(recent_totals_ms)[:ETA_HISTORY_SIZE]
    if not history:
        return queue_position * DEFAULT_SECONDS_PER_POSITION
    mean_ms = sum(history) / len(history)
    return math.ceil(queue_position * mean_ms / 1000)


class QueueFull(Exception):
    def __init__(self, waiting: int, retry_after: int) -> None:
        super().__init__(f"queue full ({waiting} waiting)")
        self.waiting = waiting
        self.retry_after = retry_after


@dataclass(eq=False)
class Ticket:
    """A question's place: it either holds a worker slot or waits for one."""

    holding: bool = False
    turn: asyncio.Future[None] | None = None
    on_position: PositionCallback | None = field(default=None, repr=False)


class QaQueue:
    def __init__(self, concurrency: int, max_queue: int, max_wait_seconds: float, history: Iterable[float] = ()):
        self._free = concurrency
        self._max_queue = max_queue
        self._max_wait = max_wait_seconds
        self._waiting: list[Ticket] = []
        self._history: deque[float] = deque(history, maxlen=ETA_HISTORY_SIZE)  # newest first

    @property
    def waiting(self) -> int:
        return len(self._waiting)

    def eta_seconds(self, position: int) -> int:
        return estimate_eta_seconds(position, self._history)

    def record(self, total_ms: float) -> None:
        """Duration of a finished, non-cached answer (feeds the ETA)."""
        self._history.appendleft(total_ms)

    def enter(self) -> Ticket:
        """Take a free slot or the last place in line. Raises QueueFull before anything is stored (PRD 5.2)."""
        if self._free > 0 and not self._waiting:
            self._free -= 1
            return Ticket(holding=True)
        position = len(self._waiting) + 1
        if len(self._waiting) >= self._max_queue or self.eta_seconds(position) > self._max_wait:
            raise QueueFull(len(self._waiting), max(1, self.eta_seconds(1)))
        ticket = Ticket(turn=asyncio.get_running_loop().create_future())
        self._waiting.append(ticket)
        return ticket

    async def wait(self, ticket: Ticket, on_position: PositionCallback) -> None:
        """Report the position now and on every change, return when the ticket holds a slot."""
        if ticket.holding:
            return
        assert ticket.turn is not None
        ticket.on_position = on_position
        position = self._waiting.index(ticket) + 1
        on_position(position, self.eta_seconds(position))
        await ticket.turn

    def leave(self, ticket: Ticket) -> None:
        """Always called once per ticket (finally): frees the slot or the place in line."""
        if ticket.holding:
            ticket.holding = False
            if self._waiting:
                following = self._waiting.pop(0)
                following.holding = True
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
        for position, ticket in enumerate(self._waiting, 1):
            if ticket.on_position is not None:
                ticket.on_position(position, self.eta_seconds(position))
