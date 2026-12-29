"""Pravidla plateb kempu bez formuláře a bez připojení k FS."""

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

import pytest

from lib.Payment import (
    Payment,
    ReceiptLink,
    Settlement,
    SettlementReviewRequired,
    calculate_eet_amount,
    format_eet_amount,
)


LINK = ReceiptLink(
    case_id=UUID(int=1, version=4), receipt_version_id=7, receipt_nr="007"
)
PAID_AT = datetime.fromisoformat("2027-07-12T14:35:10+02:00")


@pytest.fixture
def collection() -> Payment:
    return Payment(
        receipt=LINK,
        kind="collection",
        amount_czk=3_000,
        municipal_fee_czk=0,
        method="cash",
        paid_at=PAID_AT,
    )


def test_d02_refund_links_to_original_payment_across_receipt_versions(
    collection: Payment,
) -> None:
    revised = replace(LINK, receipt_version_id=8)
    refund = Payment(
        receipt=revised,
        kind="refund",
        amount_czk=-200,
        municipal_fee_czk=0,
        method=collection.method,
        paid_at=PAID_AT + timedelta(days=1),
        original_payment_id=collection.payment_id,
    )
    assert refund.receipt.case_id == collection.receipt.case_id
    assert refund.receipt.receipt_version_id != collection.receipt.receipt_version_id
    assert refund.payment_id != refund.original_payment_id == collection.payment_id


def test_d02_invalid_refund_cannot_be_mistaken_for_collection(
    collection: Payment,
) -> None:
    with pytest.raises(ValueError, match="původní platbu"):
        replace(collection, kind="refund", amount_czk=-200)
    with pytest.raises(ValueError, match="původní platbu"):
        replace(
            collection,
            kind="refund",
            amount_czk=-200,
            original_payment_id=collection.payment_id,
        )
    with pytest.raises(ValueError, match="zápornou"):
        replace(collection, kind="refund", original_payment_id=UUID(int=2, version=4))
    with pytest.raises(ValueError, match="časové pásmo"):
        replace(collection, paid_at=PAID_AT.replace(tzinfo=None))


@pytest.mark.parametrize(
    ("amount", "fee", "expected"),
    [
        (1_250, 50, 1_200),
        (2_652, 102, 2_550),
        (1_652, 102, 1_550),
        (-584, -34, -550),
        (-200, 0, -200),
        (102, 102, 0),
    ],
    ids=["P09", "K09a", "P10", "K09c", "P06", "fee_only"],
)
def test_d03_eet_share_of_actual_movement(amount: int, fee: int, expected: int) -> None:
    payment = Payment(
        receipt=LINK,
        kind="refund" if amount < 0 else "collection",
        amount_czk=amount,
        municipal_fee_czk=fee,
        method="cash",
        paid_at=PAID_AT,
        original_payment_id=UUID(int=2, version=4) if amount < 0 else None,
    )
    assert payment.eet_amount_czk == expected


@pytest.mark.parametrize(
    ("amount", "fee"), [(100, -17), (-100, 17), (100, 101), (-100, -101)]
)
def test_d03_rejects_inconsistent_fee(amount: int, fee: int) -> None:
    with pytest.raises(ValueError, match="Podíl obce"):
        calculate_eet_amount(amount, fee)


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(1_550, "1550.00"), (-550, "-550.00"), (2**53 + 1, "9007199254740993.00")],
)
def test_d04_exact_eet_amount(amount: int, expected: str) -> None:
    assert format_eet_amount(amount) == expected


def test_d04_no_conversion_or_rounding(collection: Payment) -> None:
    with pytest.raises(ValueError, match="CZK"):
        replace(collection, currency="EUR")
    with pytest.raises(ValueError, match="celých Kč"):
        replace(collection, municipal_fee_czk=0.5)
    with pytest.raises(ValueError, match="celých Kč"):
        replace(collection, amount_czk=True)


