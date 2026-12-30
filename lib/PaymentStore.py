"""Trvalé zápisy platebního modelu uvnitř jedné volající transakce SQLite."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from .FiscalStore import RegisterIdentity, enqueue, outbox_for_operation, outbox_item
from .Payment import Payment, ReceiptLink, Settlement
from .PaymentOperations import (
    FiscalCorrection,
    FiscalSale,
    OperationConflict,
    PaymentOperations,
    RecordedPayment,
    validate_refund_document,
)
from .PaymentValidator import validate_timestamp
from .SeasonDatabase import RECEIPT_COLUMNS, next_number, transaction


def request_hash(*values: object) -> str:
    """Otisk vstupů pokynu, nikoli nově přidělených identifikátorů."""
    content = json.dumps(values, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def previous_operation(
    db: sqlite3.Connection, operation_key: UUID, fingerprint: str
) -> sqlite3.Row | None:
    if not isinstance(operation_key, UUID):
        raise ValueError("Chybí klíč úkonu.")
    row = db.execute(
        "SELECT * FROM payment_operations WHERE operation_key = ?",
        (str(operation_key),),
    ).fetchone()
    if row is not None and row["request_hash"] != fingerprint:
        raise OperationConflict("Stejný klíč úkonu má jiný obsah.")
    return row


def _payment(row: sqlite3.Row) -> Payment:
    movement = Payment(
        receipt=ReceiptLink(
            UUID(row["case_id"]), row["receipt_version_id"], row["receipt_nr"]
        ),
        kind=row["kind"],
        payment_id=UUID(row["payment_id"]),
        original_payment_id=(
            UUID(row["original_payment_id"]) if row["original_payment_id"] else None
        ),
        amount_czk=row["amount_czk"],
        municipal_fee_czk=row["municipal_fee_czk"],
        method=row["method"],
        paid_at=datetime.fromisoformat(row["paid_at"]),
        currency=row["currency"],
    )
    if (
        movement.eet_amount_czk != row["eet_amount_czk"]
        or movement.rule_version != row["rule_version"]
    ):
        raise ValueError("Uložená částka EET nebo verze pravidla neodpovídá pohybu.")
    return movement


def payments_for(db: sqlite3.Connection, case_id: UUID) -> tuple[Payment, ...]:
    """Pohyby za všechny verze vyúčtování, včetně vratek."""
    rows = db.execute(
        "SELECT * FROM payments WHERE case_id = ? ORDER BY rowid", (str(case_id),)
    )
    return tuple(_payment(row) for row in rows)


def payment_for_operation(db: sqlite3.Connection, operation_key: UUID) -> Payment:
    row = db.execute(
        "SELECT * FROM payments WHERE operation_key = ?", (str(operation_key),)
    ).fetchone()
    if row is None:
        raise ValueError("K úkonu nebyla nalezena platba.")
    return _payment(row)


def insert_operation(
    db: sqlite3.Connection,
    operation_key: UUID,
    kind: str,
    version_id: int,
    fingerprint: str,
    base_version_id: int | None = None,
) -> None:
    if not db.in_transaction:
        raise RuntimeError("Úkon vyžaduje zápisovou transakci.")
    db.execute(
        """INSERT INTO payment_operations(
               operation_key, kind, receipt_version_id, request_hash, base_version_id
           ) VALUES (?, ?, ?, ?, ?)""",
        (str(operation_key), kind, version_id, fingerprint, base_version_id),
    )


def insert_payment(
    db: sqlite3.Connection,
    operation_key: UUID,
    payment: Payment,
    fingerprint: str,
    *,
    base_version_id: int | None = None,
) -> None:
    """Uloží úkon a pohyb. Vazby a oba nevrácené podíly hlídá také databáze."""
    link = payment.receipt
    insert_operation(
        db,
        operation_key,
        payment.kind,
        link.receipt_version_id,
        fingerprint,
        base_version_id,
    )
    db.execute(
        """INSERT INTO payments(
            payment_id, operation_key, case_id, receipt_nr, receipt_version_id,
            kind, original_payment_id, method, paid_at, rule_version, currency,
            amount_czk, municipal_fee_czk, eet_amount_czk
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            str(payment.payment_id),
            str(operation_key),
            str(link.case_id),
            link.receipt_nr,
            link.receipt_version_id,
            payment.kind,
            str(payment.original_payment_id) if payment.original_payment_id else None,
            payment.method,
            payment.paid_at.isoformat(),
            payment.rule_version,
            payment.currency,
            payment.amount_czk,
            payment.municipal_fee_czk,
            payment.eet_amount_czk,
        ),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PaymentRequest:
    """Údaje výslovně potvrzené obsluhou, stejné i při opakování pokynu."""

    operation_key: UUID
    register: RegisterIdentity
    amount_czk: int
    method: Literal["cash", "qr"]
    paid_at: datetime
    deposit_verified: bool = False
    original_payment_id: UUID | None = None
    refund_fee_czk: int | None = None
    currency: str = "CZK"

    def fingerprint(self, receipt_data: dict) -> str:
        validate_timestamp(self.paid_at)
        # Návrh čísla se může mezi kliknutím a potvrzením transakce změnit.
        fields = {k: v for k, v in receipt_data.items() if k != "receiptNr"}
        return request_hash(
            "payment",
            fields,
            asdict(self.register),
            self.amount_czk,
            self.method,
            self.paid_at.isoformat(),
            self.deposit_verified,
            self.currency,
            str(self.original_payment_id) if self.original_payment_id else None,
            self.refund_fee_czk,
        )


