"""Založení a kontrola samostatné databáze sezóny bez importu historie."""

from __future__ import annotations

import argparse
import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Literal

from .Config import Config, RECEIPT_COUNTER_FILE
from .Payment import SERVICE_CODES

SCHEMA_VERSION = 1
MAX_COUNTER = 2**63 - 1
_APPLICATION_IDS = {
    "production": int.from_bytes(b"UCTP", "big"),
    "playground": int.from_bytes(b"UCTT", "big"),
}


class SeasonDatabaseError(sqlite3.DatabaseError):
    """Databáze není připravena k bezpečnému provozu."""


def database_path(value: str | Path | None) -> Path:
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise SeasonDatabaseError("V konfiguraci chybí cesta mainDbFile.")
    return Path(value).absolute()


def _column_name(code: str) -> str:
    return "".join("_" + c.lower() if c.isupper() else c for c in code).strip("_")


_ITEM_COLUMNS = {
    code + suffix: _column_name(code + suffix)
    for code in sorted(SERVICE_CODES | {"mFee", "cP5", "feeFreePersons"})
    for suffix in ("_cnt", "_dCnt", "_ttlP")
}
RECEIPT_COLUMNS = {
    "receiptNr": "receipt_nr",
    "customerName": "customer_name",
    "customerAddress": "customer_address",
    "documentId": "document_id",
    "paymentDate": "payment_date",
    "note": "note",
    "receiptTtlP": "receipt_ttlp",
    "auxItemText": "aux_item_text",
    "auxItemAmount": "aux_item_amount",
    "depositInvoiceNumber": "deposit_invoice_number",
    "depositAmount": "deposit_amount",
    "balanceDue": "balance_due",
    "account_transfer_flag": "account_transfer_flag",
    **_ITEM_COLUMNS,
}
_ITEM_DDL = ", ".join(
    f"{name} INTEGER NOT NULL DEFAULT 0" for name in _ITEM_COLUMNS.values()
)

