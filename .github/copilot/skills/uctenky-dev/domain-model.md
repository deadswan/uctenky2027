# uctenky Domain Model Reference

## Config (`config.json`)

| JSON key | `Config` attribute | Type | Example value |
|----------|--------------------|------|---------------|
| `mainDataFile` | `main_data_file` | str | `./data/uctenky.ods` |
| `mainDbFile` | `main_db_file` | str (optional) | `./data/uctenky.db` — SQLite database path; defaults to `./data/uctenky.db` if absent |
| `backupFolder` | `backup_folder` | str | `./data/zalohy` |
| `exportFolder` | `export_folder` | str | `./export` |
| `pdfTemplateLocation` | `pdf_template_location` | str | `./template/receiptTemplate.html` |
| `pdfOutputFolderSingleDocs` | `pdf_output_folder_single_docs` | str | `./export/pdf/jednotlive` |
| `pdfOutputFolderWeeklyBundles` | `pdf_output_folder_weekly_bundles` | str | `./export/pdf/tydenny` |
| `archivePdfPath` | `archive_pdf_path` | str | `./export/pdf_pro_tisk` |
| `exportPasswordHash` | `export_password_hash` | str (SHA-256 hex) | `6460358a...` |

`Config.get(key, default)` maps JSON camelCase names to snake_case attributes via `getattr`.

---

## Persistence Architecture

**Primary store: SQLite** (`config.main_db_file`, default `./data/uctenky.db`)

- Table: `receipts` — one row per receipt version
- `current_flag INTEGER` (1 = live, 0 = historical) — historized write: old current row set to 0, new snapshot inserted
- `receipt_nr TEXT` — primary business key
- `created_at TEXT` — ISO datetime, set by `datetime('now')` on insert
- Unique partial index: `idx_receipts_unique_current ON receipts(receipt_nr) WHERE current_flag = 1`
- Schema auto-migrated on startup via `_ensure_schema()`; item columns added with `ALTER TABLE ... ADD COLUMN` as needed
- `documentId` stored as `TEXT` in SQLite (never cast to int)

**ODS file** (`config.main_data_file`) — retained for backward compatibility and export only; not used for live read/write

---

## Receipt Scalar Fields

| Attribute | `ScalarString`/`ScalarInt` | Template code | Notes |
|-----------|---------------------------|---------------|-------|
| `receipt_nr` | `ScalarString` | `receiptNr` | Auto-incremented integer stored as string |
| `customer_name` | `ScalarString` | `customerName` | Required |
| `document_id` | `ScalarString` | `documentId` | Required; always string (passport/ID) |
| `customer_address` | `ScalarString` | `customerAddress` | Required |
| `payment_date` | `ScalarString` | `paymentDate` | Required; format `dd.mm.yyyy HH:MM:SS` |
| `note` | `ScalarString` | `note` | Optional |
| `total_price` | `ScalarInt` | `receiptTtlP` | Computed; `.get_value()` / `.set_value()` |
| `aux_item_text` | `ScalarString` | `auxItemText` | Free-text auxiliary line item description |
| `aux_item_amount` | `ScalarInt` | `auxItemAmount` | Amount for auxiliary item; included in `calculate_total_price()` |
| `deposit_invoice_number` | `ScalarString` | `depositInvoiceNumber` | Advance payment invoice reference number |
| `deposit_amount` | `ScalarInt` | `depositAmount` | Advance/deposit already paid |
| `balance_due` | `ScalarInt` | `balanceDue` | Computed: `max(0, total_price − deposit_amount)`; set by `calculate_balance_due()` |

`backup_customer_name` (plain `str`) is set from SQLite `customer_name` during load — used as fallback if `customer_name.value` is empty after load.

---

## Line Item Catalogue

All items: `ReceiptItem(label, price_label, unit_price_czk, template_code, receipt_label)`

