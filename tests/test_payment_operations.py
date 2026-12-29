"""Opakování pokynu obsluhy a odlišení skutečných pohybů."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest

from lib.Payment import Payment, ReceiptLink
from lib.PaymentOperations import FiscalSale, OperationConflict, PaymentOperations
from tests.eet_fakes import ManualClock, ScriptedTransport, uuid_sequence


@pytest.fixture
def cash() -> Payment:
    return Payment(
        receipt=ReceiptLink(UUID(int=1, version=4), 7, "007"),
        kind="collection",
        amount_czk=500,
        municipal_fee_czk=0,
        method="cash",
        paid_at=datetime.fromisoformat("2027-07-12T14:35:10+02:00"),
    )


def test_d08_double_click_and_another_guest_paying_same_amount(cash: Payment) -> None:
    operations = PaymentOperations(iter(["001", "002"]).__next__)
    key = uuid4()
    first = operations.record(key, cash)
    repeated = operations.record(key, replace(cash, payment_id=uuid4()))
    assert repeated is first
    revised = replace(cash.receipt, receipt_version_id=8)
    assert operations.payments_for(revised.case_id) == (cash,)

    other = replace(cash, receipt=ReceiptLink(uuid4(), 9, "009"), payment_id=uuid4())
    second = operations.record(uuid4(), other)
    assert second.payment.payment_id != first.payment.payment_id
    assert first.sale is not None and first.sale.porad_cis == "001"
    assert second.sale is not None and second.sale.porad_cis == "002"
    assert operations.payments_for(other.receipt.case_id) == (other,)


def test_d08_changed_command_conflicts_without_overwriting_original(
    cash: Payment,
) -> None:
    operations = PaymentOperations(iter(["001"]).__next__)
    key = uuid4()
    original = operations.record(key, cash)
    for changed in (
        replace(cash, amount_czk=501),
        replace(cash, municipal_fee_czk=17),
        replace(cash, method="qr"),
        replace(cash, receipt=replace(cash.receipt, receipt_version_id=9)),
        replace(cash, paid_at=cash.paid_at + timedelta(seconds=1)),
    ):
        with pytest.raises(OperationConflict):
            operations.record(key, changed)
    with pytest.raises(OperationConflict):
        operations.record(uuid4(), cash)
    assert operations.record(key, cash) is original
    assert operations.payments_for(cash.receipt.case_id) == (cash,)


@pytest.mark.parametrize(
    ("amount", "fee", "returned", "fee_returned", "expected"),
    [
        (3_000, 0, -200, 0, -200),
        (2_652, 102, -584, -34, -550),
        (1_034, 34, -1_034, -34, -1_000),
    ],
    ids=["P06", "K09c", "K25"],
)
def test_d09_refund_is_a_real_outflow(
    cash: Payment,
    amount: int,
    fee: int,
    returned: int,
    fee_returned: int,
    expected: int,
) -> None:
    operations = PaymentOperations(iter(["001", "002"]).__next__)
    original = replace(cash, amount_czk=amount, municipal_fee_czk=fee)
    first = operations.record(uuid4(), original)
    refund = Payment(
        receipt=replace(cash.receipt, receipt_version_id=8),
        kind="refund",
        amount_czk=returned,
        municipal_fee_czk=fee_returned,
        method=cash.method,
        paid_at=cash.paid_at + timedelta(days=1),
        original_payment_id=original.payment_id,
    )
    key = uuid4()
    second = operations.record(key, refund)
    assert operations.record(key, refund) is second
    assert first.sale is not None and second.sale is not None
    assert first.sale.porad_cis != second.sale.porad_cis
    assert second.sale.amount_czk == expected
    assert second.sale.dat_trzby == refund.paid_at
    assert operations.payments_for(cash.receipt.case_id) == (original, refund)


def test_d09_refunds_cannot_exceed_either_remaining_share(cash: Payment) -> None:
    operations = PaymentOperations(iter(["001", "002", "003"]).__next__)
    original = replace(cash, municipal_fee_czk=50)
    operations.record(uuid4(), original)
    refund = Payment(
        receipt=cash.receipt,
        kind="refund",
        amount_czk=-200,
        municipal_fee_czk=-30,
        method="cash",
        paid_at=cash.paid_at + timedelta(hours=1),
        original_payment_id=original.payment_id,
    )
    operations.record(uuid4(), refund)
    for invalid in (
        replace(refund, payment_id=uuid4(), amount_czk=-21, municipal_fee_czk=-21),
        replace(refund, payment_id=uuid4(), amount_czk=-281, municipal_fee_czk=0),
        replace(refund, payment_id=uuid4(), method="qr"),
        replace(refund, payment_id=uuid4(), original_payment_id=uuid4()),
        replace(
            refund, payment_id=uuid4(), receipt=replace(cash.receipt, case_id=uuid4())
        ),
    ):
        with pytest.raises(ValueError):
            operations.record(uuid4(), invalid)
    rest = replace(refund, payment_id=uuid4(), amount_czk=-300, municipal_fee_czk=-20)
    result = operations.record(uuid4(), rest)
    assert result.sale is not None and result.sale.amount_czk == -280


def test_d09_fee_only_is_not_a_zero_fiscal_sale(cash: Payment) -> None:
    operations = PaymentOperations(iter([]).__next__)
    result = operations.record(uuid4(), replace(cash, municipal_fee_czk=500))
    assert result.sale is None
    assert operations.payments_for(cash.receipt.case_id) == (result.payment,)


def test_d09_p07_corrects_reporting_without_another_payment(cash: Payment) -> None:
    operations = PaymentOperations(iter(["002", "003"]).__next__)
    actual = replace(cash, amount_czk=2_800)
    reported = FiscalSale("001", actual.payment_id, 3_000, actual.paid_at)
    operations.record(uuid4(), actual, existing_sale=reported)
    key = uuid4()
    when = actual.paid_at + timedelta(minutes=10)
    correction = operations.correct(key, "001", corrected_at=when)

    assert operations.correct(key, "001", corrected_at=when) is correction
    sales = (reported, correction.reversal, correction.replacement)
    assert [s.porad_cis for s in sales] == ["001", "002", "003"]
    assert [s.amount_czk for s in sales] == [3_000, -3_000, 2_800]
    assert all(s.original_number == "001" for s in sales[1:])
    assert all(s.payment_id == actual.payment_id for s in sales)
    assert operations.payments_for(actual.receipt.case_id) == (actual,)
    with pytest.raises(OperationConflict):
        operations.correct(uuid4(), "001", corrected_at=when)
    with pytest.raises(OperationConflict):
        operations.record(key, actual)


def test_d09_original_must_belong_to_the_actual_payment(cash: Payment) -> None:
    operations = PaymentOperations(iter(["001"]).__next__)
    key = uuid4()
    for sale in (
        FiscalSale("007", uuid4(), 600, cash.paid_at),
        FiscalSale("007", cash.payment_id, 600, cash.paid_at + timedelta(days=1)),
    ):
        with pytest.raises(ValueError, match="původnímu inkasu"):
            operations.record(key, cash, existing_sale=sale)
    assert operations.payments_for(cash.receipt.case_id) == ()
    operations.record(key, cash)
    with pytest.raises(ValueError, match="chybně evidovanou"):
        operations.correct(uuid4(), "001", corrected_at=cash.paid_at)


def test_d09_conflicting_numbers_leave_no_half_correction(cash: Payment) -> None:
    operations = PaymentOperations(iter(["002", "002", "003", "004"]).__next__)
    reported = FiscalSale("001", cash.payment_id, 600, cash.paid_at)
    operations.record(uuid4(), cash, existing_sale=reported)
    key = uuid4()
    with pytest.raises(OperationConflict):
        operations.correct(key, "001", corrected_at=cash.paid_at)
    with pytest.raises(ValueError, match="nebyla nalezena"):
        operations.attempt("002", uuid_zpravy=uuid4(), dat_odesl=cash.paid_at)
    result = operations.correct(key, "001", corrected_at=cash.paid_at)
    assert result.reversal.porad_cis == "003"
    assert result.replacement.porad_cis == "004"


def test_d09_retry_after_lost_reply_preserves_fiscal_data(cash: Payment) -> None:
    clock = ManualClock(cash.paid_at)
    ids = uuid_sequence(UUID(int=11, version=4), UUID(int=12, version=4))
    transport = ScriptedTransport(TimeoutError("Ztracena odpověď"), b"test-reply")
    operations = PaymentOperations(iter(["001"]).__next__)
    result = operations.record(uuid4(), cash)
    first = operations.attempt("001", uuid_zpravy=ids(), dat_odesl=clock.now())
    with pytest.raises(TimeoutError):
        transport.send(first.uuid_zpravy.bytes)
    clock.advance(timedelta(minutes=5))
    retry = operations.attempt("001", uuid_zpravy=ids(), dat_odesl=clock.now())
    assert transport.send(retry.uuid_zpravy.bytes) == b"test-reply"

    assert first.sale is retry.sale is result.sale
    assert retry.sale.dat_trzby == cash.paid_at
    assert retry.sale.porad_cis == "001"
    assert first.prvni_zaslani and not retry.prvni_zaslani
    assert first.uuid_zpravy != retry.uuid_zpravy
    assert retry.dat_odesl > first.dat_odesl
    assert operations.payments_for(cash.receipt.case_id) == (cash,)
    with pytest.raises(OperationConflict):
        operations.attempt("001", uuid_zpravy=first.uuid_zpravy, dat_odesl=clock.now())
