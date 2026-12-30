"""Integrita trvalého deníku na izolované souborové SQLite."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta
from multiprocessing import get_context
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

import pytest

from lib.FiscalStore import (
    RegisterIdentity,
    attempt_history,
    enqueue,
    finish_attempt,
    outbox_for_operation,
    outbox_item,
    start_attempt,
)
from lib.Payment import Payment, ReceiptLink, Settlement
from lib.PaymentOperations import FiscalSale, OperationConflict
from lib.PaymentStore import (
    PaymentRequest,
    correct_sale,
    insert_operation,
    insert_payment,
    payment_for_operation,
    payments_for,
    previous_operation,
    request_hash,
)
from lib.SeasonDatabase import connect, create_database, next_number, transaction

if TYPE_CHECKING:
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager

NOW = datetime.fromisoformat("2027-07-12T14:35:10+02:00")
REGISTER = RegisterIdentity("playground", "CZ00000019", "11", "TEST")


def collection_request(amount: int) -> PaymentRequest:
    return PaymentRequest(
        operation_key=uuid4(),
        register=REGISTER,
        amount_czk=amount,
        method="cash",
        paid_at=NOW,
    )


@pytest.fixture
def saved(
    synthetic_receipts: dict[str, Receipt],
    receipt_config: SimpleNamespace,
    dialogs: Mock,
) -> tuple[Path, Payment]:
    from lib.ReceiptDataManager import ReceiptDataManager

    manager = ReceiptDataManager(receipt_config)
    receipt = synthetic_receipts["municipal_fee"]
    assert manager.save_receipt(receipt), dialogs.showerror.call_args
    bill = Settlement.from_saved(receipt, ReceiptLink.from_saved(receipt))
    return manager.db_path, bill.collect(amount_czk=2_652, method="cash", paid_at=NOW)


def test_e04_persistent_payment_refund_and_operation_key(
    saved: tuple[Path, Payment],
) -> None:
    path, payment = saved
    key = uuid4()
    fingerprint = request_hash("collection", 2652)
    with transaction(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        insert_payment(db, key, payment, fingerprint)
    refund = Payment(
        receipt=payment.receipt,
        kind="refund",
        amount_czk=-584,
        municipal_fee_czk=-34,
        method="cash",
        paid_at=NOW + timedelta(days=1),
        original_payment_id=payment.payment_id,
    )
    with transaction(path) as db:
        insert_payment(db, uuid4(), refund, request_hash("refund", -584))
    with closing(connect(path)) as db:
        assert previous_operation(db, key, fingerprint) is not None
        assert payment_for_operation(db, key) == payment
        assert payments_for(db, payment.receipt.case_id) == (payment, refund)
        with pytest.raises(OperationConflict):
            previous_operation(db, key, request_hash("collection", 2653))

    for invalid in (
        replace(refund, payment_id=uuid4(), method="qr"),
        replace(refund, payment_id=uuid4(), original_payment_id=uuid4()),
        replace(refund, payment_id=uuid4(), amount_czk=-69, municipal_fee_czk=-69),
        replace(refund, payment_id=uuid4(), amount_czk=-2001, municipal_fee_czk=0),
    ):
        with pytest.raises(sqlite3.IntegrityError):
            with transaction(path) as db:
                insert_payment(db, uuid4(), invalid, "invalid")
    with closing(connect(path)) as db:
        assert db.execute("SELECT count(*) FROM payment_operations").fetchone()[0] == 2
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_e04_database_rejects_duplicate_and_unlinked_payments(
    saved: tuple[Path, Payment],
) -> None:
    path, payment = saved
    key = uuid4()
    with transaction(path) as db:
        insert_payment(db, key, payment, "original")
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(path) as db:
            insert_payment(db, key, replace(payment, payment_id=uuid4()), "duplicate")
    wrong = replace(payment.receipt, case_id=uuid4())
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(path) as db:
            insert_payment(
                db,
                uuid4(),
                replace(payment, receipt=wrong, payment_id=uuid4()),
                "wrong",
            )
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(path) as db:
            db.execute("UPDATE payments SET eet_amount_czk = 1")
    with closing(connect(path)) as db:
        assert payments_for(db, payment.receipt.case_id) == (payment,)


def test_e05_outbox_preserves_fiscal_snapshot(saved: tuple[Path, Payment]) -> None:
    path, payment = saved
    key = uuid4()
    sale = FiscalSale("001", payment.payment_id, payment.eet_amount_czk, NOW)
    with transaction(path) as db:
        insert_payment(db, key, payment, "initial")
        enqueue(db, key, sale, REGISTER)
    with closing(connect(path)) as db:
        item = outbox_item(db, "001")
        assert item.state == "pending"
        assert item.register == REGISTER
        assert item.data == {
            "eic_popl": "CZ00000019",
            "id_jednotky": "11",
            "id_pokl": "TEST",
            "porad_cis": "001",
            "dat_trzby": NOW.isoformat(),
            "celk_trzba": "2550.00",
        }
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(path) as db:
            db.execute("UPDATE eet_outbox SET amount_czk = 1")
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(path) as db:
            enqueue(db, key, replace(sale, porad_cis="002"), REGISTER)
    with closing(connect(path)) as db:
        assert outbox_for_operation(db, key) == (item,)


def test_e05_correction_parts_are_separate_and_unique(
    saved: tuple[Path, Payment],
) -> None:
    path, payment = saved
    original, correction = uuid4(), uuid4()
    with transaction(path) as db:
        insert_payment(db, original, payment, "original")
        enqueue(db, original, FiscalSale("1", payment.payment_id, 3000, NOW), REGISTER)
        insert_operation(
            db, correction, "correction", payment.receipt.receipt_version_id, "fix"
        )
        enqueue(
            db,
            correction,
            FiscalSale("2", payment.payment_id, -3000, NOW, "1"),
            REGISTER,
        )
        enqueue(
            db,
            correction,
            FiscalSale("3", payment.payment_id, 2550, NOW, "1"),
            REGISTER,
        )
    for amount in (-3000, 2550):
        with pytest.raises(sqlite3.IntegrityError):
            with transaction(path) as db:
                enqueue(
                    db,
                    correction,
                    FiscalSale("4", payment.payment_id, amount, NOW, "1"),
                    REGISTER,
                )
    with closing(connect(path)) as db:
        pair = outbox_for_operation(db, correction)
        assert [(row.part, row.sale.amount_czk) for row in pair] == [
            ("reversal", -3000),
            ("replacement", 2550),
        ]


@pytest.fixture
def queued(saved: tuple[Path, Payment]) -> Path:
    path, payment = saved
    key = uuid4()
    with transaction(path) as db:
        insert_payment(db, key, payment, "initial")
        enqueue(
            db,
            key,
            FiscalSale("001", payment.payment_id, payment.eet_amount_czk, NOW),
            REGISTER,
        )
    return path


def test_e06_lost_reply_retry_and_warning_keep_both_attempts(queued: Path) -> None:
    first = start_attempt(queued, "001", REGISTER, uuid_zpravy=uuid4(), dat_odesl=NOW)
    later = NOW + timedelta(minutes=5)
    with pytest.raises(OperationConflict):
        start_attempt(queued, "001", REGISTER, uuid_zpravy=uuid4(), dat_odesl=later)
    finish_attempt(
        queued,
        first.uuid_zpravy,
        result="uncertain",
        completed_at=NOW + timedelta(seconds=3),
        diagnostic="timeout",
    )
    retry = start_attempt(queued, "001", REGISTER, uuid_zpravy=uuid4(), dat_odesl=later)
    assert first.sale == retry.sale and first.uuid_zpravy != retry.uuid_zpravy
    assert first.prvni_zaslani and not retry.prvni_zaslani
    finish_attempt(
        queued,
        retry.uuid_zpravy,
        result="warning",
        completed_at=later,
        dat_prij=later,
        pok="test-pok",
        diagnostic_code="W1",
    )
    with closing(connect(queued)) as db:
        assert outbox_item(db, "001").state == "warning"
        attempts = attempt_history(db, "001")
        assert [(r["attempt_no"], r["result"], r["pok"]) for r in attempts] == [
            (1, "uncertain", None),
            (2, "warning", "test-pok"),
        ]
        assert attempts[0]["diagnostic"] == "timeout"
        assert attempts[1]["diagnostic_code"] == "W1"
        assert attempts[1]["dat_odesl"] == later.isoformat()
    with pytest.raises(OperationConflict):
        start_attempt(queued, "001", REGISTER, uuid_zpravy=uuid4(), dat_odesl=later)
    with pytest.raises(OperationConflict):
        finish_attempt(queued, first.uuid_zpravy, result="retry", completed_at=later)
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(queued) as db:
            db.execute("UPDATE eet_attempts SET diagnostic = 'new'")


def test_e06_invalid_identity_or_response_does_not_confirm(queued: Path) -> None:
    with pytest.raises(ValueError, match="prostředí"):
        start_attempt(
            queued,
            "001",
            replace(REGISTER, environment="production"),
            uuid_zpravy=uuid4(),
            dat_odesl=NOW,
        )
    key = uuid4()
    start_attempt(queued, "001", REGISTER, uuid_zpravy=key, dat_odesl=NOW)
    with pytest.raises(ValueError, match="POK"):
        finish_attempt(queued, key, result="confirmed", completed_at=NOW)
    with pytest.raises(OperationConflict):
        finish_attempt(queued, uuid4(), result="retry", completed_at=NOW)
    with closing(connect(queued)) as db:
        assert outbox_item(db, "001").state == "sending"
        assert len(attempt_history(db, "001")) == 1
    finish_attempt(
        queued, key, result="verified", completed_at=NOW, diagnostic_code="0"
    )
    with closing(connect(queued)) as db:
        assert outbox_item(db, "001").state == "pending"
        assert attempt_history(db, "001")[0]["pok"] is None


def test_e08_failed_outbox_rolls_back_document_payment_and_both_counters(
    receipt_manager: ReceiptDataManager, synthetic_receipts: dict[str, Receipt]
) -> None:
    path = receipt_manager.db_path
    receipt = synthetic_receipts["municipal_fee"]
    proposal = receipt.receipt_nr.get_value()
    command = collection_request(2_652)
    with transaction(path) as db:
        db.execute(
            """CREATE TRIGGER stop_outbox BEFORE INSERT ON eet_outbox
               BEGIN SELECT RAISE(ABORT, 'test outbox'); END"""
        )
    with pytest.raises(sqlite3.IntegrityError, match="test outbox"):
        receipt_manager.save_with_payment(receipt, command)
    assert receipt.version_id is receipt.case_id is None
    assert receipt.receipt_nr.get_value() == proposal
    with transaction(path) as db:
        for table in (
            "receipts",
            "receipt_cases",
            "payment_operations",
            "payments",
            "eet_outbox",
        ):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert next_number(db, "receipt", reserve=False) == "007"
        assert next_number(db, "fiscal", reserve=False) == "1"
        db.execute("DROP TRIGGER stop_outbox")

    result = receipt_manager.save_with_payment(receipt, command)
    assert result.payment.receipt == ReceiptLink.from_saved(receipt)
    assert receipt.receipt_nr.get_value() == "007"
    assert result.sale is not None and result.sale.porad_cis == "1"
    assert result.sale.amount_czk == 2_550


def test_e08_restart_and_double_click_return_original_payment(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
) -> None:
    from lib.ReceiptDataManager import ReceiptDataManager

    receipt = synthetic_receipts["regular_stay"]
    command = collection_request(2_000)
    first = receipt_manager.save_with_payment(receipt, command)
    reopened = ReceiptDataManager(receipt_config)
    assert reopened.save_with_payment(receipt, command) == first
    with pytest.raises(OperationConflict):
        reopened.save_with_payment(receipt, replace(command, amount_czk=2_001))
    with pytest.raises(OperationConflict, match="již byla uložena"):
        reopened.save_with_payment(receipt, collection_request(2_000))
    with closing(connect(reopened.db_path)) as db:
        assert payments_for(db, first.payment.receipt.case_id) == (first.payment,)
        assert len(outbox_for_operation(db, command.operation_key)) == 1
        assert next_number(db, "receipt", reserve=False) == "008"
        assert next_number(db, "fiscal", reserve=False) == "2"


def test_e08_p06_cash_refund_is_not_a_fiscal_correction(
    receipt_manager: ReceiptDataManager, synthetic_receipts: dict[str, Receipt]
) -> None:
    receipt = synthetic_receipts["grill_rental"]
    receipt.aux_item_amount.set_value(3_000)
    receipt.calculate_total_price()
    first = receipt_manager.save_with_payment(receipt, collection_request(3_000))
    receipt.aux_item_amount.set_value(2_800)
    receipt.calculate_total_price()
    command = replace(
        collection_request(-200),
        original_payment_id=first.payment.payment_id,
        refund_fee_czk=0,
        paid_at=NOW + timedelta(hours=2),
    )
    refund = receipt_manager.save_with_payment(receipt, command)
    assert receipt_manager.save_with_payment(receipt, command) == refund
    with closing(connect(receipt_manager.db_path)) as db:
        movements = payments_for(db, first.payment.receipt.case_id)
        assert [p.amount_czk for p in movements] == [3_000, -200]
        assert [
            r[0] for r in db.execute("SELECT amount_czk FROM eet_outbox ORDER BY rowid")
        ] == [3_000, -200]
        assert next_number(db, "receipt", reserve=False) == "008"


def test_e08_p07_correction_commits_both_parts_or_neither(
    receipt_manager: ReceiptDataManager, synthetic_receipts: dict[str, Receipt]
) -> None:
    path = receipt_manager.db_path
    receipt = synthetic_receipts["grill_rental"]
    receipt.aux_item_amount.set_value(2_800)
    receipt.calculate_total_price()
    assert receipt_manager.save_receipt(receipt)
    link = ReceiptLink.from_saved(receipt)
    actual = Settlement.from_saved(receipt, link).collect(
        amount_czk=2_800, method="cash", paid_at=NOW
    )
    original_key, correction_key = uuid4(), uuid4()
    with transaction(path) as db:
        insert_payment(db, original_key, actual, "P07")
        number = next_number(db, "fiscal", reserve=True)
        enqueue(
            db,
            original_key,
            FiscalSale(number, actual.payment_id, 3_000, NOW),
            REGISTER,
        )
        db.execute(
            """CREATE TRIGGER stop_replacement BEFORE INSERT ON eet_outbox
               WHEN NEW.part='replacement' BEGIN SELECT RAISE(ABORT, 'test P07'); END"""
        )
    attempt = start_attempt(path, number, REGISTER, uuid_zpravy=uuid4(), dat_odesl=NOW)
    finish_attempt(
        path,
        attempt.uuid_zpravy,
        result="confirmed",
        completed_at=NOW,
        dat_prij=NOW,
        pok="test-pok",
    )

    def correct():
        return correct_sale(
            path,
            correction_key,
            number,
            receipt=link,
            corrected_at=NOW + timedelta(minutes=10),
        )

    with pytest.raises(sqlite3.IntegrityError, match="test P07"):
        correct()
    with transaction(path) as db:
        assert not outbox_for_operation(db, correction_key)
        assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
        assert next_number(db, "fiscal", reserve=False) == "2"
        db.execute("DROP TRIGGER stop_replacement")
    result = correct()
    assert correct() == result
    assert result.receipt.case_id == link.case_id
    assert result.receipt.receipt_version_id != link.receipt_version_id
    with closing(connect(path)) as db:
        assert [
            tuple(r)
            for r in db.execute("SELECT id, current_flag FROM receipts ORDER BY id")
        ] == [(link.receipt_version_id, 0), (result.receipt.receipt_version_id, 1)]
        assert [
            (r[0], r[1])
            for r in db.execute(
                "SELECT porad_cis, amount_czk FROM eet_outbox ORDER BY rowid"
            )
        ] == [("1", 3_000), ("2", -3_000), ("3", 2_800)]
        assert payments_for(db, link.case_id) == (actual,)
        assert next_number(db, "fiscal", reserve=False) == "4"


def test_e09_stale_payment_cannot_replace_newer_receipt_or_create_sale(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
) -> None:
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager

    receipt = synthetic_receipts["regular_stay"]
    assert receipt_manager.save_receipt(receipt)
    earlier = ReceiptLink.from_saved(receipt)
    other = ReceiptDataManager(receipt_config)
    stale = Receipt()
    assert other.load_receipt(stale, earlier.receipt_nr)
    receipt.customer_name.set_value("Správný host")
    assert receipt_manager.save_receipt(receipt)
    newer = ReceiptLink.from_saved(receipt)
    stale.customer_name.set_value("Neaktuální host")
    with pytest.raises(OperationConflict, match="mezitím změnil"):
        other.save_with_payment(stale, collection_request(2_000))

    assert ReceiptLink.from_saved(stale) == earlier
    with closing(connect(other.db_path)) as db:
        assert [
            tuple(r)
            for r in db.execute("SELECT id, current_flag FROM receipts ORDER BY id")
        ] == [(earlier.receipt_version_id, 0), (newer.receipt_version_id, 1)]
        for table in ("payments", "payment_operations", "eet_outbox"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert next_number(db, "fiscal", reserve=False) == "1"
        assert next_number(db, "receipt", reserve=False) == "008"

    assert other.load_receipt(stale, newer.receipt_nr)
    assert stale.customer_name.get_value() == "Správný host"
    accepted = other.save_with_payment(stale, collection_request(2_000))
    assert accepted.payment.receipt == newer


def test_e11_p10_external_invoice_is_not_a_local_payment(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
) -> None:
    """Faktura zůstává na dokladu, v deníku a ve frontě je jen doplatek."""
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager

    receipt = synthetic_receipts["paid_invoice"]
    assert receipt_manager.save_receipt(receipt)
    link = ReceiptLink.from_saved(receipt)
    command = collection_request(1_652)
    with pytest.raises(ValueError, match="výpisu"):
        receipt_manager.save_with_payment(receipt, command)
    with closing(connect(receipt_manager.db_path)) as db:
        for table in ("payment_operations", "payments", "eet_outbox", "eet_attempts"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert next_number(db, "fiscal", reserve=False) == "1"

    result = receipt_manager.save_with_payment(
        receipt, replace(command, deposit_verified=True)
    )
    reopened = ReceiptDataManager(receipt_config)
    loaded = Receipt()
    assert reopened.load_receipt(loaded, link.receipt_nr)
    assert ReceiptLink.from_saved(loaded) == result.payment.receipt == link
    assert loaded.deposit_invoice_number.get_value() == "TEST-ZF-010"
    assert loaded.deposit_amount.get_value() == 1_000
    assert loaded.get_total_price() == 2_652
    assert loaded.balance_due.get_value() == 1_652
    with closing(connect(reopened.db_path)) as db:
        assert [
            tuple(row)
            for row in db.execute(
                "SELECT kind, amount_czk, municipal_fee_czk, eet_amount_czk FROM payments"
            )
        ] == [("collection", 1_652, 102, 1_550)]
        assert db.execute("SELECT count(*) FROM eet_outbox").fetchone()[0] == 1
        item = outbox_item(db, "1")
        assert item.operation_key == command.operation_key
        assert item.sale.payment_id == result.payment.payment_id
        assert item.data["celk_trzba"] == "1550.00"
        assert item.state == "pending" and not attempt_history(db, "1")


def test_e12_restart_preserves_versions_counters_and_pending_delivery(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
) -> None:
    from lib.ReceiptDataManager import ReceiptDataManager

    path = receipt_manager.db_path
    first_window = ReceiptDataManager(receipt_config)
    assert first_window.get_next_receipt_number() == "007"
    receipt = synthetic_receipts["regular_stay"]
    assert first_window.save_receipt(receipt)
    receipt.aux_item_text.set_value("Zapůjčení grilu")
    receipt.aux_item_amount.set_value(100)
    receipt.calculate_total_price()
    command = collection_request(2_100)
    issued = first_window.save_with_payment(receipt, command)
    attempt = start_attempt(path, "1", REGISTER, uuid_zpravy=uuid4(), dat_odesl=NOW)
    finish_attempt(
        path,
        attempt.uuid_zpravy,
        result="uncertain",
        completed_at=NOW + timedelta(seconds=3),
        diagnostic="timeout",
    )

    reopened = ReceiptDataManager(receipt_config)
    assert reopened.save_with_payment(receipt, command) == issued
    assert reopened.get_next_receipt_number() == "008"
    with closing(connect(path)) as db:
        assert [
            tuple(row)
            for row in db.execute(
                "SELECT receipt_nr, receipt_ttlp, current_flag FROM receipts ORDER BY id"
            )
        ] == [("007", 2000, 0), ("007", 2100, 1)]
        assert next_number(db, "fiscal", reserve=False) == "2"
        assert payments_for(db, issued.payment.receipt.case_id) == (issued.payment,)
        assert outbox_item(db, "1").state == "uncertain"
        assert attempt_history(db, "1")[0]["diagnostic"] == "timeout"
    retry = start_attempt(
        path, "1", REGISTER, uuid_zpravy=uuid4(), dat_odesl=NOW + timedelta(minutes=5)
    )
    assert retry.sale == attempt.sale and not retry.prvni_zaslani
    second = synthetic_receipts["grill_rental"]
    assert reopened.save_receipt(second)
    assert second.receipt_nr.get_value() == "008"
    with closing(connect(path)) as db:
        assert next_number(db, "fiscal", reserve=False) == "2"
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def _cashier(path: Path, ready: Barrier, guest: str, shared_key: UUID) -> None:
    """Každý proces má vlastní Tk a spojení. Bariéry vynutí stejný výchozí stav."""
    import tkinter as tk

    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager

    root = tk.Tk()
    root.withdraw()
    try:
        with patch("lib.ReceiptDataManager.messagebox") as dialogs:
            manager = ReceiptDataManager(
                SimpleNamespace(main_db_file=path, database_environment="playground")
            )
            receipt = Receipt()
            receipt.erase()
            proposal = manager.get_next_receipt_number()
            assert proposal == "166"
            receipt.receipt_nr.set_value(proposal)
            receipt.customer_name.set_value(guest)
            receipt.customer_address.set_value("Testov")
            receipt.document_id.set_value("0012")
            receipt.aux_item_amount.set_value(500)
            receipt.calculate_total_price()
            ready.wait()
            manager.save_with_payment(receipt, collection_request(500))

            ready.wait()
            assert manager.load_receipt(receipt, "166")
            receipt.note.set_value(guest)
            ready.wait()
            if not manager.save_receipt(receipt):
                dialogs.showerror.assert_called_once()
                assert "mezitím změnil" in dialogs.showerror.call_args.args[1]

            receipt.erase()
            receipt.customer_name.set_value("Společný pokyn")
            receipt.customer_address.set_value("Testov")
            receipt.document_id.set_value("0013")
            receipt.payment_date.set_value("12.07.2027 14:35:10")
            receipt.aux_item_amount.set_value(100)
            receipt.calculate_total_price()
            shared = replace(collection_request(100), operation_key=shared_key)
            ready.wait()
            confirmed = manager.save_with_payment(receipt, shared)
            assert confirmed.payment.receipt.receipt_nr == "168"
    finally:
        root.destroy()


def test_e12_two_cashiers_share_preview_but_not_new_numbers(tmp_path: Path) -> None:
    path = tmp_path / "concurrent.db"
    create_database(path, first_receipt=166, width=3, environment="playground")
    context = get_context("spawn")
    ready = context.Barrier(2, timeout=20)
    shared = uuid4()
    processes = [
        context.Process(target=_cashier, args=(path, ready, guest, shared))
        for guest in ("Test A", "Test B")
    ]
    for process in processes:
        process.start()
    for process in processes:
        process.join()
    assert [process.exitcode for process in processes] == [0, 0]

    with closing(connect(path)) as db:
        assert [
            tuple(row)
            for row in db.execute(
                """SELECT receipt_nr, count(*), sum(current_flag) FROM receipts
               GROUP BY receipt_nr ORDER BY receipt_nr"""
            )
        ] == [("166", 2, 1), ("167", 1, 1), ("168", 1, 1)]
        assert [
            tuple(row)
            for row in db.execute(
                "SELECT receipt_nr, amount_czk FROM payments ORDER BY receipt_nr"
            )
        ] == [("166", 500), ("167", 500), ("168", 100)]
        assert len(outbox_for_operation(db, shared)) == 1
        assert next_number(db, "receipt", reserve=False) == "169"
        assert next_number(db, "fiscal", reserve=False) == "4"
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