_SCHEMA = {
    "receipts": f"""CREATE TABLE receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_nr TEXT NOT NULL CHECK (length(receipt_nr) > 0),
        customer_name TEXT NOT NULL, customer_address TEXT NOT NULL,
        document_id TEXT NOT NULL, payment_date TEXT NOT NULL, note TEXT NOT NULL,
        receipt_ttlp INTEGER NOT NULL, aux_item_text TEXT NOT NULL,
        aux_item_amount INTEGER NOT NULL, deposit_invoice_number TEXT NOT NULL,
        deposit_amount INTEGER NOT NULL, balance_due INTEGER NOT NULL,
        account_transfer_flag INTEGER NOT NULL CHECK (account_transfer_flag IN (0,1)),
        current_flag INTEGER NOT NULL CHECK (current_flag IN (0,1)),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        {_ITEM_DDL},
        UNIQUE(id, receipt_nr)
    ) STRICT""",
    "idx_receipts_unique_current": "CREATE UNIQUE INDEX idx_receipts_unique_current ON receipts(receipt_nr) WHERE current_flag = 1",
    "idx_receipts_created_at": "CREATE INDEX idx_receipts_created_at ON receipts(created_at)",
    "counters": """CREATE TABLE counters (
        name TEXT PRIMARY KEY CHECK (name IN ('receipt','fiscal')),
        next_value INTEGER NOT NULL CHECK (next_value > 0),
        width INTEGER NOT NULL CHECK (width > 0)
    ) STRICT""",
    "receipt_cases": """CREATE TABLE receipt_cases (
        case_id TEXT PRIMARY KEY,
        receipt_nr TEXT NOT NULL UNIQUE,
        first_version_id INTEGER NOT NULL UNIQUE,
        UNIQUE(case_id, receipt_nr),
        FOREIGN KEY(first_version_id, receipt_nr) REFERENCES receipts(id, receipt_nr)
    ) STRICT""",
    "payment_operations": """CREATE TABLE payment_operations (
        operation_key TEXT PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ('collection','refund','correction')),
        request_hash TEXT NOT NULL,
        base_version_id INTEGER REFERENCES receipts(id),
        receipt_version_id INTEGER NOT NULL REFERENCES receipts(id),
        UNIQUE(operation_key, kind, receipt_version_id)
    ) STRICT""",
    "payments": """CREATE TABLE payments (
        payment_id TEXT PRIMARY KEY,
        operation_key TEXT NOT NULL UNIQUE,
        case_id TEXT NOT NULL, receipt_nr TEXT NOT NULL, receipt_version_id INTEGER NOT NULL,
        kind TEXT NOT NULL, original_payment_id TEXT REFERENCES payments(payment_id),
        method TEXT NOT NULL CHECK (method IN ('cash','qr')),
        paid_at TEXT NOT NULL, rule_version TEXT NOT NULL,
        currency TEXT NOT NULL CHECK (currency = 'CZK'),
        amount_czk INTEGER NOT NULL, municipal_fee_czk INTEGER NOT NULL,
        eet_amount_czk INTEGER NOT NULL,
        CHECK (eet_amount_czk = amount_czk - municipal_fee_czk),
        CHECK ((kind = 'collection' AND original_payment_id IS NULL
                AND amount_czk > 0 AND municipal_fee_czk BETWEEN 0 AND amount_czk)
            OR (kind = 'refund' AND original_payment_id IS NOT NULL
                AND original_payment_id <> payment_id AND amount_czk < 0
                AND municipal_fee_czk BETWEEN amount_czk AND 0)),
        FOREIGN KEY(case_id, receipt_nr) REFERENCES receipt_cases(case_id, receipt_nr),
        FOREIGN KEY(receipt_version_id, receipt_nr) REFERENCES receipts(id, receipt_nr),
        FOREIGN KEY(operation_key, kind, receipt_version_id)
            REFERENCES payment_operations(operation_key, kind, receipt_version_id)
    ) STRICT""",
    "idx_payments_case": "CREATE INDEX idx_payments_case ON payments(case_id)",
    "idx_payments_origin": "CREATE INDEX idx_payments_origin ON payments(original_payment_id)",
    "check_refund": """CREATE TRIGGER check_refund BEFORE INSERT ON payments
        WHEN NEW.kind = 'refund'
        BEGIN
            SELECT RAISE(ABORT, 'Neplatný původ nebo výše vratky')
            WHERE NOT EXISTS (
                SELECT 1 FROM payments p WHERE p.payment_id = NEW.original_payment_id
                AND p.kind = 'collection' AND p.case_id = NEW.case_id AND p.method = NEW.method
                AND p.eet_amount_czk + NEW.eet_amount_czk >=
                    (SELECT coalesce(sum(-eet_amount_czk), 0) FROM payments
                     WHERE original_payment_id = p.payment_id)
                AND p.municipal_fee_czk + NEW.municipal_fee_czk >=
                    (SELECT coalesce(sum(-municipal_fee_czk), 0) FROM payments
                     WHERE original_payment_id = p.payment_id)
            );
        END""",
    "payments_no_update": """CREATE TRIGGER payments_no_update BEFORE UPDATE ON payments
        BEGIN SELECT RAISE(ABORT, 'Pohyb nelze přepsat'); END""",
    "payments_no_delete": """CREATE TRIGGER payments_no_delete BEFORE DELETE ON payments
        BEGIN SELECT RAISE(ABORT, 'Pohyb nelze smazat'); END""",
    "eet_outbox": """CREATE TABLE eet_outbox (
        porad_cis TEXT PRIMARY KEY CHECK (length(porad_cis) BETWEEN 1 AND 25),
        operation_key TEXT NOT NULL REFERENCES payment_operations(operation_key),
        payment_id TEXT NOT NULL REFERENCES payments(payment_id),
        part TEXT NOT NULL CHECK (part IN ('payment','reversal','replacement')),
        original_number TEXT REFERENCES eet_outbox(porad_cis),
        environment TEXT NOT NULL CHECK (environment IN ('playground','production')),
        eic_popl TEXT NOT NULL, id_jednotky TEXT NOT NULL, id_pokl TEXT NOT NULL,
        dat_trzby TEXT NOT NULL, amount_czk INTEGER NOT NULL CHECK (amount_czk <> 0),
        state TEXT NOT NULL DEFAULT 'pending'
            CHECK (state IN ('pending','sending','confirmed','warning','retry','rejected','uncertain')),
        UNIQUE(operation_key, part), UNIQUE(payment_id, part), UNIQUE(original_number, part),
        CHECK ((part = 'payment' AND original_number IS NULL)
            OR (part = 'reversal' AND original_number IS NOT NULL AND amount_czk < 0)
            OR (part = 'replacement' AND original_number IS NOT NULL AND amount_czk > 0))
    ) STRICT""",
    "idx_outbox_state": "CREATE INDEX idx_outbox_state ON eet_outbox(environment, state)",
    "outbox_link": """CREATE TRIGGER outbox_link BEFORE INSERT ON eet_outbox
        BEGIN
            SELECT RAISE(ABORT, 'Nesprávná vazba tržby na pohyb nebo opravu')
            WHERE NOT EXISTS (
                SELECT 1 FROM payment_operations op JOIN payments p ON p.payment_id = NEW.payment_id
                WHERE op.operation_key = NEW.operation_key AND (
                    (NEW.part = 'payment' AND p.operation_key = op.operation_key)
                    OR (op.kind = 'correction' AND p.kind = 'collection' AND EXISTS (
                        SELECT 1 FROM eet_outbox original
                        WHERE original.porad_cis = NEW.original_number
                        AND original.payment_id = p.payment_id AND original.part = 'payment'
                        AND original.environment = NEW.environment
                        AND ((NEW.part = 'reversal' AND NEW.amount_czk = -original.amount_czk)
                          OR (NEW.part = 'replacement' AND NEW.amount_czk = p.eet_amount_czk))
                    ))
                )
            );
        END""",
    "outbox_immutable": """CREATE TRIGGER outbox_immutable BEFORE UPDATE OF
        porad_cis, operation_key, payment_id, part, original_number, environment,
        eic_popl, id_jednotky, id_pokl, dat_trzby, amount_czk ON eet_outbox
        BEGIN SELECT RAISE(ABORT, 'Data tržby nelze přepsat'); END""",
    "outbox_no_delete": """CREATE TRIGGER outbox_no_delete BEFORE DELETE ON eet_outbox
        BEGIN SELECT RAISE(ABORT, 'Tržbu nelze smazat'); END""",
    "eet_attempts": """CREATE TABLE eet_attempts (
        uuid_zpravy TEXT PRIMARY KEY,
        porad_cis TEXT NOT NULL REFERENCES eet_outbox(porad_cis),
        attempt_no INTEGER NOT NULL CHECK (attempt_no > 0),
        prvni_zaslani INTEGER NOT NULL CHECK (prvni_zaslani = (attempt_no = 1)),
        dat_odesl TEXT NOT NULL, completed_at TEXT, dat_prij TEXT,
        result TEXT CHECK (result IN ('confirmed','warning','retry','rejected','uncertain','verified')),
        pok TEXT, diagnostic_code TEXT, diagnostic TEXT,
        UNIQUE(porad_cis, attempt_no),
        CHECK ((result IS NULL) = (completed_at IS NULL)),
        CHECK ((coalesce(result,'') IN ('confirmed','warning') AND pok IS NOT NULL
                AND length(trim(pok)) > 0 AND dat_prij IS NOT NULL)
               OR (coalesce(result,'') NOT IN ('confirmed','warning') AND pok IS NULL))
    ) STRICT""",
    "attempt_identity": """CREATE TRIGGER attempt_identity BEFORE UPDATE OF
        uuid_zpravy, porad_cis, attempt_no, prvni_zaslani, dat_odesl ON eet_attempts
        BEGIN SELECT RAISE(ABORT, 'Identitu pokusu nelze změnit'); END""",
    "attempt_finished": """CREATE TRIGGER attempt_finished BEFORE UPDATE ON eet_attempts
        WHEN OLD.result IS NOT NULL
        BEGIN SELECT RAISE(ABORT, 'Výsledek pokusu nelze přepsat'); END""",
    "attempt_no_delete": """CREATE TRIGGER attempt_no_delete BEFORE DELETE ON eet_attempts
        BEGIN SELECT RAISE(ABORT, 'Pokus nelze smazat'); END""",
}


