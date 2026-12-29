import sqlite3
from contextlib import closing
from odf.opendocument import load
from odf import table, text
from tkinter import messagebox
import shutil
import os
from datetime import datetime

from lib.Receipt import Receipt

class ReceiptDataManager:
    """Handles loading and saving receipt data to/from files"""
    
    def __init__(self, config):
        self.config = config
        self.db_path = self._resolve_db_path()
        self._ensure_db_directory()
        self._ensure_schema()

    def _resolve_db_path(self):
        """Resolve SQLite DB path with backward-compatible fallback."""
        if hasattr(self.config, "main_db_file") and self.config.main_db_file:
            return self.config.main_db_file

        db_path = self.config.get("main_db_file")
        if db_path:
            return db_path

        return "./data/uctenky.db"

    def _ensure_db_directory(self):
        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    def _connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _normalize_column_name(self, field_code):
        """Convert template-like field code to DB snake-style column name."""
        normalized = []
        for char in str(field_code):
            if char.isupper():
                normalized.append("_")
                normalized.append(char.lower())
            else:
                normalized.append(char)
        return "".join(normalized).strip("_").lower()

    def _field_to_column_map(self, receipt):
        scalar_map = {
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
        }

        data_dict = receipt.get_data_dict()
        field_map = {}
        for key in data_dict.keys():
            if key in scalar_map:
                field_map[key] = scalar_map[key]
                continue
            field_map[key] = self._normalize_column_name(key)

        return field_map

    def _available_columns(self, connection):
        cursor = connection.execute("PRAGMA table_info(receipts)")
        return {row["name"] for row in cursor.fetchall()}

    def _ensure_schema(self):
        """Create a minimum schema for Step 1 migration if missing."""
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS receipts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        receipt_nr TEXT NOT NULL,
                        customer_name TEXT,
                        customer_address TEXT,
                        document_id TEXT,
                        payment_date TEXT,
                        note TEXT,
                        receipt_ttlp INTEGER DEFAULT 0,
                        current_flag INTEGER NOT NULL CHECK (current_flag IN (0,1)) DEFAULT 1,
                        created_at TEXT NOT NULL DEFAULT (datetime('now'))
                    )
                    """
                )

                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_receipts_current_receipt_nr ON receipts(receipt_nr, current_flag)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_receipts_created_at ON receipts(created_at)"
                )
                connection.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS idx_receipts_unique_current ON receipts(receipt_nr) WHERE current_flag = 1"
                )

                # Ensure item-level columns exist based on current domain model.
                field_map = self._field_to_column_map(Receipt())
                existing = self._available_columns(connection)
                for field_code, column_name in field_map.items():
                    if column_name in existing:
                        continue

                    if field_code.endswith("_cnt") or field_code.endswith("_dCnt") or field_code.endswith("_ttlP"):
                        connection.execute(f"ALTER TABLE receipts ADD COLUMN {column_name} INTEGER DEFAULT 0")
                    elif field_code in ("auxItemAmount", "depositAmount", "balanceDue", "account_transfer_flag"):
                        connection.execute(f"ALTER TABLE receipts ADD COLUMN {column_name} INTEGER DEFAULT 0")
                    elif field_code in ("auxItemText", "depositInvoiceNumber"):
                        connection.execute(f"ALTER TABLE receipts ADD COLUMN {column_name} TEXT")
                    elif field_code == "receiptNr":
                        # Already created as technical key.
                        continue
                    elif field_code in ("customerName", "customerAddress", "documentId", "paymentDate", "note"):
                        # Already created as scalar columns.
                        continue
                    else:
                        connection.execute(f"ALTER TABLE receipts ADD COLUMN {column_name} TEXT")
        except Exception:
            # Constructor must not crash UI startup; methods display concrete errors later.
            pass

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

    def get_next_receipt_number(self):
        """Finds the next available receipt number from the SQLite database"""
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    "SELECT COALESCE(MAX(CAST(receipt_nr AS INTEGER)), 0) + 1 AS next_nr FROM receipts WHERE current_flag = 1"
                )
                row = cursor.fetchone()
                return int(row["next_nr"]) if row and row["next_nr"] else 1
        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se načíst číslo dokladu: {e}")
            return 1
    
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
                        "SELECT * FROM receipts WHERE receipt_nr = ? AND current_flag = 1",
                        (str(receipt_nr),),
                    ).fetchone()
                else:
                    target_row = connection.execute(
                        "SELECT * FROM receipts WHERE receipt_nr = ? AND id = ?",
                        (str(receipt_nr), version_id),
                    ).fetchone()

            if target_row is None:
                if show_not_found_error:
                    messagebox.showerror(
                        "Chyba",
                        f"Doklad s číslem {receipt_nr} nebyl nalezen"
                        if version_id is None
                        else f"Uložená verze dokladu {receipt_nr} nebyla nalezena.",
                    )
                return False

            field_map = self._field_to_column_map(receipt)
            for field_code, column_name in field_map.items():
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
            receipt.version_id = target_row["id"]
            return True

        except (sqlite3.Error, IndexError, ValueError, OverflowError) as e:
            messagebox.showerror("Chyba", f"Nepodařilo se načíst doklad: {e}")
            return False
    
    def save_receipt(self, receipt: Receipt) -> bool:
        """Nový doklad nesmí přepsat existující, editace musí vycházet z aktuální verze."""
        try:
            data_dict = receipt.get_data_dict()
            field_map = self._field_to_column_map(receipt)
            receipt_nr = str(data_dict.get("receiptNr", "0"))

            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                current = connection.execute(
                    "SELECT id FROM receipts WHERE receipt_nr = ? AND current_flag = 1",
                    (receipt_nr,),
                ).fetchone()
                current_id = current["id"] if current is not None else None
                if current_id != receipt.version_id:
                    connection.rollback()
                    message = (
                        f"Číslo dokladu {receipt_nr} již existuje. Založte nový doklad."
                        if receipt.version_id is None
                        else f"Doklad {receipt_nr} se mezitím změnil. Načtěte jej znovu."
                    )
                    messagebox.showerror("Konflikt při uložení", message)
                    return False

                available_columns = self._available_columns(connection)

                payload = {}
                for field_code, column_name in field_map.items():
                    if column_name not in available_columns:
                        continue
                    payload[column_name] = self._coerce_value_for_field(field_code, data_dict.get(field_code))

                # Ensure required key is always present.
                payload["receipt_nr"] = receipt_nr

                if current_id is not None:
                    connection.execute(
                        "UPDATE receipts SET current_flag = 0 WHERE id = ?",
                        (current_id,),
                    )

                insert_columns = ["receipt_nr"]
                insert_values = [receipt_nr]
                for column_name, value in payload.items():
                    if column_name == "receipt_nr":
                        continue
                    insert_columns.append(column_name)
                    insert_values.append(value)

                placeholders = ", ".join(["?"] * len(insert_columns))
                columns_sql = ", ".join(insert_columns + ["current_flag", "created_at"])
                values_sql = placeholders + ", 1, datetime('now')"

                inserted = connection.execute(
                    f"INSERT INTO receipts ({columns_sql}) VALUES ({values_sql})",
                    tuple(insert_values),
                )
                new_id = inserted.lastrowid
                if inserted.rowcount != 1 or new_id is None:
                    raise sqlite3.IntegrityError("Nová verze dokladu nebyla zapsána.")

        except (sqlite3.Error, OSError, OverflowError, ValueError) as error:
            messagebox.showerror(
                "Chyba",
                f"Doklad se nepodařilo uložit: {error}\n"
                "Po odstranění chyby zopakujte uložení. "
                "Pokud host již zaplatil, nevybírejte peníze znovu.",
            )
            return False

        receipt.version_id = new_id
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