"""Uložení, načtení a historie syntetických dokladů v SQLite (B02, B04)."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock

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