def _open(path: Path) -> sqlite3.Connection:
    # mode=rw vylučuje vytvoření náhradní databáze i po ztrátě souboru za běhu.
    try:
        db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    except sqlite3.Error as error:
        raise SeasonDatabaseError(
            f"Nelze otevřít databázi sezóny {path}. Zkontrolujte mainDbFile: {error}"
        ) from error
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def _validate(db: sqlite3.Connection) -> None:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise SeasonDatabaseError(
            f"Nepodporovaná verze schématu {version}, očekávána {SCHEMA_VERSION}."
        )
    objects = dict(
        db.execute("SELECT name, sql FROM sqlite_schema WHERE sql IS NOT NULL")
    )
    for name, ddl in _SCHEMA.items():
        if objects.get(name) != ddl:
            raise SeasonDatabaseError(f"Neúplné nebo neplatné schéma: {name}.")
    counters = db.execute("SELECT name, next_value, width FROM counters").fetchall()
    if {row["name"] for row in counters} != {"receipt", "fiscal"} or any(
        not 0 < row["next_value"] <= MAX_COUNTER or not 0 < row["width"] <= 19
        for row in counters
    ):
        raise SeasonDatabaseError("Chybí nebo je poškozený čítač dokladů či tržeb.")


def check_environment(db: sqlite3.Connection, environment: str) -> None:
    """Značka je součástí SQLite i po zkopírování souboru pod jiným jménem."""
    marker = db.execute("PRAGMA application_id").fetchone()[0]
    if marker == 0 and environment == "production":
        # Původní databáze bez značky nesmí otevřít vývojářský profil.
        return
    if environment not in _APPLICATION_IDS or marker != _APPLICATION_IDS[environment]:
        raise SeasonDatabaseError("Databáze patří jinému prostředí EET.")


