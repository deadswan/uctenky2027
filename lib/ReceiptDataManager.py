import sqlite3
from contextlib import closing
from odf.opendocument import load
from odf import table, text
from tkinter import messagebox
import shutil
import os
from datetime import datetime
from uuid import UUID

from lib.Payment import ReceiptLink
from lib.PaymentOperations import OperationConflict, RecordedPayment
from lib.PaymentStore import (
    PaymentRequest,
    current_receipt,
    record_movement,
    replay_payment,
    write_receipt_version,
)
from lib.Receipt import Receipt
from lib.SeasonDatabase import RECEIPT_COLUMNS, connect, database_path, next_number, transaction

class ReceiptDataManager:
    """Handles loading and saving receipt data to/from files"""
    
    def __init__(self, config):
        self.config = config
        profile = getattr(config, "eet", None)
        self.register = profile.operational_register() if profile is not None else None
        self.environment = getattr(config, "database_environment", "production")
        self.playground = self.register is not None and self.environment == "playground"
        self.db_path = database_path(getattr(config, "main_db_file", None))
        with closing(self._connect()) as db:
            if self.register is not None and db.execute(
                """SELECT 1 FROM eet_outbox WHERE environment <> ? OR eic_popl <> ?
                   OR id_jednotky <> ? OR id_pokl <> ? LIMIT 1""",
                (self.register.environment, self.register.eic_popl,
                 self.register.id_jednotky, self.register.id_pokl),
            ).fetchone():
                raise OperationConflict("Fronta tržeb patří jiné pokladně nebo prostředí.")

    def _connect(self):
        return connect(self.db_path, environment=self.environment)

    def _coerce_value_for_field(self, field_code, value):
        if value is None:
            if field_code.endswith("_cnt") or field_code.endswith("_dCnt") or field_code.endswith("_ttlP") or field_code in ("receiptTtlP", "auxItemAmount", "depositAmount", "balanceDue", "account_transfer_flag"):
                return 0
            return ""

        if field_code == "documentId":
            return str(value)

        if field_code.endswith("_cnt") or field_code.endswith("_dCnt") or field_code.endswith("_ttlP") or field_code in ("receiptTtlP", "auxItemAmount", "depositAmount", "balanceDue", "account_transfer_flag"):
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0

        return str(value)

    def _get_cell_text(self, cell):
        p_elements = cell.getElementsByType(text.P)
        if p_elements:
            return str(p_elements[0]).strip()
        return ""

    def _expand_row_headers(self, header_row):
        headers = []
        for cell in header_row.getElementsByType(table.TableCell):
            repeated = cell.getAttribute("numbercolumnsrepeated")
            repeat_count = int(repeated) if repeated else 1
            value = self._get_cell_text(cell)
            for _ in range(repeat_count):
                headers.append(value)
        return headers

    def _normalize_template_column_name(self, raw_name):
        name = str(raw_name).strip() if raw_name is not None else ""
        if len(name) >= 2 and name.startswith("{") and name.endswith("}"):
            name = name[1:-1].strip()
        return name.lower()

    def _append_ods_cell(self, ods_row, value):
        new_cell = table.TableCell()
        if isinstance(value, (int, float)):
            new_cell.setAttribute("valuetype", "float")
            new_cell.setAttribute("value", str(value))
            new_cell.appendChild(text.P(text=str(value)))
        else:
            new_cell.setAttribute("valuetype", "string")
            text_value = "" if value is None else str(value)
            new_cell.appendChild(text.P(text=text_value))
        ods_row.appendChild(new_cell)

    def get_next_receipt_number(self) -> str | None:
        """Náhled pro formulář. Číslo se přidělí teprve při uložení."""
        try:
            with closing(self._connect()) as connection:
                return next_number(connection, "receipt", reserve=False)
        except sqlite3.Error as e:
            messagebox.showerror("Chyba", f"Nepodařilo se načíst číslo dokladu: {e}")
            return None
    
    def load_receipt(
        self,
        receipt: Receipt,
        receipt_nr: str | int,
        show_not_found_error: bool = True,
        *,
        version_id: int | None = None,
    ) -> bool:
        """Načte aktuální doklad, nebo pro kopii přesně určenou uloženou verzi."""
        try:
            with closing(self._connect()) as connection:
                if version_id is None:
                    target_row = connection.execute(
                        "SELECT r.*, c.case_id FROM receipts r JOIN receipt_cases c USING(receipt_nr) "
                        "WHERE r.receipt_nr = ? AND r.current_flag = 1",
                        (str(receipt_nr),),
                    ).fetchone()
                else:
                    target_row = connection.execute(
                        "SELECT r.*, c.case_id FROM receipts r JOIN receipt_cases c USING(receipt_nr) "
                        "WHERE r.receipt_nr = ? AND r.id = ?",
                        (str(receipt_nr), version_id),
                    ).fetchone()
                adjustment = ""
                if target_row is not None:
                    adjustment = self._adjustment_text(connection, target_row["id"])

            if target_row is None:
                if show_not_found_error:
                    messagebox.showerror(
                        "Chyba",
                        f"Doklad s číslem {receipt_nr} nebyl nalezen"
                        if version_id is None
                        else f"Uložená verze dokladu {receipt_nr} nebyla nalezena.",
                    )
                return False

            for field_code, column_name in RECEIPT_COLUMNS.items():
                raw_value = target_row[column_name]
                value = self._coerce_value_for_field(field_code, raw_value)

                if field_code == "receiptNr":
                    receipt.receipt_nr.set_value(str(value))
                elif field_code == "customerName":
                    receipt.customer_name.set_value(str(value))
                    receipt.backup_customer_name = str(value)
                elif field_code == "documentId":
                    receipt.document_id.set_value(str(value))
                elif field_code == "customerAddress":
                    receipt.customer_address.set_value(str(value))
                elif field_code == "paymentDate":
                    receipt.payment_date.set_value(str(value))
                elif field_code == "note":
                    receipt.note.set_value(str(value))
                elif field_code == "receiptTtlP":
                    receipt.total_price.set_value(int(value))
                elif field_code == "auxItemText":
                    receipt.aux_item_text.set_value(str(value))
                elif field_code == "auxItemAmount":
                    receipt.aux_item_amount.set_value(int(value))
                elif field_code == "depositInvoiceNumber":
                    receipt.deposit_invoice_number.set_value(str(value))
                elif field_code == "depositAmount":
                    receipt.deposit_amount.set_value(int(value))
                elif field_code == "balanceDue":
                    receipt.balance_due.set_value(int(value))
                elif field_code == "account_transfer_flag":
                    receipt.account_transfer_flag.set_value(int(value))
                else:
                    receipt.set_field_value(field_code, int(value))

            receipt.refresh_receipt_counts()
            receipt.case_id = UUID(target_row["case_id"])
            receipt.version_id = target_row["id"]
            receipt.adjustment_text = adjustment
            return True

        except (sqlite3.Error, IndexError, ValueError, OverflowError) as e:
            messagebox.showerror("Chyba", f"Nepodařilo se načíst doklad: {e}")
            return False
    
    @staticmethod
    def _adjustment_text(db: sqlite3.Connection, version_id: int) -> str:
        refund = db.execute(
            "SELECT amount_czk, municipal_fee_czk FROM payments "
            "WHERE receipt_version_id = ? AND kind = 'refund'",
            (version_id,),
        ).fetchone()
        if refund is not None:
            return (
                f"Opravný doklad: vráceno {-refund['amount_czk']} Kč, "
                f"z toho pro obec {-refund['municipal_fee_czk']} Kč."
            )
        pair = db.execute(
            """SELECT rev.original_number, rev.amount_czk, repl.amount_czk
               FROM payment_operations op
               JOIN eet_outbox rev ON rev.operation_key = op.operation_key AND rev.part = 'reversal'
               JOIN eet_outbox repl ON repl.operation_key = op.operation_key AND repl.part = 'replacement'
               WHERE op.receipt_version_id = ? AND op.kind = 'correction'""",
            (version_id,),
        ).fetchone()
        if pair is not None:
            return (
                f"Opravný doklad: tržba {pair[0]}, {pair[1]} Kč a +{pair[2]} Kč. "
                "Bez pohybu peněz."
            )
        return ""

    def _write_receipt(self, db: sqlite3.Connection, receipt: Receipt) -> ReceiptLink:
        """Zapíše verzi v otevřené transakci, bez změny formuláře a bez dialogů."""
        if (receipt.version_id is None) != (receipt.case_id is None):
            raise OperationConflict("Neúplná vazba na verzi dokladu.")
        base = ReceiptLink.from_saved(receipt) if receipt.version_id is not None else None
        return write_receipt_version(db, receipt.get_data_dict(), base)

    @staticmethod
    def _apply_link(receipt: Receipt, link: ReceiptLink) -> None:
        receipt.receipt_nr.set_value(link.receipt_nr)
        receipt.version_id = link.receipt_version_id
        receipt.case_id = link.case_id

    def save_with_payment(self, receipt: Receipt, request: PaymentRequest) -> RecordedPayment:
        """Samostatný pokyn pro inkaso či vratku. Neotevírá dialog ani síť."""
        if request.register.environment != self.environment or (
            self.register is not None and request.register != self.register
        ):
            raise OperationConflict("Platba nepatří aktivnímu prostředí nebo pokladně.")
        if self.environment == "production" and self.register is None:
            raise OperationConflict("Bez aktivní produkční identity nelze uložit platbu.")
        base = ReceiptLink.from_saved(receipt) if receipt.version_id is not None else None
        data = receipt.get_data_dict()
        fingerprint = request.fingerprint(data)
        with transaction(self.db_path, environment=self.environment) as db:
            result = replay_payment(db, request.operation_key, fingerprint, base)
            if result is None:
                link = base
                if base is not None:
                    row = current_receipt(db, base)
                    if request.original_payment_id is not None or any(
                        row[column] != data[code] for code, column in RECEIPT_COLUMNS.items()
                    ):
                        link = None
                if link is None:
                    link = self._write_receipt(db, receipt)
                result = record_movement(db, request, link, fingerprint, receipt.version_id)
        self._apply_link(receipt, result.payment.receipt)
        return result

    def recover_payment(self, receipt: Receipt, request: PaymentRequest) -> RecordedPayment | None:
        """Po nejistém výsledku ověří stejný úkon bez nového zápisu."""
        base = ReceiptLink.from_saved(receipt) if receipt.version_id is not None else None
        fingerprint = request.fingerprint(receipt.get_data_dict())
        with closing(self._connect()) as db:
            result = replay_payment(db, request.operation_key, fingerprint, base)
        if result is not None:
            self._apply_link(receipt, result.payment.receipt)
        return result

    def save_receipt(self, receipt: Receipt) -> bool:
        """Uloží doklad bez vzniku platby a zveřejní číslo až po potvrzení zápisu."""
        try:
            with transaction(self.db_path, environment=self.environment) as db:
                if receipt.case_id is not None and db.execute(
                    "SELECT 1 FROM payments WHERE case_id = ?", (str(receipt.case_id),)
                ).fetchone():
                    row = current_receipt(db, ReceiptLink.from_saved(receipt))
                    data = receipt.get_data_dict()
                    if any(
                        row[column] != data[code]
                        for code, column in RECEIPT_COLUMNS.items()
                        if code not in ("customerName", "customerAddress", "documentId", "note", "paymentDate")
                    ):
                        raise OperationConflict(
                            "Po inkasu nelze změnit vyúčtování pouhým uložením. "
                            "Při vracení peněz použijte „Vrátit platbu“."
                        )
                link = self._write_receipt(db, receipt)
        except OperationConflict as error:
            messagebox.showerror("Konflikt při uložení", str(error))
            return False
        except (sqlite3.Error, OSError, OverflowError, ValueError) as error:
            messagebox.showerror(
                "Chyba",
                f"Doklad se nepodařilo uložit: {error}\n"
                "Po odstranění chyby zopakujte uložení. "
                "Pokud host již zaplatil, nevybírejte peníze znovu.",
            )
            return False

        self._apply_link(receipt, link)
        messagebox.showinfo("Info", "Data byla úspěšně uložena")
        return True
    
    def create_backup(self):
        """Creates a backup copy of the primary data file in the backup folder"""
        
        try:
            # Create timestamp in format YYYYMMDD_HH24MISS
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Create backup filename
            backup_filename = f"uctenky_zaloha{timestamp}"
            
            # Get the file extension from original file
            _, file_ext = os.path.splitext(self.db_path)
            backup_path = os.path.join(self.config.backup_folder, backup_filename + file_ext)
            
            # Ensure backup directory exists
            os.makedirs(self.config.backup_folder, exist_ok=True)
            
            # Copy the file
            shutil.copy2(self.db_path, backup_path)
            
            #messagebox.showinfo("Záloha", f"Záloha byla vytvořena: {backup_filename}{file_ext}")
            return True
        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se vytvořit zálohu: {e}")
            return False
        
    def create_export(self):
        """Exports current database data into ODS spreadsheet in export folder."""
        return self.export_database_into_spreadsheet()

    def export_database_into_spreadsheet(self):
        """
        Exports all current rows from table receipts into ODS spreadsheet.
        - template: ./template/uctenkyTemplate.ods
        - output: <export_folder>/uctenky.ods
        - first 4 rows are preserved unchanged
        - data rows start at row 5
        - mapping is based on row-1 template column names in curly braces, case-insensitive
        """
        try:
            template_path = "./template/uctenkyTemplate.ods"
            export_path = os.path.join(self.config.export_folder, "uctenky.ods")
            os.makedirs(self.config.export_folder, exist_ok=True)

            doc = load(template_path)
            tables_in_doc = doc.getElementsByType(table.Table)
            if not tables_in_doc:
                raise ValueError("Sablona neobsahuje zadny list")

            sheet = tables_in_doc[0]
            rows = sheet.getElementsByType(table.TableRow)
            if not rows:
                raise ValueError("Sablona neobsahuje zadne radky")

            # Mapping source is row 1 of template (index 0)
            template_headers = self._expand_row_headers(rows[0])
            normalized_headers = [self._normalize_template_column_name(header) for header in template_headers]

            with closing(self._connect()) as connection:
                cursor = connection.execute(
                    "SELECT * FROM receipts WHERE current_flag = 1 ORDER BY CAST(receipt_nr AS INTEGER), receipt_nr"
                )
                db_rows = cursor.fetchall()

            # Keep template rows 1-4 unchanged, remove row 5 and following
            for row_to_remove in list(sheet.getElementsByType(table.TableRow))[4:]:
                sheet.removeChild(row_to_remove)

            # Insert mapped data from database into rows 5+
            for db_row in db_rows:
                row_dict = {str(key).lower(): db_row[key] for key in db_row.keys()}
                new_row = table.TableRow()

                for header_name in normalized_headers:
                    if not header_name:
                        self._append_ods_cell(new_row, "")
                        continue
                    value = row_dict.get(header_name, "")
                    if header_name == "account_transfer_flag":
                        flag = self._coerce_value_for_field(header_name, value)
                        value = Receipt.format_account_transfer_flag(int(flag))
                    self._append_ods_cell(new_row, value)

                sheet.appendChild(new_row)

            doc.save(export_path)
            return True
        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodarilo se vytvorit export tabulky: {e}")
            return False
        
            
        
    def list_receipts(self):
        """Lists all current receipt numbers from the SQLite database"""
        try:
            with closing(self._connect()) as connection:
                cursor = connection.execute(
                    "SELECT receipt_nr FROM receipts WHERE current_flag = 1 ORDER BY CAST(receipt_nr AS INTEGER) ASC"
                )
                rows = cursor.fetchall()

            if not rows:
                messagebox.showinfo("Info", "Dokument neobsahuje žádné záznamy")
                return []

            receipts = [str(row["receipt_nr"]) for row in rows]
            return receipts
            
        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se načíst záznamy: {e}")
            return []