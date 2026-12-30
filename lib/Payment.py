"""Platební model kempu bez závislosti na GUI, úložišti a dopravě zpráv."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import InitVar, dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Literal
from uuid import UUID, uuid4

from .PaymentValidator import validate_payment, whole_czk

if TYPE_CHECKING:
    from .Receipt import Receipt


RULE_VERSION = "A-0"
SERVICE_CODES = frozenset(
    "ch3n ch2n linn eP15 eP6 cP15 cP6 tent cpr cvn eO dog "
    "carPk carCp bikeCp bikePk busPk cprPk trail".split()
)


@dataclass(frozen=True, slots=True)
class ReceiptLink:
    """Vazba konkrétní uložené verze na vyúčtování bez osobních údajů."""

    case_id: UUID
    receipt_version_id: int
    receipt_nr: str

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, UUID):
            raise ValueError("Chybí identifikátor vyúčtování.")
        if type(self.receipt_version_id) is not int or self.receipt_version_id <= 0:
            raise ValueError("Vyúčtování vyžaduje uloženou verzi dokladu.")
        if not isinstance(self.receipt_nr, str) or not self.receipt_nr.strip():
            raise ValueError("Chybí číslo dokladu.")

    @classmethod
    def from_saved(
        cls, receipt: Receipt, *, previous: ReceiptLink | None = None
    ) -> ReceiptLink:
        """Použije trvalé ID vyúčtování uložené s první verzí dokladu."""
        if receipt.version_id is None:
            raise ValueError("Neuložený doklad nelze přiřadit k vyúčtování.")
        number = receipt.receipt_nr.get_value()
        if receipt.case_id is None:
            raise ValueError("Uložený doklad nemá vazbu na vyúčtování.")
        if previous is not None and (
            previous.receipt_nr != number or previous.case_id != receipt.case_id
        ):
            raise ValueError("Předchozí verze patří jinému dokladu.")
        return cls(receipt.case_id, receipt.version_id, number)


def calculate_eet_amount(amount_czk: int, municipal_fee_czk: int) -> int:
    """Odečte jen podíl obce na tomto pohybu, u vratky se záporným znaménkem."""
    whole_czk(amount_czk)
    whole_czk(municipal_fee_czk)
    if not min(0, amount_czk) <= municipal_fee_czk <= max(0, amount_czk):
        raise ValueError("Podíl obce neodpovídá směru nebo výši pohybu.")
    return amount_czk - municipal_fee_czk


def format_eet_amount(amount_czk: int) -> str:
    """Zapíše celé Kč ve formátu celk_trzba bez mezikroku přes float."""
    return f"{whole_czk(amount_czk)}.00"


@dataclass(frozen=True, slots=True, kw_only=True)
class Payment:
    """Jeden skutečný pohyb peněz; neobsahuje hosta ani údaje o odesílání."""

    receipt: ReceiptLink
    kind: Literal["collection", "refund"]
    amount_czk: int
    municipal_fee_czk: int
    method: Literal["cash", "qr"]
    paid_at: datetime
    currency: str = "CZK"
    original_payment_id: UUID | None = None
    payment_id: UUID = field(default_factory=uuid4)
    eet_amount_czk: int = field(init=False)
    rule_version: str = field(default=RULE_VERSION, init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.receipt, ReceiptLink):
            raise ValueError("Platba vyžaduje vazbu na uložený doklad.")
        if not isinstance(self.payment_id, UUID):
            raise ValueError("Chybí identifikátor platby.")

        eet_amount = calculate_eet_amount(self.amount_czk, self.municipal_fee_czk)
        if self.kind == "refund":
            if not isinstance(self.original_payment_id, UUID) or (
                self.original_payment_id == self.payment_id
            ):
                raise ValueError("Vratka musí odkazovat na původní platbu.")
            if self.amount_czk >= 0:
                raise ValueError("Vratka musí mít zápornou částku v celých Kč.")
            amount = -self.amount_czk
        elif self.kind == "collection":
            if self.original_payment_id is not None:
                raise ValueError("Inkaso nemůže být vratkou jiné platby.")
            amount = self.amount_czk
        else:
            raise ValueError("Neznámý typ pohybu.")

        validate_payment(
            amount_czk=amount,
            method=self.method,
            paid_at=self.paid_at,
            currency=self.currency,
        )
        object.__setattr__(self, "eet_amount_czk", eet_amount)


class SettlementReviewRequired(ValueError):
    """Vyúčtování musí prověřit obsluha, nejde o pokyn k vrácení peněz."""


def validate_deposit(
    *,
    total_czk: int,
    municipal_fee_czk: int,
    deposit_invoice_number: str,
    deposit_amount_czk: int,
    deposit_verified: bool,
) -> None:
    """Stejná kontrola před potvrzením na recepci i při zápisu platby."""
    if whole_czk(deposit_amount_czk) < 0:
        raise ValueError("Uhrazená záloha nesmí být záporná.")
    balance = whole_czk(total_czk) - deposit_amount_czk
    if balance < 0:
        raise SettlementReviewRequired(
            f"Záloha převyšuje cenu pobytu o {-balance} Kč. Prověřte vyúčtování."
        )
    if deposit_amount_czk:
        if (
            not isinstance(deposit_invoice_number, str)
            or not deposit_invoice_number.strip()
        ):
            raise ValueError("Chybí číslo uhrazené zálohové faktury.")
        if deposit_verified is not True:
            raise ValueError("Úhradu zálohové faktury ověřte podle výpisu z účtu.")
    if balance < municipal_fee_czk:
        raise SettlementReviewRequired(
            "Doplatek nepokrývá celý poplatek obci. Prověřte vyúčtování."
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Settlement:
    """Ověřený rozpis uloženého dokladu; sám o sobě není platbou."""

    receipt: ReceiptLink
    total_czk: int
    item_totals: InitVar[Mapping[str, int]]
    auxiliary_czk: int
    deposit_invoice_number: str = ""
    deposit_amount_czk: int = 0
    deposit_verified: bool = False
    municipal_fee_czk: int = field(init=False)

    def __post_init__(self, item_totals: Mapping[str, int]) -> None:
        if not isinstance(self.receipt, ReceiptLink):
            raise ValueError("Vyúčtování vyžaduje vazbu na uložený doklad.")
        if "mFee" not in item_totals:
            raise ValueError("Chybí rozpis poplatku pro obec.")
        fee = whole_czk(item_totals["mFee"])
        services = whole_czk(self.auxiliary_czk)
        if services < 0 or fee < 0:
            raise ValueError("Částky na vyúčtování nesmí být záporné.")
        for code, amount in item_totals.items():
            if code == "mFee":
                continue
            if code in ("cP5", "feeFreePersons"):
                if whole_czk(amount) != 0:
                    raise ValueError(f"Bezplatná položka {code} má nenulovou cenu.")
                continue
            if code not in SERVICE_CODES:
                raise ValueError(f"Neznámá položka dokladu: {code}.")
            if whole_czk(amount) < 0:
                raise ValueError(f"Položka {code} má zápornou cenu.")
            services += amount
        if services + fee != whole_czk(self.total_czk):
            raise ValueError("Součet služeb a poplatku neodpovídá ceně dokladu.")
        object.__setattr__(self, "municipal_fee_czk", fee)

        validate_deposit(
            total_czk=self.total_czk,
            municipal_fee_czk=fee,
            deposit_invoice_number=self.deposit_invoice_number,
            deposit_amount_czk=self.deposit_amount_czk,
            deposit_verified=self.deposit_verified,
        )

    @property
    def balance_due_czk(self) -> int:
        """Návrh doplatku, nikoli potvrzení přijetí peněz."""
        return self.total_czk - self.deposit_amount_czk

    @classmethod
    def from_saved(
        cls, receipt: Receipt, link: ReceiptLink, *, deposit_verified: bool = False
    ) -> Settlement:
        """Převezme částky vybrané verze bez přepočtu ceníkem a bez údajů hosta."""
        if (
            receipt.case_id != link.case_id
            or receipt.version_id != link.receipt_version_id
            or receipt.receipt_nr.get_value() != link.receipt_nr
        ):
            raise ValueError("Rozpis nepatří zvolené verzi dokladu.")
        return cls(
            receipt=link,
            total_czk=receipt.get_total_price(),
            item_totals={
                item.template_code: item.total_price.get()
                for item in receipt.all_items()
            },
            auxiliary_czk=receipt.aux_item_amount.get_value(),
            deposit_invoice_number=receipt.deposit_invoice_number.get_value(),
            deposit_amount_czk=receipt.deposit_amount.get_value(),
            deposit_verified=deposit_verified,
        )

    def collect(
        self,
        *,
        amount_czk: int,
        method: Literal["cash", "qr"],
        paid_at: datetime,
        currency: str = "CZK",
    ) -> Payment:
        """Částku a způsob musí výslovně zadat obsluha, nikoli příznak na dokladu."""
        if whole_czk(amount_czk, currency=currency) > self.balance_due_czk:
            raise SettlementReviewRequired(
                f"Inkaso převyšuje doplatek o {amount_czk - self.balance_due_czk} Kč. "
                "Prověřte vyúčtování."
            )
        if not self.balance_due_czk:
            raise ValueError("Doklad je plně uhrazen, nové inkaso nevzniká.")
        if amount_czk != self.balance_due_czk:
            raise ValueError("Přijímaná částka neodpovídá doplatku.")
        return Payment(
            receipt=self.receipt,
            kind="collection",
            amount_czk=amount_czk,
            municipal_fee_czk=self.municipal_fee_czk,
            method=method,
            paid_at=paid_at,
            currency=currency,
        )
