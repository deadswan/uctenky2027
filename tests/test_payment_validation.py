"""Kontrola vstupů pro nové inkaso bez formuláře, databáze a tiskárny (C02)."""

from datetime import datetime

import pytest

from lib.PaymentValidator import validate_payment


PAID_AT = datetime.fromisoformat("2027-07-12T14:35:10+02:00")


@pytest.mark.parametrize("method", ["cash", "qr"])
def test_payment_needs_no_customer_or_document(method: str) -> None:
    validate_payment(amount_czk=1_652, method=method, paid_at=PAID_AT)


@pytest.mark.parametrize("amount", [0, -200, 1.50, True])
def test_payment_requires_positive_whole_crowns(amount: object) -> None:
    with pytest.raises(ValueError, match="částka"):
        validate_payment(amount_czk=amount, method="cash", paid_at=PAID_AT)


@pytest.mark.parametrize("method", ["", "card"])
def test_payment_requires_explicit_supported_method(method: str) -> None:
    with pytest.raises(ValueError, match="hotovost"):
        validate_payment(amount_czk=100, method=method, paid_at=PAID_AT)


@pytest.mark.parametrize(
    "instant", ["12.07.2027 14:35:10", datetime(2027, 7, 12, 14, 35)]
)
def test_payment_rejects_receipt_text_and_naive_time(instant: object) -> None:
    with pytest.raises(ValueError, match="časové pásmo"):
        validate_payment(amount_czk=100, method="qr", paid_at=instant)
