"""Řízené zdroje času a UUID a místní náhrada přenosu pro testy EET."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta, timezone, tzinfo
from uuid import UUID


class ManualClock:
    """Čas běží pouze na pokyn testu a vždy obsahuje časové pásmo."""

    def __init__(self, start: datetime) -> None:
        if start.utcoffset() is None:
            raise ValueError("Čas musí obsahovat časové pásmo")
        self._now = start

    def now(self) -> datetime:
        return self._now

    def advance(self, elapsed: timedelta, *, zone: tzinfo | None = None) -> None:
        """Posune skutečný čas i přes vynechanou nebo opakovanou místní hodinu."""
        target = self._now.tzinfo if zone is None else zone
        instant = self._now.astimezone(timezone.utc) + elapsed
        self._now = instant.astimezone(target)


def uuid_sequence(*values: UUID) -> Callable[[], UUID]:
    """Náhrada uuid4 vracející pouze identifikátory zadané scénářem."""
    remaining = deque(values)

    def next_uuid() -> UUID:
        if not remaining:
            raise AssertionError("Scénář nepočítá s dalším UUID")
        return remaining.popleft()

    return next_uuid


class ScriptedTransport:
    """ConnectionError nastane před přijetím, TimeoutError až po přijetí zprávy."""

    def __init__(self, *outcomes: bytes | ConnectionError | TimeoutError) -> None:
        self._outcomes = deque(outcomes)
        self.accepted: list[bytes] = []

    def send(self, message: bytes) -> bytes:
        """Zaznamená doručené zprávy, aniž by otevíral síťové spojení."""
        if not self._outcomes:
            raise AssertionError("Scénář nepočítá s dalším pokusem o odeslání")
        outcome = self._outcomes.popleft()
        if isinstance(outcome, ConnectionError):
            raise outcome
        self.accepted.append(message)
        if isinstance(outcome, TimeoutError):
            raise outcome
        return outcome
