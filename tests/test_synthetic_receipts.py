"""Uložení, historie a výstupy syntetických dokladů v SQLite (B02, B04, C08)."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

import pytest

if TYPE_CHECKING:
    import tkinter as tk

    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager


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


@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        (
            "regular_stay",
            {"receiptNr": "007", "documentId": "0012", "receiptTtlP": 2_000},
        ),
        ("grill_rental", {"auxItemText": "Zapůjčení grilu", "auxItemAmount": 100}),
        ("municipal_fee", {"mFee_ttlP": 102, "receiptTtlP": 2_652}),
        (
            "paid_invoice",
            {
                "depositInvoiceNumber": "TEST-ZF-010",
                "depositAmount": 1_000,
                "balanceDue": 1_652,
            },
        ),
        (
            "zero_balance",
            {"receiptTtlP": 2_000, "depositAmount": 2_000, "balanceDue": 0},
        ),
    ],
)
def test_uc02_synthetic_receipt_round_trip(
    scenario: str,
    expected: dict[str, str | int],
    synthetic_receipts: dict[str, Receipt],
    receipt_manager: ReceiptDataManager,
) -> None:
    """Načtený doklad musí zachovat údaje scénáře včetně úvodních nul."""
    from lib.Receipt import Receipt

    original = synthetic_receipts[scenario]
    loaded = Receipt()

    assert receipt_manager.save_receipt(original)
    assert receipt_manager.load_receipt(loaded, original.receipt_nr.get_value())

    data = loaded.get_data_dict()
    assert {key: data[key] for key in expected} == expected


def test_uc06_second_save_preserves_original_amounts(
    synthetic_receipts: dict[str, Receipt],
    receipt_manager: ReceiptDataManager,
) -> None:
    """Po přidání grilu zůstane původní vyúčtování v historii, ne v živých datech."""
    from lib.Receipt import Receipt

    receipt = synthetic_receipts["paid_invoice"]
    number = receipt.receipt_nr.get_value()
    assert receipt_manager.save_receipt(receipt)

    receipt.aux_item_text.set_value("Zapůjčení grilu")
    receipt.aux_item_amount.set_value(100)
    receipt.calculate_total_price()
    assert receipt_manager.save_receipt(receipt)

    with closing(sqlite3.connect(receipt_manager.db_path)) as connection:
        versions = connection.execute(
            """
            SELECT current_flag, receipt_ttlp, deposit_amount, balance_due, aux_item_amount
            FROM receipts WHERE receipt_nr = ? ORDER BY id
            """,
            (number,),
        ).fetchall()

    assert versions == [
        (0, 2_652, 1_000, 1_652, 0),
        (1, 2_752, 1_000, 1_752, 100),
    ]
    loaded = Receipt()
    assert receipt_manager.load_receipt(loaded, number)
    assert loaded.get_data_dict() == receipt.get_data_dict()


def test_uc09_ods_exports_only_current_qr_values(
    receipt_manager: ReceiptDataManager,
    synthetic_receipts: dict[str, Receipt],
    tmp_path: Path,
) -> None:
    from odf import office, table, teletype, text
    from odf.opendocument import OpenDocumentSpreadsheet, load

    template = OpenDocumentSpreadsheet()
    sheet = table.Table(name="Test")
    template.getElementsByType(office.Spreadsheet)[0].addElement(sheet)
    header = table.TableRow()
    for name in ("receipt_Nr", "document_Id", "receipt_TtlP", "account_transfer_flag"):
        cell = table.TableCell()
        cell.addElement(text.P(text=name))
        header.addElement(cell)
    sheet.addElement(header)
    for _ in range(3):
        sheet.addElement(table.TableRow())
    folder = tmp_path / "template"
    folder.mkdir()
    template.save(str(folder / "uctenkyTemplate.ods"))

    receipt = synthetic_receipts["regular_stay"]
    assert receipt_manager.save_receipt(receipt)
    receipt.account_transfer_flag.set_value(0)
    assert receipt_manager.save_receipt(receipt)
    receipt.account_transfer_flag.set_value(1)
    grill = synthetic_receipts["grill_rental"]
    grill.account_transfer_flag.set_value(1)
    assert receipt_manager.save_receipt(grill)

    assert receipt_manager.create_export()
    export = load(str(tmp_path / "export" / "uctenky.ods"))
    rows = export.getElementsByType(table.TableRow)[4:]
    assert [
        [teletype.extractText(cell) for cell in row.getElementsByType(table.TableCell)]
        for row in rows
    ] == [["007", "0012", "2000", "ne"], ["008", "TEST-008", "100", "ano"]]


def test_uc10_monthly_archive_preserves_stored_rows(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
    dialogs: Mock,
    tmp_path: Path,
) -> None:
    """Archiv zahrne aktuální verzi 007, zachová historickou cenu a nic nezapíše."""
    from pypdf import PdfReader

    from archiver import ArchiverForm

    receipt = synthetic_receipts["regular_stay"]
    receipt.account_transfer_flag.set_value(0)
    assert receipt_manager.save_receipt(receipt)
    receipt.account_transfer_flag.set_value(1)
    receipt.challet_1_2_nights.price = 700
    receipt.calculate_items_price()
    receipt.calculate_total_price()
    assert receipt_manager.save_receipt(receipt)

    target = tmp_path / "archive.pdf"
    with (
        closing(sqlite3.connect(receipt_manager.db_path)) as connection,
        patch("archiver.Config", return_value=receipt_config),
        patch("archiver.messagebox", dialogs),
        patch.object(ArchiverForm, "create_form"),
        patch("fpdf.fpdf.FPDF_CACHE_MODE", 1),
    ):
        before = connection.execute("SELECT * FROM receipts ORDER BY id").fetchall()
        archive = ArchiverForm(Mock())
        receipts, missing = archive._load_receipts_for_range(7, 8)
        assert missing == [8]
        assert [item.version_id for item in receipts] == [receipt.version_id]
        assert archive.create_pdf(str(target), archive._render_archive_texts(receipts))
        assert (
            connection.execute("SELECT * FROM receipts ORDER BY id").fetchall()
            == before
        )

    content = " ".join(PdfReader(target).pages[0].extract_text().split())
    assert "007" in content and "700,-" in content and "1400,-" in content
    assert "QR platba: ano" in content and "hotovost" not in content.lower()
