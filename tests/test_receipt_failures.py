"""Uložení dokladu a poruchové cesty skrytého formuláře."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

import pytest

if TYPE_CHECKING:
    from lib.Receipt import Receipt
    from tests.conftest import SaveFlow


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("client_name_entry", "Vyplňte jméno plátce"),
        ("document_id_entry", "Vyplňte číslo OP nebo pasu"),
        ("client_address_entry", "Vyplňte adresu plátce"),
        ("payment_date_entry", "Vyplňte datum platby"),
    ],
)
def test_uc03_missing_document_field_stops_save(
    save_flow: SaveFlow, field: str, message: str
) -> None:
    """Neúplný doklad vyvolá hlášení bez zápisu, výstupů nebo modálního okna."""
    getattr(save_flow.form, field).delete(0, "end")
    save_flow.form.print_button_click_handler()

    save_flow.dialogs.showerror.assert_called_once_with("Chyba", message)
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()


def test_uc03_fully_paid_receipt_needs_no_new_payment(save_flow: SaveFlow) -> None:
    """Doklad lze uložit s textovým datem i bez nového inkasa."""
    form = save_flow.form
    form.payment_date_entry.delete(0, "end")
    form.payment_date_entry.insert(0, "12.07.2027")
    form.deposit_invoice_number_entry.insert(0, "TEST-ZF-007")
    form.deposit_amount_entry.delete(0, "end")
    form.deposit_amount_entry.insert(0, "2000")
    form.deposit_verified_check.invoke()

    form.save_button_click_handler()

    save_flow.dialogs.showerror.assert_not_called()
    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    assert form.balance_due_var.get() == 0


def test_uc02_failed_lookup_clears_previous_guest_and_blocks_save(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.save_button_click_handler()
    form.receipt_nr_to_edit_entry.insert(0, "999")

    form.get_edit_receipt_nr()

    save_flow.dialogs.showerror.assert_called_once()
    assert form.current_receipt.version_id is None
    assert form.receipt_number_var.get() == "0"
    assert form.client_name_entry.get() == form.document_id_entry.get() == ""
    assert form.client_address_entry.get() == ""
    assert form.total_price_var.get() == form.balance_due_var.get() == 0
    assert form.client_name_entry.instate(["disabled"])
    assert form.save_button.instate(["disabled"])
    assert form.print_button.instate(["disabled"])
    assert form.copy_button.instate(["disabled"])
    assert save_flow.stored_versions() == [("007", 2_000, 1)]


def test_uc02_edit_uses_loaded_version_and_new_receipt_starts_clean(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.save_button_click_handler()
    original_id = form.current_receipt.version_id
    assert original_id is not None
    form.create_new_receipt()
    assert form.current_receipt.version_id is None
    assert form.copy_button.instate(["disabled"])
    form.receipt_nr_to_edit_entry.insert(0, "007")
    form.get_edit_receipt_nr()
    assert form.current_receipt.version_id == original_id
    assert form.document_id_entry.get() == "0012"
    assert not form.save_button.instate(["disabled"])
    assert not form.copy_button.instate(["disabled"])

    form.aux_item_amount_entry.delete(0, "end")
    form.aux_item_amount_entry.insert(0, "100")
    form.save_button_click_handler()

    assert form.current_receipt.version_id != original_id
    assert save_flow.stored_versions() == [("007", 2_000, 0), ("007", 2_100, 1)]


def test_uc06_stale_edit_does_not_replace_newer_version(save_flow: SaveFlow) -> None:
    from lib.Receipt import Receipt

    form = save_flow.form
    form.save_button_click_handler()
    form.receipt_nr_to_edit_entry.insert(0, "007")
    form.get_edit_receipt_nr()
    other = Receipt()
    assert form.data_manager.load_receipt(other, "007")
    other.aux_item_amount.set_value(100)
    other.calculate_total_price()
    assert form.data_manager.save_receipt(other)

    form.save_button_click_handler()

    save_flow.dialogs.showerror.assert_called_once()
    assert "mezitím změnil" in save_flow.dialogs.showerror.call_args.args[1]
    assert save_flow.stored_versions() == [("007", 2_000, 0), ("007", 2_100, 1)]
    save_flow.render_pdf.assert_called_once()


def test_e07_stale_preview_gets_new_number_without_overwrite(
    save_flow: SaveFlow, synthetic_receipts: dict[str, Receipt]
) -> None:
    form = save_flow.form
    other = synthetic_receipts["grill_rental"]
    other.receipt_nr.set_value("007")
    assert form.data_manager.save_receipt(other)
    form.save_button_click_handler()

    assert form.receipt_number_var.get() == "008"
    assert form.current_receipt.receipt_nr.get_value() == "008"
    assert save_flow.render_pdf.call_args.args[0]["receiptNr"] == "008"
    assert save_flow.stored_versions() == [("007", 100, 1), ("008", 2_000, 1)]
    assert form.data_manager.get_next_receipt_number() == "009"
    save_flow.dialogs.showerror.assert_not_called()


def test_e07_cancelled_draft_and_edit_do_not_consume_numbers(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    assert form.data_manager.get_next_receipt_number() == "007"
    form.save_button_click_handler()
    form.create_new_receipt()
    form.create_new_receipt()
    assert form.receipt_number_var.get() == "008 (návrh)"
    form.receipt_nr_to_edit_entry.insert(0, "007")
    form.get_edit_receipt_nr()
    form.save_button_click_handler()
    form.copy_button_click_handler()
    assert form.data_manager.get_next_receipt_number() == "008"
    assert save_flow.stored_versions() == [("007", 2_000, 0), ("007", 2_000, 1)]


def test_e07_only_register_start_applies_higher_receipt_number(
    save_flow: SaveFlow, tmp_path: Path, synthetic_receipts: dict[str, Receipt]
) -> None:
    """Změna souboru se uplatní až při novém spuštění pokladny, ne v archivu."""
    from archiver import ArchiverForm
    from form2 import ReceiptForm

    form = save_flow.form
    form.save_button_click_handler()
    counter = tmp_path / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text("166", encoding="utf-8")
    with (
        patch("archiver.Config", return_value=form.config),
        patch.object(ArchiverForm, "create_form"),
    ):
        ArchiverForm(Mock())
    assert form.data_manager.get_next_receipt_number() == "008"

    with patch.object(ReceiptForm, "create_form"):
        restarted = ReceiptForm(Mock())
        assert restarted.data_manager.get_next_receipt_number() == "166"
        assert restarted.data_manager.save_receipt(synthetic_receipts["grill_rental"])
        assert save_flow.stored_versions() == [("007", 2_000, 1), ("166", 100, 1)]
        assert ReceiptForm(Mock()).data_manager.get_next_receipt_number() == "167"
        counter.write_text("200", encoding="utf-8")
        assert ReceiptForm(Mock()).data_manager.get_next_receipt_number() == "200"


def test_e07_damaged_counter_never_falls_back_to_one(save_flow: SaveFlow) -> None:
    form = save_flow.form
    with closing(sqlite3.connect(form.data_manager.db_path)) as db, db:
        db.execute("DELETE FROM counters WHERE name = 'receipt'")
    assert form.data_manager.get_next_receipt_number() is None
    form.save_button_click_handler()
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()
    assert "čítač" in save_flow.dialogs.showerror.call_args.args[1]


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc05_save_reads_rows_without_focus_out(
    save_flow: SaveFlow, with_print: bool
) -> None:
    """Potvrzení přečte i počet a noci, které dosud nevyvolaly FocusOut."""
    form = save_flow.form
    fee = form.current_receipt.municipal_fee
    for entry, value in (
        (fee.form_pointer_count, "2"),
        (fee.form_pointer_days, "3"),
        (form.current_receipt.challet_1_2_nights.form_pointer_days, "1"),
    ):
        entry.delete(0, "end")
        entry.insert(0, value)

    save_flow.save(with_print)

    assert save_flow.stored_versions() == [("007", 1_102, 1)]
    assert fee.form_pointer_total.get() == 102
    assert form.total_price_var.get() == form.balance_due_var.get() == 1_102
    save_flow.render_pdf.assert_called_once()
    assert save_flow.render_pdf.call_args.args[0]["mFee_ttlP"] == 102
    if with_print:
        save_flow.print_receipt.assert_called_once()
    else:
        save_flow.print_receipt.assert_not_called()
    assert form.print_button.instate(["disabled"])
    assert form.save_button.instate(["disabled"])
    save_flow.dialogs.askretrycancel.assert_not_called()


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc05_invalid_unfocused_row_stops_save(
    save_flow: SaveFlow, with_print: bool
) -> None:
    """Neplatný vstup nelze uložit se starým mezisoučtem."""
    days = save_flow.form.current_receipt.challet_1_2_nights.form_pointer_days
    days.delete(0, "end")
    days.insert(0, "x")

    save_flow.save(with_print)

    save_flow.dialogs.showerror.assert_called_once()
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc06_sqlite_failure_before_output(
    save_flow: SaveFlow, with_print: bool
) -> None:
    """Po chybě zápisu zůstane doklad připravený k uložení bez výstupů."""
    with closing(sqlite3.connect(save_flow.form.data_manager.db_path)) as connection:
        connection.execute(
            """
            CREATE TRIGGER fail_insert BEFORE INSERT ON receipts
            BEGIN SELECT RAISE(ABORT, 'B05 SQLite'); END
            """
        )
        connection.commit()

    save_flow.save(with_print)

    assert save_flow.stored_versions() == []
    save_flow.dialogs.showerror.assert_called_once()
    message = save_flow.dialogs.showerror.call_args.args[1]
    assert "B05 SQLite" in message
    assert "nevybírejte peníze znovu" in message
    save_flow.dialogs.showinfo.assert_not_called()
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()
    assert not save_flow.form.save_button.instate(["disabled"])
    assert not save_flow.form.print_button.instate(["disabled"])
    assert not save_flow.form.client_name_entry.instate(["disabled"])

    with closing(sqlite3.connect(save_flow.form.data_manager.db_path)) as connection:
        connection.execute("DROP TRIGGER fail_insert")
        connection.commit()
    save_flow.save(with_print)

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    save_flow.render_pdf.assert_called_once()
    assert save_flow.print_receipt.call_count == int(with_print)


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc08_pdf_failure_after_save(save_flow: SaveFlow, with_print: bool) -> None:
    """Po odmítnutí opakování PDF zůstává jedna uložená verze bez termotisku."""
    save_flow.render_pdf.side_effect = RuntimeError("B05 PDF")

    save_flow.save(with_print)

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    assert save_flow.form.save_button.instate(["disabled"])
    save_flow.dialogs.askretrycancel.assert_called_once()
    assert "B05 PDF" in save_flow.dialogs.askretrycancel.call_args.args[1]
    save_flow.print_receipt.assert_not_called()


def test_uc08_retry_pdf_does_not_duplicate_save_or_print(save_flow: SaveFlow) -> None:
    save_flow.render_pdf.side_effect = [OSError("PDF"), None]
    save_flow.dialogs.askretrycancel.side_effect = [True]

    save_flow.save(with_print=True)

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    assert save_flow.render_pdf.call_count == 2
    save_flow.print_receipt.assert_called_once()


def test_uc07_printer_failure_after_save(save_flow: SaveFlow) -> None:
    """Zrušení opakovaného tisku neodemkne již uložený doklad."""
    save_flow.print_receipt.side_effect = OSError("B05 termotisk")

    save_flow.form.print_button_click_handler()

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    save_flow.render_pdf.assert_called_once()
    save_flow.print_receipt.assert_called_once()
    assert (
        save_flow.print_receipt.call_args.args[0].version_id
        == save_flow.form.current_receipt.version_id
    )
    save_flow.dialogs.askretrycancel.assert_called_once()
    message = save_flow.dialogs.askretrycancel.call_args.args[1]
    assert "Doklad 007 je uložen" in message
    assert "Tisk se nezdařil" in message
    assert save_flow.form.results.printer.get() == "Tisk se nezdařil"
    assert save_flow.form.results.pdf.get() == "PDF uloženo"
    assert save_flow.form.results.payment.get() == "Bez platby na recepci"
    assert save_flow.form.print_button.instate(["disabled"])
    assert save_flow.form.save_button.instate(["disabled"])


def test_uc07_unavailable_printer_retries_only_output(save_flow: SaveFlow) -> None:
    save_flow.dialogs.askretrycancel.side_effect = [True]
    device = Mock()
    device.print_receipt.return_value = True
    with patch(
        "lib.ReceiptPrinterManager.Printer", side_effect=[OSError("COM1"), device]
    ):
        save_flow.form.print_button_click_handler()

    assert (
        "Tiskárna není dostupná" in save_flow.dialogs.askretrycancel.call_args.args[1]
    )
    device.print_receipt.assert_called_once()
    assert (
        device.print_receipt.call_args.args[0].version_id
        == save_flow.form.current_receipt.version_id
    )
    device.close_printer.assert_called_once()
    save_flow.render_pdf.assert_called_once()
    assert save_flow.stored_versions() == [("007", 2_000, 1)]


def test_uc07_retry_after_partial_print_does_not_save_again(
    save_flow: SaveFlow,
) -> None:
    save_flow.print_receipt.side_effect = [OSError("Přerušený tisk"), True]
    save_flow.dialogs.askretrycancel.side_effect = [True]

    save_flow.form.print_button_click_handler()
    save_flow.form.print_button_click_handler()

    assert save_flow.print_receipt.call_count == 2
    save_flow.dialogs.askretrycancel.assert_called_once()
    save_flow.render_pdf.assert_called_once()
    assert save_flow.stored_versions() == [("007", 2_000, 1)]


def test_uc07_failed_printer_setup_releases_device(
    synthetic_receipts: dict[str, Receipt],
) -> None:
    from lib.ReceiptPrinterManager import PrintResult, ReceiptPrinterManager

    with patch("lib.ReceiptPrinterManager.Printer") as factory:
        device = factory.return_value
        device.p.charcode.side_effect = OSError("COM1")
        manager = ReceiptPrinterManager()
        result = manager.print_receipt(synthetic_receipts["regular_stay"])
        manager.close()

    assert result is PrintResult.UNAVAILABLE
    assert manager.get_init_error() == "COM1"
    device.print_receipt.assert_not_called()
    device.close_printer.assert_called_once()


def test_uc07_five_copies_preserve_selected_version_and_historical_price(
    save_flow: SaveFlow,
) -> None:
    """Kopie nečte dnešní ceny, novější verzi ani rozepsané změny."""
    from lib.Receipt import Receipt

    form = save_flow.form
    stay = form.current_receipt.challet_1_2_nights
    stay.price = 700
    stay.calculate_price()
    form.save_button_click_handler()
    selected = form.current_receipt.version_id
    assert not form.copy_button.instate(["disabled"])

    other = Receipt()
    assert form.data_manager.load_receipt(other, "007")
    other.aux_item_amount.set_value(100)
    other.calculate_total_price()
    assert form.data_manager.save_receipt(other)
    form.current_receipt.customer_name.set_value("Neuložená změna")

    for _ in range(5):
        form.copy_button.invoke()

    assert save_flow.print_receipt.call_count == 5
    for call in save_flow.print_receipt.call_args_list:
        copy = call.args[0]
        assert copy.version_id == selected
        assert copy.customer_name.get_value() == "Testovací host 007"
        assert copy.challet_1_2_nights.unit_price_text() == "700,-"
        assert copy.get_total_price() == copy.balance_due.get_value() == 1_400
    assert form.current_receipt.customer_name.get_value() == "Neuložená změna"
    assert save_flow.stored_versions() == [("007", 1_400, 0), ("007", 1_500, 1)]
    save_flow.render_pdf.assert_called_once()


def test_uc07_missing_version_does_not_print_a_different_receipt(
    save_flow: SaveFlow,
) -> None:
    form = save_flow.form
    form.save_button_click_handler()
    form.current_receipt.version_id = -1

    form.copy_button_click_handler()

    save_flow.dialogs.showerror.assert_called_once()
    save_flow.print_receipt.assert_not_called()
    assert save_flow.stored_versions() == [("007", 2_000, 1)]


@pytest.mark.parametrize(("flag", "label"), [(1, "ano"), (0, "ne")])
def test_uc08_pdf_and_thermal_print_use_saved_qr_flag(
    save_flow: SaveFlow, flag: int, label: str
) -> None:
    """Změna formuláře po zápisu nesmí ovlivnit data na papíře ani v PDF."""
    from pypdf import PdfReader

    from lib.Printer import Printer
    from lib.ReceiptPdfRenderer import ReceiptPdfRenderer

    form = save_flow.form
    (form.qr_option if flag else form.cash_option).invoke()
    template = Path(__file__).resolve().parents[1] / "template" / "receiptTemplate.html"
    save_flow.render_pdf.side_effect = ReceiptPdfRenderer(template).render_pdf

    def change_after_save(_title: str, _message: str) -> None:
        form.current_receipt.account_transfer_flag.set_value(1 - flag)
        form.current_receipt.total_price.set_value(999)

    save_flow.dialogs.showinfo.side_effect = change_after_save
    with (
        patch("lib.Printer.Serial") as port,
        patch("lib.ReceiptPrinterManager.Printer", Printer),
    ):
        form.print_button_click_handler()

    save_flow.dialogs.askretrycancel.assert_not_called()
    printed = "\n".join(c.args[0] for c in port.return_value.textln.call_args_list)
    pdf = PdfReader(save_flow.render_pdf.call_args.args[1])
    pdf_text = " ".join(page.extract_text() for page in pdf.pages)
    for output in (printed, pdf_text):
        text = " ".join(output.split())
        assert f"QR platba: {label}" in text
        assert "hotovost" not in text.lower()
        assert "007" in text and "2000" in text
    assert "0012" in pdf_text
    assert save_flow.stored_versions() == [("007", 2_000, 1)]
