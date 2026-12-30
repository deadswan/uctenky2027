"""Akce recepce nad dočasnou databází, bez tiskárny a sítě."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from unittest.mock import DEFAULT, Mock, patch
from uuid import UUID, uuid4

import pytest

from lib.FiscalStore import (
    RegisterIdentity,
    enqueue,
    finish_attempt,
    outbox_item,
    start_attempt,
)
from lib.PaymentOperations import FiscalSale
from lib.SeasonDatabase import connect, next_number
from tests.eet_fakes import ManualClock

if TYPE_CHECKING:
    import tkinter as tk
    from tkinter import ttk

    from form2 import ReceiptForm
    from lib.ReceptionDialogs import RefundDialog
    from tests.conftest import SaveFlow


def enter(field: ttk.Entry, value: str) -> None:
    field.delete(0, "end")
    field.insert(0, value)


def municipal_stay(form: ReceiptForm) -> None:
    """Chatka na tři noci a dva dospělí, bez ztráty zaměření polí."""
    receipt = form.current_receipt
    enter(receipt.challet_1_2_nights.form_pointer_count, "0")
    enter(receipt.challet_3plus_nights.form_pointer_count, "1")
    enter(receipt.challet_3plus_nights.form_pointer_days, "3")
    enter(receipt.municipal_fee.form_pointer_count, "2")
    enter(receipt.municipal_fee.form_pointer_days, "3")


def reopen(form: ReceiptForm) -> None:
    enter(form.receipt_nr_to_edit_entry, "007")
    form.get_edit_receipt_nr()


ReplyState = Literal["confirmed", "warning", "retry", "uncertain", "rejected"]


def local_reply(form: ReceiptForm, state: ReplyState) -> None:
    path = form.data_manager.db_path
    with closing(connect(path)) as db:
        original = outbox_item(db, "1")
    now = original.sale.dat_trzby + timedelta(seconds=1)
    attempt = start_attempt(
        path, "1", original.register, uuid_zpravy=uuid4(), dat_odesl=now
    )
    accepted = state in ("confirmed", "warning")
    finish_attempt(
        path,
        attempt.uuid_zpravy,
        result=state,
        completed_at=now,
        dat_prij=now if accepted else None,
        pok="test-pok" if accepted else None,
    )


def test_f01_document_and_copy_do_not_collect(save_flow: SaveFlow) -> None:
    form = save_flow.form
    form.save_button.invoke()
    form.copy_button.invoke()

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    save_flow.print_receipt.assert_called_once()
    with closing(connect(form.data_manager.db_path)) as db:
        assert db.execute("SELECT count(*) FROM payments").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM eet_outbox").fetchone()[0] == 0


@pytest.mark.parametrize("with_print", [False, True])
def test_f01_collect_once_independently_of_print(
    save_flow: SaveFlow, with_print: bool
) -> None:
    form = save_flow.form
    form.qr_option.invoke()
    button = form.accept_print_button if with_print else form.accept_button
    save_flow.dialogs.askokcancel.return_value = True
    button.invoke()
    button.invoke()

    save_flow.dialogs.showerror.assert_not_called()
    assert save_flow.print_receipt.call_count == int(with_print)
    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    with closing(connect(form.data_manager.db_path)) as db:
        assert [row[0] for row in db.execute("SELECT amount_czk FROM payments")] == [
            2_000
        ]
        assert [row[0] for row in db.execute("SELECT state FROM eet_outbox")] == [
            "pending"
        ]
        assert db.execute("SELECT count(*) FROM eet_attempts").fetchone()[0] == 0


def test_f01_cancelled_confirmation_has_no_outputs(save_flow: SaveFlow) -> None:
    form = save_flow.form
    form.cash_option.invoke()
    form.accept_print_button.invoke()
    save_flow.dialogs.askokcancel.assert_called_once()
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()


@pytest.mark.parametrize("flag", [0, 1])
def test_f02_legacy_qr_flag_does_not_select_a_new_payment(
    save_flow: SaveFlow, flag: int
) -> None:
    form = save_flow.form
    form.current_receipt.account_transfer_flag.set_value(flag)
    form.save_button.invoke()
    reopen(form)
    assert form.payment_method_var.get() == ""
    assert "hotovost" not in form.receipt_flag_var.get().lower()
    form.accept_button.invoke()
    save_flow.dialogs.showerror.assert_called_once()
    save_flow.dialogs.askokcancel.assert_not_called()
    with closing(connect(form.data_manager.db_path)) as db:
        assert db.execute("SELECT count(*) FROM payments").fetchone()[0] == 0


@pytest.mark.parametrize(("method", "flag"), [("cash", 0), ("qr", 1)])
def test_f02_explicit_method_and_free_text_service(
    save_flow: SaveFlow, method: str, flag: int
) -> None:
    form = save_flow.form
    (form.cash_option if method == "cash" else form.qr_option).invoke()
    form.aux_item_text_entry.insert(0, "Zapůjčení grilu")
    form.aux_item_amount_entry.delete(0, "end")
    form.aux_item_amount_entry.insert(0, "100")
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    with closing(connect(form.data_manager.db_path)) as db:
        row = db.execute(
            """SELECT r.account_transfer_flag, r.aux_item_text, p.method, p.eet_amount_czk
               FROM receipts r JOIN payments p ON p.receipt_version_id = r.id"""
        ).fetchone()
        assert tuple(row) == (flag, "Zapůjčení grilu", method, 2_100)
    form.create_new_receipt()
    assert form.payment_method_var.get() == ""


def test_f03_k02_preview_uses_last_input_before_qr_confirmation(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    municipal_stay(form)
    form.qr_option.invoke()
    form.accept_button.invoke()
    preview = save_flow.dialogs.askokcancel.call_args.args[1]
    for text in (
        "Právě přijímám: 2 652 Kč",
        "QR na recepci",
        "Cena pobytu: 2 652 Kč",
        "Uhrazeno předem: 0 Kč",
        "pro obec: 102 Kč",
        "Pro EET: 2 550 Kč",
        "vydání příkazu",
    ):
        assert text in preview
    assert form.balance_due_var.get() == 2_652
    assert save_flow.stored_versions() == []


def test_f03_k14a_interruption_before_commit_uses_new_confirmation_time(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    clock = ManualClock(datetime.fromisoformat("2027-07-12T10:00:00+02:00"))
    form.save_button.invoke()
    form.cash_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    with patch("form2.payment_time", side_effect=clock.now):
        with patch.object(
            form.data_manager,
            "save_with_payment",
            side_effect=sqlite3.OperationalError("výpadek"),
        ):
            form.accept_button.invoke()
        save_flow.dialogs.showerror.assert_called_once()
        clock.advance(timedelta(minutes=3))
        reopen(form)
        form.cash_option.invoke()
        form.accept_button.invoke()

    with closing(connect(form.data_manager.db_path)) as db:
        rows = db.execute(
            "SELECT paid_at, dat_trzby FROM payments JOIN eet_outbox USING(payment_id)"
        )
        assert [tuple(row) for row in rows] == [(clock.now().isoformat(),) * 2]


def test_f03_lost_result_after_commit_recovers_and_reopening_cannot_collect_again(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.qr_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    manager = form.data_manager
    with patch.object(
        manager,
        "_apply_link",
        wraps=manager._apply_link,
        side_effect=[sqlite3.OperationalError("výpadek"), DEFAULT],
    ):
        form.accept_button.invoke()
    save_flow.dialogs.showerror.assert_not_called()
    save_flow.render_pdf.assert_called_once()
    assert form.current_receipt.version_id is not None
    form.create_new_receipt()
    reopen(form)
    assert form.payment_method_var.get() == "qr"
    assert form.accept_button.instate(["disabled"])
    assert form.accept_print_button.instate(["disabled"])
    form.accept_button.invoke()
    assert "2 000 Kč" in form.payment_summary_var.get()
    save_flow.dialogs.askokcancel.assert_called_once()
    with closing(connect(manager.db_path)) as db:
        assert db.execute("SELECT count(*) FROM payments").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM eet_outbox").fetchone()[0] == 1


def test_f04_p10_verified_invoice_only_reduces_final_collection(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    municipal_stay(form)
    enter(form.deposit_invoice_number_entry, "ZF-001")
    enter(form.deposit_amount_entry, "1000")
    form.qr_option.invoke()
    form.accept_button.invoke()
    assert "výpisu" in save_flow.dialogs.showerror.call_args.args[1]
    save_flow.dialogs.askokcancel.assert_not_called()
    assert save_flow.stored_versions() == []

    form.deposit_verified_check.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    preview = save_flow.dialogs.askokcancel.call_args.args[1]
    assert "Právě přijímám: 1 652 Kč" in preview
    assert "Uhrazeno předem: 1 000 Kč" in preview
    assert "pro obec: 102 Kč" in preview
    assert "Pro EET: 1 550 Kč" in preview
    with closing(connect(form.data_manager.db_path)) as db:
        rows = db.execute(
            """SELECT r.deposit_invoice_number, r.deposit_amount, r.balance_due,
                      p.amount_czk, p.municipal_fee_czk, e.amount_czk
               FROM receipts r JOIN payments p ON p.receipt_version_id = r.id
               JOIN eet_outbox e USING(payment_id)"""
        )
        assert [tuple(row) for row in rows] == [
            ("ZF-001", 1_000, 1_652, 1_652, 102, 1_550)
        ]
        assert db.execute("SELECT count(*) FROM payments").fetchone()[0] == 1


def test_f04_invoice_or_amount_change_requires_fresh_verification(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    enter(form.deposit_amount_entry, "1000")
    form.deposit_verified_check.invoke()
    form.save_button.invoke()
    assert "číslo" in save_flow.dialogs.showerror.call_args.args[1]
    enter(form.deposit_invoice_number_entry, "ZF-002")
    assert not form.deposit_verified_var.get()
    form.deposit_verified_check.invoke()
    enter(form.deposit_amount_entry, "900")
    form.save_button.invoke()
    assert "výpisu" in save_flow.dialogs.showerror.call_args.args[1]
    assert save_flow.stored_versions() == []
    enter(form.deposit_amount_entry, "0")
    form.cash_option.invoke()
    form.accept_button.invoke()
    assert "Právě přijímám: 2 000 Kč" in save_flow.dialogs.askokcancel.call_args.args[1]


def test_f05_zero_balance_only_closes_the_document(save_flow: SaveFlow) -> None:
    form = save_flow.form
    enter(form.deposit_invoice_number_entry, "ZF-007")
    enter(form.deposit_amount_entry, "2000")
    form.deposit_verified_check.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_print_button.invoke()
    assert "Bez doplatku" in form.payment_summary_var.get()
    save_flow.dialogs.askokcancel.assert_not_called()
    assert save_flow.stored_versions() == []
    form.print_button.invoke()
    save_flow.print_receipt.assert_called_once()
    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    reopen(form)
    assert form.accept_button.instate(["disabled"])
    assert form.accept_print_button.instate(["disabled"])
    with closing(connect(form.data_manager.db_path)) as db:
        for table in ("payment_operations", "payments", "eet_outbox"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert next_number(db, "fiscal", reserve=False) == "1"


@pytest.mark.parametrize(
    ("deposit", "message"), [("2653", "převyšuje"), ("2652", "poplatek obci")]
)
def test_f05_clamped_balance_is_not_an_automatic_settlement(
    save_flow: SaveFlow, deposit: str, message: str
) -> None:
    form = save_flow.form
    municipal_stay(form)
    enter(form.deposit_invoice_number_entry, "ZF-007")
    enter(form.deposit_amount_entry, deposit)
    form.deposit_verified_check.invoke()
    form.save_button.invoke()
    assert message in save_flow.dialogs.showerror.call_args.args[1]
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()


def refund(
    flow: SaveFlow, amount: str | None = None, fee: str = "0", *, full: bool = False
) -> None:
    """Vyplní skutečný dialog vratky bez zobrazení okna a čekání na člověka."""
    from lib.ReceptionDialogs import RefundDialog

    def respond(dialog: RefundDialog, window: RefundDialog) -> None:
        if full:
            dialog.fill_remaining()
        elif amount is not None:
            dialog.amount.set(amount)
            dialog.fee.set(fee)
        dialog.ok()
        if dialog.result is None:
            dialog.cancel()

    with (
        patch("tkinter.simpledialog._place_window"),
        patch.object(RefundDialog, "wait_visibility"),
        patch.object(RefundDialog, "grab_set"),
        patch.object(RefundDialog, "wait_window", respond),
        patch("lib.ReceptionDialogs.messagebox", flow.dialogs),
    ):
        flow.form.refund_button.invoke()


def test_f06_k09c_reduced_stay_refunds_qr_and_part_of_fee(save_flow: SaveFlow) -> None:
    form = save_flow.form
    municipal_stay(form)
    form.qr_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    reopen(form)
    receipt = form.current_receipt
    enter(receipt.challet_3plus_nights.form_pointer_count, "0")
    enter(receipt.challet_1_2_nights.form_pointer_count, "1")
    enter(receipt.challet_1_2_nights.form_pointer_days, "2")
    enter(receipt.municipal_fee.form_pointer_days, "2")
    refund(save_flow)
    save_flow.dialogs.showerror.assert_not_called()
    preview = save_flow.dialogs.askokcancel.call_args.args[1]
    assert "QR na recepci" in preview and "Právě vracím: 584 Kč" in preview
    assert "pro obec 34 Kč" in preview and "Pro EET: -550 Kč" in preview
    assert save_flow.stored_versions() == [("007", 2_652, 0), ("007", 2_068, 1)]
    with closing(connect(form.data_manager.db_path)) as db:
        original, returned = db.execute("SELECT * FROM payments ORDER BY rowid")
        assert returned["original_payment_id"] == original["payment_id"]
        assert returned["receipt_version_id"] != original["receipt_version_id"]
        assert returned["method"] == original["method"] == "qr"
        assert (returned["amount_czk"], returned["municipal_fee_czk"]) == (-584, -34)
        assert [
            r[0] for r in db.execute("SELECT amount_czk FROM eet_outbox ORDER BY rowid")
        ] == [2_550, -550]


def test_f06_p06_only_refundable_balance_and_revised_items(save_flow: SaveFlow) -> None:
    form = save_flow.form
    enter(form.aux_item_text_entry, "Další služby")
    enter(form.aux_item_amount_entry, "1000")
    form.cash_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    refund(save_flow, "200")
    assert "položky" in save_flow.dialogs.showerror.call_args.args[1]
    reopen(form)
    enter(form.aux_item_amount_entry, "800")
    refund(save_flow, "200")
    for amount, fee in (("2801", "0"), ("10", "1"), ("0", "0"), ("0.5", "0")):
        refund(save_flow, amount, fee)
    assert save_flow.dialogs.showerror.call_count == 5
    assert save_flow.dialogs.askokcancel.call_count == 2
    assert save_flow.stored_versions() == [("007", 3_000, 0), ("007", 2_800, 1)]
    with closing(connect(form.data_manager.db_path)) as db:
        assert [
            tuple(r)
            for r in db.execute(
                "SELECT method, amount_czk FROM payments ORDER BY rowid"
            )
        ] == [("cash", 3_000), ("cash", -200)]
        assert [
            r[0] for r in db.execute("SELECT amount_czk FROM eet_outbox ORDER BY rowid")
        ] == [3_000, -200]


def test_f06_full_refund_preserves_original_and_issues_zero_document(
    save_flow: SaveFlow,
) -> None:
    from pypdf import PdfReader

    from lib.Printer import Printer
    from lib.ReceiptPdfRenderer import ReceiptPdfRenderer

    form = save_flow.form
    receipt = form.current_receipt
    enter(receipt.challet_1_2_nights.form_pointer_days, "1")
    enter(receipt.municipal_fee.form_pointer_count, "2")
    enter(receipt.municipal_fee.form_pointer_days, "1")
    form.cash_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    save_flow.dialogs.askokcancel.return_value = False
    refund(save_flow, full=True)
    assert receipt.get_total_price() == 1_034
    assert save_flow.stored_versions() == [("007", 1_034, 1)]

    template = Path(__file__).resolve().parents[1] / "template" / "receiptTemplate.html"
    save_flow.render_pdf.side_effect = ReceiptPdfRenderer(template).render_pdf
    save_flow.dialogs.askokcancel.return_value = True
    refund(save_flow, full=True)
    save_flow.dialogs.showerror.assert_not_called()
    assert save_flow.stored_versions() == [("007", 1_034, 0), ("007", 0, 1)]
    assert form.total_price_var.get() == 0
    assert form.refund_button.instate(["disabled"])
    assert form.accept_button.instate(["disabled"])
    with (
        patch("lib.Printer.Serial") as port,
        patch("lib.ReceiptPrinterManager.Printer", Printer),
    ):
        form.copy_button.invoke()
    printed = "\n".join(c.args[0] for c in port.return_value.textln.call_args_list)
    pdf = PdfReader(save_flow.render_pdf.call_args.args[1])
    for output in (pdf.pages[0].extract_text(), printed, receipt.get_archive_text()):
        assert "Opravný doklad: vráceno 1034 Kč" in " ".join(output.split())
    with closing(connect(form.data_manager.db_path)) as db:
        assert [
            r[0] for r in db.execute("SELECT amount_czk FROM eet_outbox ORDER BY rowid")
        ] == [1_000, -1_000]


@pytest.mark.parametrize("state", ["confirmed", "warning"])
def test_f07_p07_correct_only_reported_amount_not_the_payment(
    save_flow: SaveFlow, state: Literal["confirmed", "warning"]
) -> None:
    def misreported(
        db: sqlite3.Connection, key: UUID, sale: FiscalSale, register: RegisterIdentity
    ) -> None:
        enqueue(db, key, replace(sale, amount_czk=3_000), register)

    form = save_flow.form
    enter(form.aux_item_amount_entry, "800")
    form.cash_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    with patch("lib.PaymentStore.enqueue", side_effect=misreported):
        form.accept_button.invoke()
    assert form.correct_button.instate(["disabled"])
    local_reply(form, state)
    reopen(form)
    assert not form.correct_button.instate(["disabled"])
    save_flow.dialogs.askokcancel.return_value = False
    form.correct_button.invoke()
    assert save_flow.stored_versions() == [("007", 2_800, 1)]
    save_flow.dialogs.askokcancel.return_value = True
    form.correct_button.invoke()
    form.correct_button.invoke()
    save_flow.dialogs.showerror.assert_not_called()
    assert "Hostovi nic nevracejte" in save_flow.dialogs.askokcancel.call_args.args[1]
    assert (
        "Bez pohybu peněz" in save_flow.render_pdf.call_args.args[0]["adjustment_text"]
    )
    assert save_flow.stored_versions() == [("007", 2_800, 0), ("007", 2_800, 1)]
    reopen(form)
    assert form.correct_button.instate(["disabled"])
    with closing(connect(form.data_manager.db_path)) as db:
        assert [
            tuple(r) for r in db.execute("SELECT kind, amount_czk FROM payments")
        ] == [("collection", 2_800)]
        assert [
            tuple(r)
            for r in db.execute(
                "SELECT amount_czk, original_number FROM eet_outbox ORDER BY rowid"
            )
        ] == [(3_000, None), (-3_000, "1"), (2_800, "1")]
        link = db.execute(
            "SELECT base_version_id, receipt_version_id FROM payment_operations WHERE kind = 'correction'"
        ).fetchone()
        assert link[0] != link[1] == form.current_receipt.version_id
        assert next_number(db, "receipt", reserve=False) == "008"


def test_f07_k25_typo_guest_edit_and_refund_are_distinct(save_flow: SaveFlow) -> None:
    form = save_flow.form
    form.save_button.invoke()
    reopen(form)
    receipt = form.current_receipt
    enter(receipt.challet_1_2_nights.form_pointer_days, "1")
    enter(receipt.municipal_fee.form_pointer_count, "2")
    enter(receipt.municipal_fee.form_pointer_days, "1")
    form.save_button.invoke()
    with closing(connect(form.data_manager.db_path)) as db:
        assert db.execute("SELECT count(*) FROM eet_outbox").fetchone()[0] == 0
    form.qr_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    local_reply(form, "confirmed")
    reopen(form)
    assert form.correct_button.instate(["disabled"])
    enter(form.client_name_entry, "Jiný testovací host")
    enter(form.client_address_entry, "Testov 12")
    enter(form.document_id_entry, "0005")
    form.save_button.invoke()
    save_flow.dialogs.showerror.assert_not_called()
    reopen(form)
    assert form.document_id_entry.get() == "0005"
    enter(form.aux_item_amount_entry, "1")
    form.save_button.invoke()
    assert "Po inkasu" in save_flow.dialogs.showerror.call_args.args[1]
    reopen(form)
    refund(save_flow, full=True)
    with closing(connect(form.data_manager.db_path)) as db:
        assert [
            r[0] for r in db.execute("SELECT receipt_ttlp FROM receipts ORDER BY id")
        ] == [2_000, 1_034, 1_034, 0]
        assert [
            tuple(r)
            for r in db.execute(
                "SELECT amount_czk, method FROM payments ORDER BY rowid"
            )
        ] == [(1_034, "qr"), (-1_034, "qr")]
        assert [
            r[0] for r in db.execute("SELECT amount_czk FROM eet_outbox ORDER BY rowid")
        ] == [1_000, -1_000]


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ("confirmed", "EET potvrzeno"),
        ("warning", "EET potvrzeno s varováním"),
        ("retry", "EET čeká na opakování"),
        ("uncertain", "EET čeká – výsledek nejistý"),
        ("rejected", "EET vyžaduje zásah"),
    ],
)
def test_f08_reopen_shows_journal_instead_of_guessing_from_print(
    save_flow: SaveFlow, state: ReplyState, message: str
) -> None:
    form = save_flow.form
    form.cash_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    form.accept_button.invoke()
    local_reply(form, state)
    form.create_new_receipt()
    assert "Platba uložena" not in form.results.payment.get()
    reopen(form)
    assert form.results.payment.get() == "Platba uložena"
    assert message in form.results.eet.get()
    assert form.accept_button.instate(["disabled"])
    if state == "rejected":
        refund(save_flow, full=True)
        assert "vyžaduje zásah" in form.results.eet.get()
        assert "EET čeká" in form.results.eet.get()
        assert "Vratka uložena" in form.results.payment.get()


def test_f08_payment_and_eet_survive_pdf_error_and_successful_copy(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.qr_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    save_flow.render_pdf.side_effect = OSError("Chyba úložiště")
    form.accept_print_button.invoke()
    assert form.results.document.get() == "Doklad uložen"
    assert form.results.payment.get() == "Platba uložena"
    assert "EET čeká" in form.results.eet.get()
    assert "Tisk neproveden" in form.results.printer.get()
    assert "Platba uložena" in save_flow.dialogs.askretrycancel.call_args.args[1]
    form.copy_button.invoke()
    assert form.results.printer.get() == "Vytištěno"
    assert "PDF selhalo" in form.results.pdf.get()
    assert "EET čeká" in form.results.eet.get()
    save_flow.render_pdf.assert_called_once()


def test_f08_unverifiable_commit_does_not_offer_second_collection(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.qr_option.invoke()
    save_flow.dialogs.askokcancel.return_value = True
    with (
        patch.object(
            form.data_manager,
            "save_with_payment",
            side_effect=sqlite3.OperationalError("DB"),
        ),
        patch.object(
            form.data_manager,
            "recover_payment",
            side_effect=sqlite3.OperationalError("DB"),
        ),
    ):
        form.accept_print_button.invoke()
    assert "nelze ověřit" in form.results.payment.get()
    assert "vyžaduje zásah" in form.results.eet.get()
    assert form.accept_button.instate(["disabled"])
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()


def test_f09_demo_qr_with_offline_printer_is_isolated_and_never_collects_twice(
    tk_root: tk.Tk, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dialogs: Mock
) -> None:
    import tkinter as tk

    from pypdf import PdfReader

    from form2 import ReceiptForm, main

    monkeypatch.chdir(tmp_path)
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text("166", encoding="utf-8")
    sessions: list[Path] = []
    dialogs.askokcancel.return_value = True
    dialogs.askretrycancel.side_effect = [True, False, False]

    def exercise(directory: Path) -> None:
        sessions.append(directory)
        window = tk.Toplevel(tk_root)
        window.withdraw()
        try:
            form = ReceiptForm(window, training_dir=directory)
            assert "NÁCVIK" in window.title()
            assert form.export_button.instate(["disabled"])
            assert form.current_receipt.version_id is None
            assert form.payment_method_var.get() == ""
            assert form.total_price_var.get() == 2_652
            assert form.data_manager.db_path.parent == directory
            form.qr_option.invoke()
            form.accept_print_button.invoke()
            preview = dialogs.askokcancel.call_args.args[1]
            assert "NÁCVIK" in preview and "vydání příkazu" in preview
            assert "Právě přijímám: 2 652 Kč" in preview
            assert "pro obec: 102 Kč" in preview and "Pro EET: 2 550 Kč" in preview
            assert form.results.payment.get() == "Platba uložena"
            assert "EET čeká" in form.results.eet.get()
            assert form.results.printer.get() == "Tisk se nezdařil"
            assert form.results.pdf.get() == "PDF uloženo"
            assert form.accept_button.instate(["disabled"])
            assert form.accept_print_button.instate(["disabled"])
            form.copy_button.invoke()
            reopen(form)
            form.accept_print_button.invoke()
            assert "2 652 Kč" in form.payment_summary_var.get()
            assert "Obec: 102 Kč" in form.payment_summary_var.get()
            assert "Pro EET: 2 550 Kč" in form.payment_summary_var.get()
            dialogs.askokcancel.assert_called_once()
            assert dialogs.askretrycancel.call_count == 3
            for call in dialogs.askretrycancel.call_args_list:
                assert "Platba uložena" in call.args[1] and "EET čeká" in call.args[1]
                assert "Opakovat pouze tisk" in call.args[1]
            with closing(connect(form.data_manager.db_path)) as db:
                assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
                assert (
                    db.execute("SELECT count(*) FROM payment_operations").fetchone()[0]
                    == 1
                )
                assert [
                    tuple(row)
                    for row in db.execute(
                        "SELECT receipt_nr, method, amount_czk, municipal_fee_czk FROM payments"
                    )
                ] == [("007", "qr", 2_652, 102)]
                assert [
                    tuple(row)
                    for row in db.execute(
                        "SELECT environment, amount_czk, state FROM eet_outbox"
                    )
                ] == [("playground", 2_550, "pending")]
                assert (
                    db.execute("SELECT count(*) FROM eet_attempts").fetchone()[0] == 0
                )
                assert next_number(db, "receipt", reserve=False) == "008"
                assert next_number(db, "fiscal", reserve=False) == "2"
            [pdf] = (directory / "pdf").glob("*.pdf")
            with pdf.open("rb") as stream:
                assert "NEPLATNÝ DOKLAD" in PdfReader(stream).pages[0].extract_text()
        finally:
            window.destroy()

    with (
        patch("form2.run_application", side_effect=exercise),
        patch("form2.messagebox", dialogs),
        patch.object(ReceiptForm, "refocus_main_window"),
        patch("form2.Config") as real_config,
        patch("form2.ReceiptPrinterManager") as hardware,
        patch("form2.os.startfile") as viewer,
    ):
        main(["--demo"])
    real_config.assert_not_called()
    hardware.assert_not_called()
    viewer.assert_not_called()
    dialogs.showerror.assert_not_called()
    assert counter.read_text(encoding="utf-8") == "166"
    assert len(sessions) == 1 and not sessions[0].exists()
