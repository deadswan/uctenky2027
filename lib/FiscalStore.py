"""Místní fronta tržeb. Zápisy probíhají bez síťových volání."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from .Config import EetProfile
from .Payment import format_eet_amount
from .PaymentOperations import FiscalSale, OperationConflict, SubmissionAttempt
from .PaymentValidator import validate_timestamp
from .RegisterIdentity import RegisterIdentity
from .SeasonDatabase import check_environment, transaction


@dataclass(frozen=True, slots=True)
class OutboxItem:
    sale: FiscalSale
    register: RegisterIdentity
    operation_key: UUID
    part: Literal["payment", "reversal", "replacement"]
    state: str

    @property
    def data(self) -> dict[str, str]:
        """Jen údaje tržby; místní vazby a osobní údaje do zprávy nepatří."""
        return {
            "eic_popl": self.register.eic_popl,
            "id_jednotky": self.register.id_jednotky,
            "id_pokl": self.register.id_pokl,
            "porad_cis": self.sale.porad_cis,
            "dat_trzby": self.sale.dat_trzby.isoformat(timespec="seconds"),
            "celk_trzba": format_eet_amount(self.sale.amount_czk),
        }


def enqueue(
    db: sqlite3.Connection,
    operation_key: UUID,
    sale: FiscalSale,
    register: RegisterIdentity,
) -> None:
    if not db.in_transaction:
        raise RuntimeError("Tržba vyžaduje zápisovou transakci.")
    check_environment(db, register.environment)
    part = "payment"
    if sale.original_number is not None:
        part = "reversal" if sale.amount_czk < 0 else "replacement"
    db.execute(
        """INSERT INTO eet_outbox(
            porad_cis, operation_key, payment_id, part, original_number, environment,
            eic_popl, id_jednotky, id_pokl, dat_trzby, amount_czk
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            sale.porad_cis,
            str(operation_key),
            str(sale.payment_id),
            part,
            sale.original_number,
            register.environment,
            register.eic_popl,
            register.id_jednotky,
            register.id_pokl,
            sale.dat_trzby.isoformat(),
            sale.amount_czk,
        ),
    )


def _item(row: sqlite3.Row) -> OutboxItem:
    return OutboxItem(
        FiscalSale(
            row["porad_cis"],
            UUID(row["payment_id"]),
            row["amount_czk"],
            datetime.fromisoformat(row["dat_trzby"]),
            row["original_number"],
        ),
        RegisterIdentity(
            row["environment"], row["eic_popl"], row["id_jednotky"], row["id_pokl"]
        ),
        UUID(row["operation_key"]),
        row["part"],
        row["state"],
    )


def outbox_item(db: sqlite3.Connection, number: str) -> OutboxItem:
    row = db.execute(
        "SELECT * FROM eet_outbox WHERE porad_cis = ?", (number,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Tržba {number} nebyla nalezena.")
    return _item(row)


def outbox_for_operation(
    db: sqlite3.Connection, operation_key: UUID
) -> tuple[OutboxItem, ...]:
    rows = db.execute(
        "SELECT * FROM eet_outbox WHERE operation_key = ? ORDER BY rowid",
        (str(operation_key),),
    )
    return tuple(_item(row) for row in rows)


def outbox_for_case(db: sqlite3.Connection, case_id: UUID) -> tuple[OutboxItem, ...]:
    """Tržby všech verzí téhož dokladu včetně vratek a opravných dvojic."""
    rows = db.execute(
        """SELECT o.* FROM eet_outbox o JOIN payments p USING(payment_id)
           WHERE p.case_id = ? ORDER BY o.rowid""",
        (str(case_id),),
    )
    return tuple(_item(row) for row in rows)


def start_attempt(
    path: Path,
    number: str,
    register: RegisterIdentity | EetProfile,
    *,
    uuid_zpravy: UUID,
    dat_odesl: datetime,
) -> SubmissionAttempt:
    """Vyhradí pokus a uvolní transakci ještě před předáním zprávy klientovi."""
    validate_timestamp(dat_odesl)
    if not isinstance(uuid_zpravy, UUID):
        raise ValueError("Chybí UUID pokusu.")
    if isinstance(register, EetProfile):
        register = register.operational_register()
    with transaction(path) as db:
        item = outbox_item(db, number)
        if item.register != register:
            raise ValueError("Tržba patří jinému prostředí nebo pokladně.")
        check_environment(db, register.environment)
        if item.state not in ("pending", "retry", "uncertain"):
            raise OperationConflict("Stav tržby nedovoluje další pokus.")
        sequence = db.execute(
            "SELECT count(*) + 1 FROM eet_attempts WHERE porad_cis = ?", (number,)
        ).fetchone()[0]
        db.execute(
            """INSERT INTO eet_attempts(
                uuid_zpravy, porad_cis, attempt_no, prvni_zaslani, dat_odesl
            ) VALUES (?, ?, ?, ?, ?)""",
            (str(uuid_zpravy), number, sequence, sequence == 1, dat_odesl.isoformat()),
        )
        db.execute("UPDATE eet_outbox SET state='sending' WHERE porad_cis=?", (number,))
    return SubmissionAttempt(item.sale, uuid_zpravy, dat_odesl, sequence == 1)


def finish_attempt(
    path: Path,
    uuid_zpravy: UUID,
    *,
    result: Literal[
        "confirmed", "warning", "retry", "rejected", "uncertain", "verified"
    ],
    completed_at: datetime,
    dat_prij: datetime | None = None,
    pok: str | None = None,
    diagnostic_code: str | None = None,
    diagnostic: str | None = None,
) -> None:
    """Uloží výsledek již vyhodnocený klientem a stav fronty společně."""
    validate_timestamp(completed_at)
    if dat_prij is not None:
        validate_timestamp(dat_prij)
    if result in ("confirmed", "warning"):
        if not pok or not pok.strip() or dat_prij is None:
            raise ValueError("Potvrzení vyžaduje POK a čas přijetí.")
    elif pok is not None:
        raise ValueError("Nepotvrzený pokus nesmí obsahovat POK.")

    with transaction(path) as db:
        pending = db.execute(
            "SELECT porad_cis FROM eet_attempts WHERE uuid_zpravy = ? AND result IS NULL",
            (str(uuid_zpravy),),
        ).fetchone()
        if pending is None:
            raise OperationConflict("Neznámý nebo již uzavřený pokus.")
        db.execute(
            """UPDATE eet_attempts SET result=?, completed_at=?, dat_prij=?, pok=?,
                diagnostic_code=?, diagnostic=? WHERE uuid_zpravy=?""",
            (
                result,
                completed_at.isoformat(),
                dat_prij.isoformat() if dat_prij else None,
                pok,
                diagnostic_code,
                diagnostic,
                str(uuid_zpravy),
            ),
        )
        state = "pending" if result == "verified" else result
        updated = db.execute(
            "UPDATE eet_outbox SET state=? WHERE porad_cis=? AND state='sending'",
            (state, pending["porad_cis"]),
        )
        if updated.rowcount != 1:
            raise OperationConflict("Pokusu neodpovídá stav fronty.")


def attempt_history(db: sqlite3.Connection, number: str) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM eet_attempts WHERE porad_cis = ? ORDER BY attempt_no", (number,)
    ).fetchall()