| Receipt attribute | Class | Template code | Unit price CZK | Pricing rule |
|-------------------|-------|---------------|----------------|--------------|
| `challet_3plus_nights` | `ReceiptItem` | `ch3n` | 850 | `price × count × day_count` |
| `challet_1_2_nights` | `ReceiptItem` | `ch2n` | 1000 | `price × count × day_count` |
| `bed_linen` | `ReceiptItemLinen` | `linn` | 100 | `price × count` |
| `extra_person_15plus` | `ReceiptItem` | `eP15` | 150 | `price × count × day_count` |
| `extra_person_6_14` | `ReceiptItem` | `eP6` | 100 | `price × count × day_count` |
| `camping_person_15plus` | `ReceiptItem` | `cP15` | 100 | `price × count × day_count` |
| `camping_person_6_14` | `ReceiptItem` | `cP6` | 70 | `price × count × day_count` |
| `camping_person_5` | `ReceiptItem` | `cP5` | 0 | `price × count × day_count` (free) |
| `camping_tent` | `ReceiptItem` | `tent` | 90 | `price × count × day_count` |
| `camping_caravan` | `ReceiptItem` | `cpr` | 200 | `price × count × day_count` |
| `camping_trailer` | `ReceiptItem` | `cvn` | 100 | `price × count × day_count` |
| `camping_electric_hookup` | `ReceiptItem` | `eO` | 150 | `price × count × day_count` |
| `camping_dog` | `ReceiptItem` | `dog` | 80 | `price × count × day_count` |
| `parking_car_parking_lot` | `ReceiptItem` | `carPk` | 50 | `price × count × day_count` |
| `parking_car_camping` | `ReceiptItem` | `carCp` | 100 | `price × count × day_count` |
| `parking_bike_camping` | `ReceiptItem` | `bikeCp` | 70 | `price × count × day_count` |
| `parking_bike_parking_lot` | `ReceiptItem` | `bikePk` | 20 | `price × count × day_count` |
| `parking_bus` | `ReceiptItem` | `busPk` | 150 | `price × count × day_count` |
| `parking_caravan` | `ReceiptItem` | `cprPk` | 100 | `price × count × day_count` |
| `parking_trailer` | `ReceiptItem` | `trail` | 100 | `price × count × day_count` |
| `municipal_fee` | `ReceiptItem` | `mFee` | 17 | `price × count × day_count` |
| `fee_free_persons` | `ReceiptItem` | `feeFreePersons` | 0 | `price × count × day_count` (free) |

DB columns per item: `<template_code>_cnt` (count), `<template_code>_dCnt` (day_count), `<template_code>_ttlP` (total_price). Column names are snake_case-normalized (e.g. `ch3n_cnt`, `ch3n_d_cnt`, `ch3n_ttl_p`).

---

## Pricing Rules

### `ReceiptItem.calculate_price()` (standard)
```python
self.receipt_count = self.count * self.day_count
self.total_price.set(self.price * self.receipt_count)
```

### `ReceiptItemLinen.calculate_price()` (linen override)
```python
self.receipt_count = self.count
self.total_price.set(self.price * self.receipt_count)
```

> Note: `ReceiptItemChallet` exists in `lib/` but challet items (`ch3n`, `ch2n`) are instantiated as base `ReceiptItem` — they use the standard `price × count × day_count` formula.

### `Receipt.calculate_total_price()`
Sums `total_price.get()` for all items **except** `fee_free_persons` and `camping_person_5`,
then adds `aux_item_amount.get_value()`.
Both excluded items have unit_price = 0, but they are structurally excluded from the sum expression.
After computing the total, calls `calculate_balance_due()` automatically.
Result stored in `receipt.total_price` (`ScalarInt`), accessed via `.get_value()`.

### `Receipt.calculate_balance_due()`
```python
self.balance_due.set_value(max(0, int(total_price) - int(deposit_amount)))
```
Called automatically at the end of `calculate_total_price()`.

---

## `Receipt.erase()` Post-conditions
- `customer_name.value`, `customer_address.value`, `document_id.value`, `note.value` → `""`
- `aux_item_text.value`, `deposit_invoice_number.value` → `""`
- `backup_customer_name` → `""`
- `receipt_nr.value` → `"0"`
- `payment_date.value` → `datetime.now().strftime("%d.%m.%Y %H:%M:%S")`
- `aux_item_amount`, `deposit_amount`, `balance_due` → `set_value(0)`
- All item `.count` and `.day_count` → `0`
- `calculate_items_price()` and `calculate_total_price()` called → all `total_price` IntVars = 0
- `total_price.set_value(0)` and `balance_due.set_value(0)` called explicitly after recalculation

---

## `Receipt.get_data_dict()` (used for PDF template and DB save)
Returns dict with keys: `receiptNr`, `customerName`, `customerAddress`, `note`, `documentId`, `paymentDate`, `receiptTtlP`, `auxItemText`, `auxItemAmount`, `depositInvoiceNumber`, `depositAmount`, `balanceDue`, plus for every `ReceiptItem` attribute: `<template_code>_cnt`, `<template_code>_dCnt`, `<template_code>_ttlP`.

## `Receipt.refresh_receipt_counts()`
Recomputes per-item `receipt_count` (needed for archive rendering) without modifying persisted `total_price` values. Called by `load_receipt()` after populating fields from SQLite.
```python
for item in self:
    persisted_total = item.total_price.get()
    item.calculate_price()
    item.total_price.set(persisted_total)
```

---