def replay_payment(
    db: sqlite3.Connection, key: UUID, fingerprint: str, base: ReceiptLink | None
) -> RecordedPayment | None:
    previous = previous_operation(db, key, fingerprint)
    if previous is None:
        return None
    payment = payment_for_operation(db, key)
    if base != payment.receipt and not (
        (base is None and previous["base_version_id"] is None)
        or (
            base is not None
            and base.case_id == payment.receipt.case_id
            and base.receipt_nr == payment.receipt.receipt_nr
            and base.receipt_version_id == previous["base_version_id"]
        )
    ):
        raise OperationConflict("Pokyn patří jiné verzi dokladu.")
    entries = outbox_for_operation(db, key)
    if len(entries) != int(payment.eet_amount_czk != 0):
        raise sqlite3.IntegrityError("Platba nemá odpovídající tržbu ve frontě.")
    return RecordedPayment(key, payment, entries[0].sale if entries else None)


def current_receipt(db: sqlite3.Connection, link: ReceiptLink) -> sqlite3.Row:
    """Zkontroluje konkrétní verzi i vyúčtování uvnitř zápisové transakce."""
    row = db.execute(
        """SELECT r.* FROM receipts r JOIN receipt_cases c USING(receipt_nr)
           WHERE r.id = ? AND r.receipt_nr = ? AND r.current_flag = 1 AND c.case_id = ?""",
        (link.receipt_version_id, link.receipt_nr, str(link.case_id)),
    ).fetchone()
    if row is None:
        raise OperationConflict(
            f"Doklad {link.receipt_nr} se mezitím změnil. Načtěte jej znovu."
        )
    return row


def write_receipt_version(
    db: sqlite3.Connection, data: dict[str, str | int], base: ReceiptLink | None
) -> ReceiptLink:
    """Společný zápis verze pro běžný doklad, vratku i fiskální opravu."""
    if not db.in_transaction:
        raise RuntimeError("Doklad vyžaduje zápisovou transakci.")
    if data.keys() != RECEIPT_COLUMNS.keys():
        raise ValueError("Pole dokladu neodpovídají schématu databáze.")
    if base is None:
        number = next_number(db, "receipt", reserve=True)
        case_id = uuid4()
    else:
        number, case_id = base.receipt_nr, base.case_id
        updated = db.execute(
            """UPDATE receipts SET current_flag = 0
               WHERE id = ? AND receipt_nr = ? AND current_flag = 1
               AND receipt_nr = (SELECT receipt_nr FROM receipt_cases WHERE case_id = ?)""",
            (base.receipt_version_id, number, str(case_id)),
        )
        if updated.rowcount != 1:
            raise OperationConflict(
                f"Doklad {number} se mezitím změnil. Načtěte jej znovu."
            )

    columns = ", ".join(RECEIPT_COLUMNS.values())
    placeholders = ", ".join("?" for _ in RECEIPT_COLUMNS)
    inserted = db.execute(
        f"INSERT INTO receipts ({columns}, current_flag) VALUES ({placeholders}, 1)",
        tuple(
            number if code == "receiptNr" else data[code] for code in RECEIPT_COLUMNS
        ),
    )
    new_id = inserted.lastrowid
    if inserted.rowcount != 1 or new_id is None:
        raise sqlite3.IntegrityError("Nová verze dokladu nebyla zapsána.")
    if base is None:
        db.execute(
            "INSERT INTO receipt_cases(case_id, receipt_nr, first_version_id) VALUES (?, ?, ?)",
            (str(case_id), number, new_id),
        )
    return ReceiptLink(case_id, new_id, number)


