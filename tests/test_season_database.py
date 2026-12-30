"""Bezpečný start a založení sezóny na souborové testovací databázi."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from lib.SeasonDatabase import (
    SCHEMA_VERSION,
    SeasonDatabaseError,
    connect,
    create_database,
    create_season,
    next_number,
    sync_receipt_counter,
    transaction,
)


def test_e01_normal_start_never_creates_missing_database(tmp_path: Path) -> None:
    from lib.ReceiptDataManager import ReceiptDataManager

    target = tmp_path / "missing.db"
    with pytest.raises(SeasonDatabaseError, match="mainDbFile"):
        ReceiptDataManager(SimpleNamespace(main_db_file=str(target)))
    assert not target.exists()
    with pytest.raises(SeasonDatabaseError, match="mainDbFile"):
        ReceiptDataManager(SimpleNamespace())


def test_e01_explicit_creation_never_replaces_an_existing_file(tmp_path: Path) -> None:
    target = tmp_path / "season #1.db"
    create_database(target, first_receipt=166, width=3)
    with closing(connect(target)) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert dict(db.execute("SELECT name, next_value FROM counters")) == {
            "receipt": 166,
            "fiscal": 1,
        }
    before = target.read_bytes()
    with pytest.raises(SeasonDatabaseError, match="již existuje"):
        create_database(target, first_receipt=1, width=1)
    assert target.read_bytes() == before


def test_e12_interrupted_creation_never_exposes_a_writable_season(
    tmp_path: Path,
) -> None:
    """Přeruší založení po zápisu verze a obou čítačů, ještě před COMMIT."""
    target = tmp_path / "interrupted.db"

    def interrupt(db: sqlite3.Connection) -> None:
        assert db.in_transaction
        assert db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert db.execute("SELECT count(*) FROM counters").fetchone()[0] == 2
        raise InterruptedError("test E12")

    with patch("lib.SeasonDatabase._validate", side_effect=interrupt):
        with pytest.raises(InterruptedError, match="test E12"):
            create_database(target, first_receipt=166, width=3)

    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM sqlite_schema").fetchone()[0] == 0
    with pytest.raises(SeasonDatabaseError, match="verze"):
        connect(target)
    with pytest.raises(SeasonDatabaseError, match="již existuje"):
        create_database(target, first_receipt=166, width=3)


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ("PRAGMA user_version = 99", "verze"),
        ("DROP TABLE eet_attempts", "eet_attempts"),
        ("DROP INDEX idx_receipts_unique_current", "idx_receipts_unique_current"),
        ("DELETE FROM counters WHERE name='receipt'", "čítač"),
    ],
)
def test_e01_incomplete_schema_is_not_repaired_on_open(
    tmp_path: Path, change: str, error: str
) -> None:
    target = tmp_path / "test.db"
    create_database(target, first_receipt=1, width=1)
    with closing(sqlite3.connect(target)) as db, db:
        db.execute(change)
    before = target.read_bytes()
    with pytest.raises(SeasonDatabaseError, match=error):
        connect(target)
    assert target.read_bytes() == before


@pytest.mark.parametrize("seed", [None, "", "0", "-1", "abc", "3.5", "7\n8", "9" * 20])
def test_e02_bad_counter_file_stops_creation(
    seed: str | None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "next.db"
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    if seed is not None:
        counter.parent.mkdir()
        counter.write_text(seed, encoding="utf-8")
    with patch(
        "lib.SeasonDatabase.Config", return_value=SimpleNamespace(main_db_file=target)
    ):
        with pytest.raises(SeasonDatabaseError, match="receipt_nr_counter.cfg"):
            create_season()
    assert not target.exists()


@pytest.mark.parametrize(("seed", "number"), [("166", 166), ("007", 7)])
def test_e02_lower_or_missing_file_keeps_existing_receipt_counter(
    seed: str, number: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text(seed + "\n", encoding="utf-8")
    target = tmp_path / "new" / "next.db"
    with patch(
        "lib.SeasonDatabase.Config", return_value=SimpleNamespace(main_db_file=target)
    ):
        assert create_season() == target
    assert counter.read_text(encoding="utf-8") == seed + "\n"
    counter.write_text("1", encoding="utf-8")
    sync_receipt_counter(target)
    with closing(connect(target)) as db:
        assert tuple(
            db.execute(
                "SELECT next_value, width FROM counters WHERE name = 'receipt'"
            ).fetchone()
        ) == (number, len(seed))
    counter.unlink()
    sync_receipt_counter(target)
    with closing(connect(target)) as db:
        assert dict(db.execute("SELECT name, next_value FROM counters")) == {
            "receipt": number,
            "fiscal": 1,
        }


@pytest.mark.parametrize(
    ("configured", "expected"),
    [("12", "012"), ("00012", "00012"), ("00007", "007"), ("00006", "007")],
)
def test_e02_only_higher_number_can_raise_counter_and_width(
    configured: str, expected: str, receipt_config: SimpleNamespace, tmp_path: Path
) -> None:
    target = Path(receipt_config.main_db_file)
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text(configured, encoding="utf-8")
    with transaction(target) as db:
        next_number(db, "fiscal", reserve=True)

    sync_receipt_counter(target)
    sync_receipt_counter(target)

    with closing(connect(target)) as db:
        assert next_number(db, "receipt", reserve=False) == expected
        assert next_number(db, "fiscal", reserve=False) == "2"
        assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 0
    assert counter.read_text(encoding="utf-8") == configured


def test_e02_invalid_startup_file_does_not_change_database(
    receipt_config: SimpleNamespace, tmp_path: Path
) -> None:
    target = Path(receipt_config.main_db_file)
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text("166\n167", encoding="utf-8")
    before = target.read_bytes()
    with pytest.raises(SeasonDatabaseError, match="receipt_nr_counter.cfg"):
        sync_receipt_counter(target)
    assert target.read_bytes() == before


def test_e07_independent_sequences_and_rollback(tmp_path: Path) -> None:
    target = tmp_path / "new.db"
    create_database(target, first_receipt=7, width=3)
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(target) as db:
            assert next_number(db, "receipt", reserve=True) == "007"
            assert next_number(db, "fiscal", reserve=True) == "1"
            db.execute("INSERT INTO counters VALUES ('receipt', 100, 3)")
    with transaction(target) as db:
        assert next_number(db, "receipt", reserve=True) == "007"
        assert next_number(db, "fiscal", reserve=False) == "1"
        assert next_number(db, "fiscal", reserve=True) == "1"
        assert next_number(db, "fiscal", reserve=True) == "2"
    with closing(connect(target)) as db:
        assert next_number(db, "receipt", reserve=False) == "008"
        assert next_number(db, "fiscal", reserve=False) == "3"


def test_e10_clean_install_uses_only_the_new_season(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    archive = tmp_path / "previous.db"
    archive.write_bytes(b"closed season")
    ods = tmp_path / "previous.ods"
    ods.write_bytes(b"not a spreadsheet")
    target = tmp_path / "new-season" / "season.db"
    settings = {
        "mainDbFile": str(target),
        "mainDataFile": str(ods),
        "backupFolder": "backups",
        "exportFolder": "exports",
        "pdfTemplateLocation": "unused.html",
        "pdfOutputFolderSingleDocs": "single",
        "pdfOutputFolderWeeklyBundles": "weekly",
        "archivePdfPath": "archive",
        "exportPasswordHash": "",
    }
    (tmp_path / "config.json").write_text(json.dumps(settings), encoding="utf-8")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "receipt_nr_counter.cfg").write_text("166", encoding="utf-8")

    with patch("sqlite3.connect", wraps=sqlite3.connect) as opened:
        assert create_season() == target
        assert all(
            call.args[0].startswith(target.as_uri()) for call in opened.call_args_list
        )
    with closing(connect(target)) as db:
        for name in (
            "receipts",
            "receipt_cases",
            "payment_operations",
            "payments",
            "eet_outbox",
            "eet_attempts",
        ):
            assert db.execute(f"SELECT count(*) FROM {name}").fetchone()[0] == 0
        assert next_number(db, "receipt", reserve=False) == "166"
        assert next_number(db, "fiscal", reserve=False) == "1"
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert archive.read_bytes() == b"closed season"
    assert ods.read_bytes() == b"not a spreadsheet"