## `Receipt.__iter__()` Order
Iterates 21 items in this fixed order (excludes `camping_person_5`… wait, it IS included):
challet_3plus_nights → challet_1_2_nights → bed_linen → extra_person_15plus → extra_person_6_14 → camping_person_15plus → camping_person_6_14 → camping_tent → camping_caravan → camping_trailer → camping_electric_hookup → camping_dog → parking_car_parking_lot → parking_car_camping → parking_bike_camping → parking_bike_parking_lot → parking_bus → parking_caravan → parking_trailer → municipal_fee → fee_free_persons

`camping_person_5` is **not** in `__iter__` — it never appears in printed/archived output.

---

## `ReceiptDataManager` Method Contracts

`ReceiptDataManager.__init__` resolves `db_path`, ensures the DB directory exists, and calls `_ensure_schema()`. If schema creation fails, the error is swallowed silently (constructor must not crash UI startup).

### `get_next_receipt_number() → int`
- Queries SQLite: `SELECT COALESCE(MAX(CAST(receipt_nr AS INTEGER)), 0) + 1 FROM receipts WHERE current_flag = 1`
- Returns the integer result; returns `1` on empty table or any exception (shows messagebox)

### `load_receipt(receipt, receipt_nr, show_not_found_error=True) → bool`
- Queries SQLite: `SELECT * FROM receipts WHERE receipt_nr = ? AND current_flag = 1 ORDER BY id DESC LIMIT 1`
- Populates scalar fields by template code; item fields via `receipt.set_field_value(code, int)`
- `documentId` loaded as string (never cast to int)
- `backup_customer_name` set from `customer_name` column value
- Calls `receipt.refresh_receipt_counts()` after all fields are loaded
- Calls `receipt.calculate_balance_due()` to keep derived fields consistent
- Returns `True` on success; `False` on not found or exception (shows messagebox if `show_not_found_error=True`)

### `save_receipt(receipt) → bool`
- Historized write: marks existing current row inactive (`current_flag = 0`), then inserts new snapshot (`current_flag = 1, created_at = datetime('now')`)
- `documentId` coerced to `str`; numeric fields coerced to `int`; text fields to `str`
- Only columns present in `_available_columns()` are written (schema-safe)
- Shows `messagebox.showinfo` on success; `messagebox.showerror` on exception
- Returns `True` on success; `False` on exception

### `create_backup() → bool`
- Copies `main_db_file` (SQLite `.db`) to `backup_folder/uctenky_zaloha{YYYYMMDD_HHMMSS}.db`
- Creates `backup_folder` with `os.makedirs(exist_ok=True)` if missing
- Returns `True` on success; `False` on exception (shows messagebox)

### `create_export() → bool`
- Delegates to `export_database_into_spreadsheet()`
- Exports all `current_flag = 1` rows from SQLite to an ODS spreadsheet in `export_folder`
- Returns `True` on success; `False` on exception

---

## Password Authentication (UC-09, UC-10)
```python
import hashlib
hash = hashlib.sha256(password.encode()).hexdigest()
# Compare to config.export_password_hash
```
- Empty password → abort before hash comparison (messagebox error, return)
- Wrong hash → messagebox error, return (no action taken)
- Correct hash → proceed with export/archive

---

## Archive Text Format (`Receipt.get_archive_text()`)
80-char wide, Courier monospace. Structure per receipt:
1. `get_archive_receipt_header()`: separator line, title centred, receipt nr + date, campground info, separator
2. Column header row: `Účtovaná položka`, `Počet`, `Počet nocí`, `Cena`, `Částka`
3. One line per item where `item.receipt_count != 0`: `receipt_label.ljust(41)` + count rjust(8) + day_count rjust(12) + price rjust(9) + total_price rjust(8)
4. Separator + total line + "Nejsme plátci DPH" centred + separator

---

## PDF Receipt Output (`form2.py::render_pdf_image`)
- Template: `config.pdf_template_location` (Jinja2 HTML)
- Output filename: `doklad_{receipt_nr.zfill(5)}_{YYYYMMDD_HHMMSS}.pdf`
- Output folder: `config.pdf_output_folder_single_docs`
- Conversion: `xhtml2pdf` in-process via `lib/ReceiptPdfRenderer.py`
- Opened with `os.startfile` after generation

---

## Printer (Printer.py)
- `Serial(devfile='COM1', baudrate=9600, bytesize=8, parity='N', stopbits=1, dsrdtr=True, profile="TM-T20II")`
- `charcode("CP1250")` set in `ReceiptPrinterManager.__init__` (after Printer init)
- `print_receipt()` skips items where `receipt_count == 0`
- Ends with `self.p.cut()` then `self.p.close()`
- Returns `True` on success