def record_movement(
    db: sqlite3.Connection,
    request: PaymentRequest,
    link: ReceiptLink,
    fingerprint: str,
    base_version_id: int | None,
) -> RecordedPayment:
    """Vychází z řádku uloženého ve stejné transakci, nikoli z návrhu formuláře."""
    row = current_receipt(db, link)
    if request.original_payment_id is None:
        # Na recepci se vybírá celý doplatek. Ani nový klíč z jiného okna
        # nesmí znovu zaúčtovat stejné vyúčtování.
        if db.execute(
            "SELECT 1 FROM payments WHERE case_id = ? AND kind = 'collection'",
            (str(link.case_id),),
        ).fetchone():
            raise OperationConflict("Platba již byla uložena. Načtěte doklad znovu.")
        if request.refund_fee_czk is not None:
            raise ValueError("U inkasa se poplatek obci přebírá z dokladu.")
        bill = Settlement(
            receipt=link,
            total_czk=row["receipt_ttlp"],
            item_totals={
                code.removesuffix("_ttlP"): row[column]
                for code, column in RECEIPT_COLUMNS.items()
                if code.endswith("_ttlP")
            },
            auxiliary_czk=row["aux_item_amount"],
            deposit_invoice_number=row["deposit_invoice_number"],
            deposit_amount_czk=row["deposit_amount"],
            deposit_verified=request.deposit_verified,
        )
        payment = bill.collect(
            amount_czk=request.amount_czk,
            method=request.method,
            paid_at=request.paid_at,
            currency=request.currency,
        )
    else:
        if request.refund_fee_czk is None:
            raise ValueError(
                "U vratky uveďte vracenou část poplatku obci, případně nulu."
            )
        payment = Payment(
            receipt=link,
            kind="refund",
            amount_czk=request.amount_czk,
            municipal_fee_czk=request.refund_fee_czk,
            method=request.method,
            paid_at=request.paid_at,
            original_payment_id=request.original_payment_id,
            currency=request.currency,
        )
        validate_refund_document(
            payments_for(db, link.case_id),
            -payment.amount_czk,
            -payment.municipal_fee_czk,
            row["receipt_ttlp"] - row["deposit_amount"],
            row[RECEIPT_COLUMNS["mFee_ttlP"]],
        )

    key = request.operation_key
    insert_payment(db, key, payment, fingerprint, base_version_id=base_version_id)
    sale = None
    if payment.eet_amount_czk:
        sale = FiscalSale(
            next_number(db, "fiscal", reserve=True),
            payment.payment_id,
            payment.eet_amount_czk,
            payment.paid_at,
        )
        enqueue(db, key, sale, request.register)
    return RecordedPayment(key, payment, sale)


def correct_sale(
    path: Path,
    operation_key: UUID,
    original_number: str,
    *,
    receipt: ReceiptLink,
    corrected_at: datetime,
) -> FiscalCorrection:
    """Obě části opravy P07 uloží společně, bez dalšího inkasa nebo výdeje."""
    validate_timestamp(corrected_at)
    fingerprint = request_hash(
        "correction",
        original_number,
        str(receipt.case_id),
        receipt.receipt_version_id,
        receipt.receipt_nr,
        corrected_at.isoformat(),
    )
    with transaction(path) as db:
        previous = previous_operation(db, operation_key, fingerprint)
        if previous is not None:
            pair = outbox_for_operation(db, operation_key)
            if len(pair) != 2 or [item.part for item in pair] != [
                "reversal",
                "replacement",
            ]:
                raise sqlite3.IntegrityError("Neúplná oprava tržby.")
            link = ReceiptLink(
                receipt.case_id, previous["receipt_version_id"], receipt.receipt_nr
            )
            return FiscalCorrection(operation_key, pair[0].sale, pair[1].sale, link)

        row = current_receipt(db, receipt)
        original = outbox_item(db, original_number)
        if original.state not in ("confirmed", "warning"):
            raise OperationConflict("Oprava vyžaduje potvrzenou původní tržbu.")
        payment = payment_for_operation(db, original.operation_key)
        if payment.receipt.case_id != receipt.case_id:
            raise OperationConflict("Tržba patří jinému vyúčtování.")
        if db.execute(
            "SELECT 1 FROM eet_outbox WHERE original_number = ?", (original_number,)
        ).fetchone():
            raise OperationConflict("Tržba již byla opravena.")

        operations = PaymentOperations(lambda: next_number(db, "fiscal", reserve=True))
        operations.record(original.operation_key, payment, existing_sale=original.sale)
        correction = operations.correct(
            operation_key, original_number, corrected_at=corrected_at
        )
        data = {code: row[column] for code, column in RECEIPT_COLUMNS.items()}
        data["paymentDate"] = corrected_at.strftime("%d.%m.%Y %H:%M:%S")
        link = write_receipt_version(db, data, receipt)
        insert_operation(
            db,
            operation_key,
            "correction",
            link.receipt_version_id,
            fingerprint,
            receipt.receipt_version_id,
        )
        enqueue(db, operation_key, correction.reversal, original.register)
        enqueue(db, operation_key, correction.replacement, original.register)
        return replace(correction, receipt=link)
