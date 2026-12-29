"""Regresní testy ceny dokladu a doplatku před zavedením EET (B03)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from lib.Receipt import Receipt


@pytest.mark.parametrize(
    ("scenario", "total", "balance"),
    [
        ("regular_stay", 2_000, 2_000),
        ("grill_rental", 100, 100),
        ("municipal_fee", 2_652, 2_652),
        ("paid_invoice", 2_652, 1_652),
        ("zero_balance", 2_000, 0),
    ],
)
def test_uc05_total_and_balance_due(
    synthetic_receipts: dict[str, Receipt], scenario: str, total: int, balance: int
) -> None:
    """Cena zahrnuje obecní poplatek; uhrazená záloha snižuje jen doplatek."""
    receipt = synthetic_receipts[scenario]
    receipt.calculate_total_price()

    assert receipt.get_total_price() == total
    assert receipt.balance_due.get_value() == balance


def test_uc04_chalets_linen_parking_and_fee(
    synthetic_receipts: dict[str, Receipt],
) -> None:
    """Za tři noci se chatky a parkování násobí nocemi, prádlo jen osobami."""
    receipt = synthetic_receipts["paid_invoice"]
    receipt.challet_3plus_nights.set_count(2)
    receipt.bed_linen.set_count(2)
    receipt.bed_linen.set_day_count(3)
    receipt.parking_car_parking_lot.set_count(1)
    receipt.parking_car_parking_lot.set_day_count(3)

    receipt.calculate_items_price()
    receipt.calculate_total_price()

    assert receipt.challet_3plus_nights.total_price.get() == 5_100
    assert receipt.bed_linen.total_price.get() == 200
    assert receipt.parking_car_parking_lot.total_price.get() == 150
    assert receipt.municipal_fee.total_price.get() == 102
    assert receipt.get_total_price() == 5_552
    assert receipt.balance_due.get_value() == 4_552


def test_uc05_grill_rental_added_once(
    synthetic_receipts: dict[str, Receipt],
) -> None:
    """Zapůjčení grilu se k pobytu přičte jednou a po odebrání v ceně nezůstane."""
    receipt = synthetic_receipts["grill_rental"]
    receipt.camping_person_15plus.set_count(1)
    receipt.camping_person_15plus.set_day_count(5)
    receipt.calculate_items_price()
    receipt.calculate_total_price()

    assert receipt.camping_person_15plus.total_price.get() == 500
    assert receipt.get_total_price() == 600
    assert receipt.balance_due.get_value() == 600

    receipt.aux_item_amount.set_value(0)
    receipt.calculate_total_price()

    assert receipt.get_total_price() == 500
    assert receipt.balance_due.get_value() == 500


def test_uc05_free_items_excluded_from_total(
    synthetic_receipts: dict[str, Receipt],
) -> None:
    """Děti do pěti let a osoby bez poplatku nesmějí ovlivnit cenu ani doplatek."""
    receipt = synthetic_receipts["regular_stay"]
    for item in (receipt.camping_person_5, receipt.fee_free_persons):
        item.set_count(2)
        item.set_day_count(2)
        item.calculate_price()
        assert item.total_price.get() == 0

    # Nulové mezisoučty by neodhalily chybné zahrnutí řádků do součtu.
    receipt.camping_person_5.total_price.set(140)
    receipt.fee_free_persons.total_price.set(34)
    receipt.calculate_total_price()

    assert receipt.get_total_price() == 2_000
    assert receipt.balance_due.get_value() == 2_000


def test_uc05_shortened_prepaid_stay_has_no_negative_balance(
    synthetic_receipts: dict[str, Receipt],
) -> None:
    """Při zkrácení zaplaceného pobytu může cena klesnout pod výši zálohy."""
    receipt = synthetic_receipts["zero_balance"]
    receipt.challet_1_2_nights.set_day_count(1)
    receipt.calculate_items_price()
    receipt.calculate_total_price()

    assert receipt.challet_1_2_nights.total_price.get() == 1_000
    assert receipt.get_total_price() == 1_000
    assert receipt.balance_due.get_value() == 0