@pytest.mark.parametrize("method", ["cash", "qr"])
@pytest.mark.parametrize("services", [0, 500], ids=["P14", "K23"])
def test_d05_grill_is_included_once(
    method: Literal["cash", "qr"], services: int
) -> None:
    total = services + 100
    bill = Settlement(
        receipt=LINK,
        total_czk=total,
        item_totals={"cP15": services, "mFee": 0},
        auxiliary_czk=100,
    )
    payment = bill.collect(amount_czk=total, method=method, paid_at=PAID_AT)
    assert payment.eet_amount_czk == total
    assert payment.rule_version == "A-0"


@pytest.mark.parametrize(
    ("items", "error"),
    [
        ({"ch3n": 2_550}, "Chybí rozpis"),
        ({"other": 2_550, "mFee": 102}, "Neznámá položka"),
        ({"ch3n": 2_550, "mFee": 52}, "Součet"),
        ({"ch3n": 2_550, "mFee": 102, "cP5": 100}, "Bezplatná"),
    ],
)
def test_d05_unclear_breakdown_needs_review(items: dict[str, int], error: str) -> None:
    with pytest.raises(ValueError, match=error):
        Settlement(receipt=LINK, total_czk=2_652, item_totals=items, auxiliary_czk=0)


def test_d05_unknown_method_is_not_cash(collection: Payment) -> None:
    with pytest.raises(ValueError, match="hotovost"):
        replace(collection, method="unknown")


def test_d06_invoice_number_does_not_reduce_balance() -> None:
    bill = Settlement(
        receipt=LINK,
        total_czk=2_652,
        item_totals={"ch3n": 2_550, "mFee": 102},
        auxiliary_czk=0,
        deposit_invoice_number="TEST-01",
    )
    assert bill.balance_due_czk == 2_652
    with pytest.raises(ValueError, match="doplatku"):
        bill.collect(amount_czk=1_652, method="cash", paid_at=PAID_AT)
    with pytest.raises(ValueError, match="CZK"):
        bill.collect(amount_czk=2_652, method="cash", paid_at=PAID_AT, currency="EUR")


def test_d06_fully_paid_receipt_creates_no_collection() -> None:
    bill = Settlement(
        receipt=LINK,
        total_czk=2_000,
        item_totals={"ch2n": 2_000, "mFee": 0},
        auxiliary_czk=0,
        deposit_invoice_number="TEST-02",
        deposit_amount_czk=2_000,
        deposit_verified=True,
    )
    assert bill.balance_due_czk == 0
    with pytest.raises(ValueError, match="plně uhrazen"):
        bill.collect(amount_czk=0, method="cash", paid_at=PAID_AT)


@pytest.mark.parametrize(
    ("deposit", "fee", "reason"),
    [(300, 0, "50 Kč"), (240, 17, "poplatek obci")],
)
def test_d07_deposit_outside_settlement_needs_review(
    deposit: int, fee: int, reason: str
) -> None:
    with pytest.raises(SettlementReviewRequired, match=reason):
        Settlement(
            receipt=LINK,
            total_czk=250,
            item_totals={"mFee": fee},
            auxiliary_czk=250 - fee,
            deposit_invoice_number="TEST-03",
            deposit_amount_czk=deposit,
            deposit_verified=True,
        )


def test_d07_excess_cash_does_not_create_a_refund() -> None:
    bill = Settlement(
        receipt=LINK,
        total_czk=2_652,
        item_totals={"ch3n": 2_550, "mFee": 102},
        auxiliary_czk=0,
        deposit_invoice_number="TEST-04",
        deposit_amount_czk=1_000,
        deposit_verified=True,
    )
    with pytest.raises(SettlementReviewRequired, match="50 Kč"):
        bill.collect(amount_czk=1_702, method="cash", paid_at=PAID_AT)
    assert bill.balance_due_czk == 1_652
