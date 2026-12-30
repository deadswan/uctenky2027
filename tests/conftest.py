"""Izolace testů a syntetické doklady pro testy Účtenek."""

from __future__ import annotations

import socket
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, NamedTuple, NoReturn
from unittest.mock import Mock, patch

import pytest

if TYPE_CHECKING:
    import tkinter as tk

    from form2 import ReceiptForm
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test nesmí místo místní náhrady otevřít síťové spojení."""

    def reject_connection(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("Pokus o skutečné síťové spojení v testu")

    monkeypatch.setattr(socket, "create_connection", reject_connection)
    monkeypatch.setattr(socket.socket, "connect", reject_connection)
    monkeypatch.setattr(socket.socket, "connect_ex", reject_connection)


@pytest.fixture
def receipt_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Izoluje konfigurované i relativní cesty od dat aplikace."""
    from lib.SeasonDatabase import create_database

    monkeypatch.chdir(tmp_path)
    create_database(
        tmp_path / "test.db", first_receipt=7, width=3, environment="playground"
    )
    return SimpleNamespace(
        database_environment="playground",
        main_db_file=str(tmp_path / "test.db"),
        main_data_file=str(tmp_path / "test.ods"),
        backup_folder=str(tmp_path / "backup"),
        export_folder=str(tmp_path / "export"),
        pdf_template_location=str(tmp_path / "template.html"),
        pdf_output_folder_single_docs=str(tmp_path / "pdf"),
        pdf_output_folder_weekly_bundles=str(tmp_path / "weekly"),
        archive_pdf_path=str(tmp_path / "archive"),
    )


@pytest.fixture
def dialogs(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Odchytí hlášení validátoru a úložiště na místech jejich použití."""
    messages = Mock()
    monkeypatch.setattr("lib.ReceiptValidator.messagebox", messages)
    monkeypatch.setattr("lib.ReceiptDataManager.messagebox", messages)
    return messages


@pytest.fixture(scope="session")
def tk_root() -> Iterator[tk.Tk]:
    """Poskytne skrytý kořen pro IntVar položek účtenky."""
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    try:
        yield root
    finally:
        root.destroy()


@pytest.fixture
def receipt_manager(
    tk_root: tk.Tk, receipt_config: SimpleNamespace, dialogs: Mock
) -> ReceiptDataManager:
    """Každému testu poskytne vlastní SQLite bez dialogů aplikace."""
    from lib.ReceiptDataManager import ReceiptDataManager

    dialogs.showerror.side_effect = lambda title, message: pytest.fail(
        f"{title}: {message}"
    )
    return ReceiptDataManager(receipt_config)


def _new_receipt(receipt_nr: str, document_id: str) -> Receipt:
    from lib.Receipt import Receipt

    receipt = Receipt()
    receipt.erase()
    receipt.receipt_nr.set_value(receipt_nr)
    receipt.customer_name.set_value(f"Testovací host {receipt_nr}")
    receipt.customer_address.set_value("Testovací adresa, Testov")
    receipt.document_id.set_value(document_id)
    receipt.payment_date.set_value("12.07.2027 14:35:10")
    return receipt


@pytest.fixture
def synthetic_receipts(tk_root: tk.Tk) -> dict[str, Receipt]:
    """Vytvoří pro každý test novou sadu dokladů bez zápisu do databáze."""
    stay = _new_receipt("007", "0012")
    grill = _new_receipt("008", "TEST-008")
    with_fee = _new_receipt("009", "TEST-009")
    with_invoice = _new_receipt("010", "TEST-010")
    fully_paid = _new_receipt("011", "TEST-011")

    for receipt in (stay, fully_paid):
        receipt.challet_1_2_nights.set_count(1)
        receipt.challet_1_2_nights.set_day_count(2)
    stay.account_transfer_flag.set_value(1)
    fully_paid.deposit_invoice_number.set_value("TEST-ZF-011")
    fully_paid.deposit_amount.set_value(2_000)

    grill.aux_item_text.set_value("Zapůjčení grilu")
    grill.aux_item_amount.set_value(100)

    for receipt in (with_fee, with_invoice):
        receipt.challet_3plus_nights.set_count(1)
        receipt.challet_3plus_nights.set_day_count(3)
        receipt.municipal_fee.set_count(2)
        receipt.municipal_fee.set_day_count(3)
    with_invoice.deposit_invoice_number.set_value("TEST-ZF-010")
    with_invoice.deposit_amount.set_value(1_000)

    receipts = {
        "regular_stay": stay,
        "grill_rental": grill,
        "municipal_fee": with_fee,
        "paid_invoice": with_invoice,
        "zero_balance": fully_paid,
    }
    for receipt in receipts.values():
        receipt.calculate_items_price()
        receipt.calculate_total_price()
    return receipts


class SaveFlow(NamedTuple):
    form: ReceiptForm
    render_pdf: Mock
    print_receipt: Mock
    dialogs: Mock

    def save(self, with_print: bool) -> None:
        """Zavolá skutečnou obsluhu zvoleného tlačítka."""
        if with_print:
            self.form.print_button_click_handler()
        else:
            self.form.save_button_click_handler()

    def stored_versions(self) -> list[tuple[str, int, int]]:
        """Druhé spojení vidí jen skutečně potvrzené zápisy."""
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.form.data_manager.db_path)) as connection:
            return connection.execute(
                "SELECT receipt_nr, receipt_ttlp, current_flag FROM receipts ORDER BY id"
            ).fetchall()


@pytest.fixture
def save_flow(
    tk_root: tk.Tk,
    synthetic_receipts: dict[str, Receipt],
    receipt_config: SimpleNamespace,
    dialogs: Mock,
) -> Iterator[SaveFlow]:
    """Spustí skrytý formulář nad testovací SQLite bez tisku a otevření souborů."""
    import tkinter as tk

    from form2 import ReceiptForm
    from lib.FiscalStore import RegisterIdentity

    receipt = synthetic_receipts["regular_stay"]
    number = receipt.receipt_nr.get_value()
    date = receipt.payment_date.get_value()
    dialogs.askretrycancel.return_value = False
    dialogs.askokcancel.return_value = False
    window = tk.Toplevel(tk_root)
    window.withdraw()
    try:
        with (
            patch("form2.Config", return_value=receipt_config),
            patch("form2.messagebox", dialogs),
            patch("form2.simpledialog.askstring", return_value=None),
            patch("lib.ReceiptUIRenderer.messagebox", dialogs),
            patch.object(ReceiptForm, "refocus_main_window"),
            patch("form2.ReceiptPdfRenderer") as renderer,
            patch("form2.os.startfile"),
            patch("lib.ReceiptPrinterManager.Printer") as printer,
        ):
            printer.return_value.print_receipt.return_value = True
            register = RegisterIdentity("playground", "CZ00000019", "11", "TEST")
            with patch("form2.Receipt", return_value=receipt):
                form = ReceiptForm(window, register=register)
            receipt.receipt_nr.set_value(number)
            receipt.payment_date.set_value(date)
            form.enable_form_fields()
            form.update_form()
            yield SaveFlow(
                form,
                renderer.return_value.render_pdf,
                printer.return_value.print_receipt,
                dialogs,
            )
    finally:
        window.destroy()
