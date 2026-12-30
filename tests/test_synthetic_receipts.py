"""Uložení, historie, výstupy a vazby na platby u syntetických dokladů."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest

if TYPE_CHECKING:
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager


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
    assert receipt_manager.save_receipt(receipt)
    number = receipt.receipt_nr.get_value()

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


def test_d01_guest_edit_keeps_case_and_original_version(
    synthetic_receipts: dict[str, Receipt],
    receipt_manager: ReceiptDataManager,
) -> None:
    from lib.Payment import ReceiptLink, Settlement
    from lib.PaymentOperations import PaymentOperations
    from lib.Receipt import Receipt

    receipt = synthetic_receipts["regular_stay"]
    with pytest.raises(ValueError, match="Neuložený"):
        ReceiptLink.from_saved(receipt)

    assert receipt_manager.save_receipt(receipt)
    original = ReceiptLink.from_saved(receipt)
    payment = Settlement.from_saved(receipt, original).collect(
        amount_czk=2_000,
        method="qr",
        paid_at=datetime.fromisoformat("2027-07-12T14:35:10+02:00"),
    )
    operations = PaymentOperations(iter(["0001"]).__next__)
    operations.record(uuid4(), payment)
    receipt.customer_name.set_value("Opravený host")
    assert receipt_manager.save_receipt(receipt)
    revised = ReceiptLink.from_saved(receipt, previous=original)

    assert revised.case_id == original.case_id
    assert revised.receipt_version_id != original.receipt_version_id
    assert revised.receipt_nr == original.receipt_nr == "007"
    assert operations.payments_for(revised.case_id) == (payment,)
    assert payment.receipt == original
    saved = Receipt()
    assert receipt_manager.load_receipt(
        saved, original.receipt_nr, version_id=original.receipt_version_id
    )
    assert saved.customer_name.get_value() == "Testovací host 007"
    assert receipt_manager.load_receipt(saved, revised.receipt_nr)
    assert saved.customer_name.get_value() == "Opravený host"

    other = synthetic_receipts["grill_rental"]
    assert receipt_manager.save_receipt(other)
    with pytest.raises(ValueError, match="jinému dokladu"):
        ReceiptLink.from_saved(other, previous=original)


def test_e03_case_survives_restart_and_customer_edit(
    receipt_manager: ReceiptDataManager,
    receipt_config: SimpleNamespace,
    synthetic_receipts: dict[str, Receipt],
) -> None:
    from lib.Payment import ReceiptLink
    from lib.Receipt import Receipt
    from lib.ReceiptDataManager import ReceiptDataManager

    receipt = synthetic_receipts["regular_stay"]
    assert receipt_manager.save_receipt(receipt)
    first = ReceiptLink.from_saved(receipt)
    reopened = ReceiptDataManager(receipt_config)
    edited = Receipt()
    assert reopened.load_receipt(edited, first.receipt_nr)
    assert ReceiptLink.from_saved(edited) == first
    edited.customer_name.set_value("Opravený host")
    assert reopened.save_receipt(edited)
    second = ReceiptLink.from_saved(edited)
    assert second.case_id == first.case_id
    assert second.receipt_version_id != first.receipt_version_id
    with closing(sqlite3.connect(reopened.db_path)) as db:
        assert db.execute(
            "SELECT case_id, first_version_id FROM receipt_cases"
        ).fetchall() == [(str(first.case_id), first.receipt_version_id)]
    edited.erase()
    assert edited.case_id is None
    assert reopened.load_receipt(
        edited, first.receipt_nr, version_id=first.receipt_version_id
    )
    assert ReceiptLink.from_saved(edited) == first


def test_d05_classify_saved_lines_without_using_free_text(
    synthetic_receipts: dict[str, Receipt], receipt_manager: ReceiptDataManager
) -> None:
    from lib.Payment import ReceiptLink, Settlement

    receipt = synthetic_receipts["municipal_fee"]
    receipt.aux_item_text.set_value("Obecní poplatek")
    receipt.aux_item_amount.set_value(100)
    receipt.calculate_total_price()
    assert receipt_manager.save_receipt(receipt)
    link = ReceiptLink.from_saved(receipt)
    bill = Settlement.from_saved(receipt, link)
    payment = bill.collect(
        amount_czk=2_752,
        method="qr",
        paid_at=datetime.fromisoformat("2027-07-12T14:35:10+02:00"),
    )
    assert payment.municipal_fee_czk == 102
    assert payment.eet_amount_czk == 2_650

    receipt.customer_name.set_value("Opravený host")
    assert receipt_manager.save_receipt(receipt)
    with pytest.raises(ValueError, match="verzi dokladu"):
        Settlement.from_saved(receipt, link)


def test_d06_p10_only_verified_deposit_reduces_collection(
    synthetic_receipts: dict[str, Receipt], receipt_manager: ReceiptDataManager
) -> None:
    from lib.Payment import ReceiptLink, Settlement

    receipt = synthetic_receipts["paid_invoice"]
    assert receipt_manager.save_receipt(receipt)
    link = ReceiptLink.from_saved(receipt)
    with pytest.raises(ValueError, match="výpisu"):
        Settlement.from_saved(receipt, link)

    bill = Settlement.from_saved(receipt, link, deposit_verified=True)
    assert bill.deposit_invoice_number == "TEST-ZF-010"
    assert bill.balance_due_czk == 1_652
    payment = bill.collect(
        amount_czk=1_652,
        method="cash",
        paid_at=datetime.fromisoformat("2027-07-12T14:35:10+02:00"),
    )
    assert payment.amount_czk == 1_652
    assert payment.municipal_fee_czk == 102
    assert payment.eet_amount_czk == 1_550
    assert receipt.deposit_amount.get_value() == 1_000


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