def connect(path: Path, *, environment: str | None = None) -> sqlite3.Connection:
    """Otevře pouze ověřenou databázi, žádná oprava schématu při startu."""
    db = _open(path)
    try:
        _validate(db)
        if environment is not None:
            check_environment(db, environment)
    except sqlite3.Error:
        db.close()
        raise
    return db


@contextmanager
def transaction(
    path: Path, *, environment: str | None = None
) -> Generator[sqlite3.Connection, None, None]:
    """Rezervuje zápis před čtením stavu; při výjimce vrátí všechny změny."""
    with closing(connect(path, environment=environment)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def next_number(
    db: sqlite3.Connection, name: Literal["receipt", "fiscal"], *, reserve: bool
) -> str:
    """Náhled nic nespotřebuje. Rezervace je součástí transakce dokladu či tržby."""
    if reserve and not db.in_transaction:
        raise RuntimeError("Číslo lze přidělit pouze v zápisové transakci.")
    row = db.execute(
        "SELECT next_value, width FROM counters WHERE name = ?", (name,)
    ).fetchone()
    if row is None or not 0 < row["next_value"] < MAX_COUNTER:
        raise SeasonDatabaseError(f"Chybějící, neplatný nebo vyčerpaný čítač: {name}.")
    number = str(row["next_value"]).zfill(row["width"])
    if reserve:
        updated = db.execute(
            "UPDATE counters SET next_value = next_value + 1 WHERE name = ? AND next_value = ?",
            (name, row["next_value"]),
        )
        if updated.rowcount != 1:
            raise SeasonDatabaseError(f"Nepodařilo se posunout čítač: {name}.")
    return number


def create_database(
    path: Path, *, first_receipt: int, width: int, environment: str = "production"
) -> None:
    """Výslovné založení. Nepřepisuje ani existující prázdný soubor."""
    path = database_path(path)
    if environment not in _APPLICATION_IDS:
        raise SeasonDatabaseError("Neznámé prostředí databáze EET.")
    if type(first_receipt) is not int or not 0 < first_receipt < MAX_COUNTER:
        raise ValueError("Neplatné první číslo dokladu.")
    if type(width) is not int or not 0 < width <= 19:
        raise ValueError("Neplatná šířka čísla dokladu.")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.touch(exist_ok=False)
    except FileExistsError as error:
        raise SeasonDatabaseError(
            f"Soubor {path} již existuje. Zvolte novou cestu."
        ) from error

    with closing(_open(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(f"PRAGMA application_id = {_APPLICATION_IDS[environment]}")
        for ddl in _SCHEMA.values():
            db.execute(ddl)
        db.executemany(
            "INSERT INTO counters(name, next_value, width) VALUES (?, ?, ?)",
            [("receipt", first_receipt, width), ("fiscal", 1, 1)],
        )
        db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        _validate(db)


def _read_receipt_counter(counter_file: Path) -> tuple[int, int] | None:
    """Vrátí číslo a šířku zápisu. Jen u již založené sezóny smí soubor chybět."""
    seed = counter_file.absolute()
    try:
        lines = seed.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as error:
        raise SeasonDatabaseError(
            f"Nelze načíst příští číslo dokladu z {seed}: {error}"
        ) from error
    if (
        len(lines) != 1
        or not lines[0].isascii()
        or not lines[0].isdigit()
        or len(lines[0]) > 19
        or not 0 < int(lines[0]) < MAX_COUNTER
    ):
        raise SeasonDatabaseError(
            f"Soubor {seed} musí obsahovat jediný řádek s kladným číslem dokladu "
            f"(nejvýše 19 číslic, hodnota do {MAX_COUNTER - 1})."
        )
    return int(lines[0]), len(lines[0])


def sync_receipt_counter(
    path: Path,
    *,
    counter_file: Path = RECEIPT_COUNTER_FILE,
    environment: str | None = None,
) -> None:
    """Při startu pokladny lze příští číslo dokladu pouze zvýšit."""
    configured = _read_receipt_counter(counter_file)
    if configured is None:
        return
    number, width = configured
    with transaction(path, environment=environment) as db:
        db.execute(
            """UPDATE counters SET next_value = ?, width = max(width, ?)
               WHERE name = 'receipt' AND next_value < ?""",
            (number, width, number),
        )


def create_season() -> Path:
    """Založí novou sezónu s povinným prvním číslem dokladu."""
    config = Config()
    if getattr(config, "eet", None) is not None:
        config.eet.operational_register()
    path = database_path(config.main_db_file)
    seed = getattr(config, "receipt_counter_file", RECEIPT_COUNTER_FILE)
    configured = _read_receipt_counter(seed)
    if configured is None:
        raise SeasonDatabaseError(
            f"Chybí soubor s prvním číslem dokladu: {seed.absolute()}"
        )
    number, width = configured
    create_database(
        path,
        first_receipt=number,
        width=width,
        environment=getattr(config, "database_environment", "production"),
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Založení nové sezóny Účtenek")
    parser.add_argument(
        "--create",
        action="store_true",
        required=True,
        help="Založit novou databázi ve zvoleném prostředí podle config.json.",
    )
    parser.parse_args()
    try:
        path = create_season()
    except (sqlite3.Error, OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Sezónu nelze založit: {error}\n")
    print(f"Databáze nové sezóny byla založena: {path}")


if __name__ == "__main__":
    main()
