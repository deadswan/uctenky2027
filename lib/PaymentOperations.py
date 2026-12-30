"""Pravidla potvrzovacích úkonů v paměti; trvalé zápisy patří do etapy E."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from .Payment import Payment, ReceiptLink, calculate_eet_amount
from .PaymentValidator import validate_timestamp, whole_czk


class OperationConflict(ValueError):
    """Klíč již označuje jiný úkon."""


@dataclass(frozen=True, slots=True)
class RefundBalance:
    """Dosud nevrácené části jednoho inkasa, obě jako kladné částky."""

    original: Payment
    services_czk: int
    fee_czk: int

    @property
    def total_czk(self) -> int:
        return self.services_czk + self.fee_czk

    @classmethod
    def remaining(
        cls, original: Payment, movements: Iterable[Payment]
    ) -> "RefundBalance":
        if original.kind != "collection":
            raise ValueError("Vratka musí odkazovat na inkaso.")
        services = original.eet_amount_czk
        fee = original.municipal_fee_czk
        for movement in movements:
            if movement.original_payment_id == original.payment_id:
                services += movement.eet_amount_czk
                fee += movement.municipal_fee_czk
        return cls(original, services, fee)

    def validate(self, amount: int, fee: int) -> None:
        services = calculate_eet_amount(amount, fee)
        if amount <= 0:
            raise ValueError("Zadejte kladnou částku vratky v celých Kč.")
        if services > self.services_czk or fee > self.fee_czk:
            raise ValueError("Vratka překračuje zbývající částku služeb nebo poplatku.")


def validate_refund_document(
    movements: tuple[Payment, ...],
    amount: int,
    fee: int,
    balance_due: int,
    document_fee: int,
) -> None:
    """Opravný doklad musí odpovídat všem pohybům po navržené vratce."""
    expected = sum(p.amount_czk for p in movements) - amount
    expected_fee = sum(p.municipal_fee_czk for p in movements) - fee
    if (balance_due, document_fee) != (expected, expected_fee):
        raise ValueError(
            "Nejdříve přes „Upravit doklad“ změňte položky bez uložení. "
            f"Po vratce má být doplatek na dokladu {expected} Kč, "
            f"z toho pro obec {expected_fee} Kč."
        )


@dataclass(frozen=True, slots=True)
class FiscalSale:
    """Neměnná tržba. Vazby na platbu a původní číslo jsou pouze místní."""

    porad_cis: str
    payment_id: UUID
    amount_czk: int
    dat_trzby: datetime
    original_number: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.porad_cis, str) or not self.porad_cis.strip():
            raise ValueError("Tržba vyžaduje vlastní pořadové číslo.")
        if not whole_czk(self.amount_czk):
            raise ValueError("Nulová částka není tržba.")
        validate_timestamp(self.dat_trzby)


@dataclass(frozen=True, slots=True)
class RecordedPayment:
    operation_key: UUID
    payment: Payment
    sale: FiscalSale | None


@dataclass(frozen=True, slots=True)
class FiscalCorrection:
    """Jedna oprava, dvě tržby a žádný nový pohyb peněz."""

    operation_key: UUID
    reversal: FiscalSale
    replacement: FiscalSale
    receipt: ReceiptLink


@dataclass(frozen=True, slots=True)
class SubmissionAttempt:
    sale: FiscalSale
    uuid_zpravy: UUID
    dat_odesl: datetime
    prvni_zaslani: bool


def _payment_content(payment: Payment) -> tuple[object, ...]:
    """ID nově navrženého pohybu není vstupem obsluhy. Čas porovnáme i s pásmem."""
    return (
        payment.receipt,
        payment.kind,
        payment.amount_czk,
        payment.municipal_fee_czk,
        payment.currency,
        payment.method,
        payment.paid_at.isoformat(),
        payment.original_payment_id,
        payment.rule_version,
    )


class PaymentOperations:
    """Jeden klíč vzniká před potvrzením a zůstává stejný při opakovaném kliknutí."""

    def __init__(self, next_number: Callable[[], str]) -> None:
        self._next_number = next_number
        self._operations: dict[UUID, RecordedPayment | FiscalCorrection] = {}
        self._payments: dict[UUID, Payment] = {}
        self._sales: dict[str, FiscalSale] = {}
        self._attempts: dict[UUID, SubmissionAttempt] = {}

    def _previous(
        self, operation_key: UUID
    ) -> RecordedPayment | FiscalCorrection | None:
        if not isinstance(operation_key, UUID):
            raise ValueError("Chybí klíč úkonu.")
        return self._operations.get(operation_key)

    def _check_refund(self, refund: Payment) -> None:
        if refund.original_payment_id is None:
            raise ValueError("Chybí vazba na původní inkaso.")
        original = self._payments.get(refund.original_payment_id)
        if original is None or original.kind != "collection":
            raise ValueError("Původní inkaso nebylo nalezeno.")
        if refund.receipt.case_id != original.receipt.case_id:
            raise ValueError("Vratka patří jinému vyúčtování.")
        if refund.method != original.method:
            raise ValueError("Vratku je nutné provést původním způsobem úhrady.")

        remaining = RefundBalance.remaining(original, self._payments.values())
        remaining.validate(-refund.amount_czk, -refund.municipal_fee_czk)

    def record(
        self,
        operation_key: UUID,
        payment: Payment,
        *,
        existing_sale: FiscalSale | None = None,
    ) -> RecordedPayment:
        """Potvrdí pohyb. Pro P07 lze předat již evidovaný originál, nikoli odhad."""
        previous = self._previous(operation_key)
        if previous is not None:
            if (
                not isinstance(previous, RecordedPayment)
                or _payment_content(previous.payment) != _payment_content(payment)
                or (existing_sale is not None and existing_sale != previous.sale)
            ):
                raise OperationConflict("Stejný klíč úkonu má jiný obsah.")
            return previous
        if payment.payment_id in self._payments:
            raise OperationConflict("Platba je již přiřazena jinému úkonu.")

        if payment.kind == "refund":
            self._check_refund(payment)

        sale = existing_sale
        if sale is not None:
            if (
                payment.kind != "collection"
                or sale.payment_id != payment.payment_id
                or sale.dat_trzby.isoformat() != payment.paid_at.isoformat()
                or sale.original_number is not None
                or sale.amount_czk <= 0
            ):
                raise ValueError("Evidovaná tržba neodpovídá původnímu inkasu.")
        elif payment.eet_amount_czk:
            sale = FiscalSale(
                self._next_number(),
                payment.payment_id,
                payment.eet_amount_czk,
                payment.paid_at,
            )
        if sale is not None:
            if sale.porad_cis in self._sales:
                raise OperationConflict("Pořadové číslo tržby je již použité.")
            self._sales[sale.porad_cis] = sale

        result = RecordedPayment(operation_key, payment, sale)
        self._payments[payment.payment_id] = payment
        self._operations[operation_key] = result
        return result

    def correct(
        self, operation_key: UUID, original_number: str, *, corrected_at: datetime
    ) -> FiscalCorrection:
        """Obrátí chybně vykázanou částku a nahradí ji skutečným podílem kempu."""
        validate_timestamp(corrected_at)
        previous = self._previous(operation_key)
        if previous is not None:
            if (
                not isinstance(previous, FiscalCorrection)
                or previous.reversal.original_number != original_number
                or previous.reversal.dat_trzby.isoformat() != corrected_at.isoformat()
            ):
                raise OperationConflict("Stejný klíč úkonu má jiný obsah.")
            return previous

        original = self._sales.get(original_number)
        if original is None or original.original_number is not None:
            raise ValueError("Chybí původní tržba k opravě.")
        payment = self._payments[original.payment_id]
        if (
            payment.kind != "collection"
            or payment.eet_amount_czk == original.amount_czk
        ):
            raise ValueError("Nejde o chybně evidovanou částku inkasa.")
        if any(s.original_number == original_number for s in self._sales.values()):
            raise OperationConflict("Tržba již byla opravena.")

        reversal = FiscalSale(
            self._next_number(),
            payment.payment_id,
            -original.amount_czk,
            corrected_at,
            original_number,
        )
        replacement = FiscalSale(
            self._next_number(),
            payment.payment_id,
            payment.eet_amount_czk,
            corrected_at,
            original_number,
        )
        pair = {reversal.porad_cis: reversal, replacement.porad_cis: replacement}
        if len(pair) != 2 or self._sales.keys() & pair.keys():
            raise OperationConflict("Oprava vyžaduje dvě nová různá čísla tržeb.")
        result = FiscalCorrection(operation_key, reversal, replacement, payment.receipt)
        self._sales.update(pair)
        self._operations[operation_key] = result
        return result

    def attempt(
        self, porad_cis: str, *, uuid_zpravy: UUID, dat_odesl: datetime
    ) -> SubmissionAttempt:
        """Připraví místní záznam pokusu nad stejnými daty, nic neodesílá."""
        if not isinstance(uuid_zpravy, UUID) or uuid_zpravy in self._attempts:
            raise OperationConflict("Každý pokus vyžaduje nové UUID zprávy.")
        validate_timestamp(dat_odesl)
        sale = self._sales.get(porad_cis)
        if sale is None:
            raise ValueError("Tržba pro odeslání nebyla nalezena.")
        first = not any(a.sale.porad_cis == porad_cis for a in self._attempts.values())
        attempt = SubmissionAttempt(sale, uuid_zpravy, dat_odesl, first)
        self._attempts[uuid_zpravy] = attempt
        return attempt

    def payments_for(self, case_id: UUID) -> tuple[Payment, ...]:
        """Vyhledá pohyby za celé vyúčtování, nejen za poslední verzi dokladu."""
        return tuple(
            payment
            for payment in self._payments.values()
            if payment.receipt.case_id == case_id
        )
