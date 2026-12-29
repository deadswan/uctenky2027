"""Ověření pomůcek B07 bez Tkinteru, tiskárny a připojení k FS."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from tests.eet_fakes import ManualClock, ScriptedTransport, uuid_sequence


@pytest.mark.parametrize(
    ("before", "offset_hours", "after"),
    [
        ("2027-03-28T01:59:59+01:00", 2, "2027-03-28T03:00:00+02:00"),
        ("2027-10-31T02:59:59+02:00", 1, "2027-10-31T02:00:00+01:00"),
    ],
    ids=["spring", "autumn"],
)
def test_b07_prague_clock_change(before: str, offset_hours: int, after: str) -> None:
    """Jedna sekunda skutečného času přes oba přechody v ČR."""
    start = datetime.fromisoformat(before)
    clock = ManualClock(start)
    assert clock.now() == clock.now() == start

    clock.advance(timedelta(seconds=1), zone=timezone(timedelta(hours=offset_hours)))

    assert clock.now().isoformat() == after
    assert clock.now() - start == timedelta(seconds=1)


def test_b07_rejects_ambiguous_local_time() -> None:
    """Opakovanou podzimní hodinu nelze zadat bez pásma."""
    with pytest.raises(ValueError, match="časové pásmo"):
        ManualClock(datetime(2027, 10, 31, 2, 30))


def test_b07_uuid_order_is_limited_to_scenario() -> None:
    first = UUID(int=2, version=4)
    second = UUID(int=1, version=4)
    next_uuid = uuid_sequence(first, second)

    assert [next_uuid(), next_uuid()] == [first, second]
    with pytest.raises(AssertionError, match="dalším UUID"):
        next_uuid()


def test_b07_connection_failure_never_reaches_server() -> None:
    transport = ScriptedTransport(ConnectionError("Spojení nenavázáno"))

    with pytest.raises(ConnectionError):
        transport.send(b"test-request")

    assert transport.accepted == []


def test_b07_lost_reply_does_not_undo_delivery() -> None:
    """Po timeoutu lze dohledat první přijetí i samostatný opakovaný pokus."""
    transport = ScriptedTransport(TimeoutError("Ztracena odpověď"), b"test-reply")

    with pytest.raises(TimeoutError):
        transport.send(b"test-request-1")
    assert transport.accepted == [b"test-request-1"]

    assert transport.send(b"test-request-2") == b"test-reply"
    assert transport.accepted == [b"test-request-1", b"test-request-2"]
    with pytest.raises(AssertionError, match="dalším pokusem"):
        transport.send(b"unexpected")
