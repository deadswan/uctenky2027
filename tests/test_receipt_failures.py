"""Poruchové cesty skrytého formuláře (B05–B06), před opravami v etapě C."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from types import SimpleNamespace
from typing import TYPE_CHECKING, NamedTuple
from unittest.mock import Mock, patch

import pytest

if TYPE_CHECKING:
    import tkinter as tk

    from form2 import ReceiptForm
    from lib.Receipt import Receipt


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

    receipt = synthetic_receipts["regular_stay"]
    number = receipt.receipt_nr.get_value()
    date = receipt.payment_date.get_value()
    window = tk.Toplevel(tk_root)
    window.withdraw()
    try:
        with (
            patch("form2.Config", return_value=receipt_config),
            patch("form2.Receipt", return_value=receipt),
            patch("form2.messagebox", dialogs),
            patch("form2.simpledialog.askstring", return_value=None),
            patch("lib.ReceiptPrinterManager.messagebox", dialogs),
            patch("lib.ReceiptUIRenderer.messagebox", dialogs),
            patch.object(ReceiptForm, "refocus_main_window"),
            patch("form2.ReceiptPdfRenderer.render_pdf") as render_pdf,
            patch("form2.os.startfile"),
            patch("lib.ReceiptPrinterManager.Printer") as printer,
        ):
            form = ReceiptForm(window)
            receipt.receipt_nr.set_value(number)
            receipt.payment_date.set_value(date)
            form.enable_form_fields()
            form.update_form()
            yield SaveFlow(
                form, render_pdf, printer.return_value.print_receipt, dialogs
            )
    finally:
        window.destroy()


def test_uc03_missing_document_stops_save_without_dialog(save_flow: SaveFlow) -> None:
    """Chybějící průkaz vyvolá hlášení bez zápisu, výstupů nebo modálního okna."""
    save_flow.form.document_id_entry.delete(0, "end")
    save_flow.form.print_button_click_handler()

    save_flow.dialogs.showerror.assert_called_once_with(
        "Chyba", "Vyplňte číslo OP nebo pasu"
    )
    assert save_flow.stored_versions() == []
    save_flow.render_pdf.assert_not_called()
    save_flow.print_receipt.assert_not_called()


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc06_sqlite_failure_before_output(
    save_flow: SaveFlow, with_print: bool
) -> None:
    """SQLite odmítne zápis, ale obě tlačítka zatím pokračují na výstupy (C04)."""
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
    assert "B05 SQLite" in save_flow.dialogs.showerror.call_args.args[1]
    save_flow.dialogs.showinfo.assert_not_called()
    save_flow.render_pdf.assert_called_once()
    if with_print:
        save_flow.print_receipt.assert_called_once()
    else:
        save_flow.print_receipt.assert_not_called()
        assert save_flow.form.save_button.instate(["disabled"])


@pytest.mark.parametrize("with_print", [False, True], ids=["save", "save_and_print"])
def test_uc08_pdf_failure_after_save(save_flow: SaveFlow, with_print: bool) -> None:
    """Chyba převodu PDF se propaguje až po uložení, před termotiskem."""
    save_flow.render_pdf.side_effect = RuntimeError("B05 PDF")

    with pytest.raises(RuntimeError, match="B05 PDF"):
        save_flow.save(with_print)

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    save_flow.print_receipt.assert_not_called()


def test_uc07_printer_failure_after_save(save_flow: SaveFlow) -> None:
    """Selhání termotisku je ohlášeno, uložená verze zůstane v databázi."""
    save_flow.print_receipt.side_effect = OSError("B05 termotisk")

    save_flow.form.print_button_click_handler()

    assert save_flow.stored_versions() == [("007", 2_000, 1)]
    save_flow.render_pdf.assert_called_once()
    save_flow.print_receipt.assert_called_once_with(save_flow.form.current_receipt)
    save_flow.dialogs.showerror.assert_called_once()
    assert not save_flow.form.print_button.instate(["disabled"])
