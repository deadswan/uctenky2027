# 1. SQLite Persistence Architecture

## 1.1 Requirement Scope
Replace ODS as primary store with SQLite while preserving current business behavior and caller API expectations of `ReceiptDataManager`.

## 1.2 Minimal-Change Architecture Decision
### Decision
Use a thin persistence mapper inside a new SQLite-backed `ReceiptDataManager` (or a closely named class with same public API), instead of embedding DB metadata into every `ReceiptItem`.

### Why this is preferred
- Preserves existing domain model (`Receipt`, `ReceiptItem`) with minimal edits.
- Avoids broad rewrite in UI/print/PDF logic that already depends on template codes.
- Keeps a clean extension point for later extraction into a standalone DAO layer.

### Scope of mapper
- One mapper definition (dictionary/list) that maps field codes to DB columns and adapters.
- No behavior changes in price calculation logic.

## 1.3 Database Model
Single historized table with technical columns.

### Database location
`.\data\uctenky.db`

### Table Name
`receipts`

### Technical Columns
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `receipt_nr TEXT NOT NULL`
- `current_flag INTEGER NOT NULL CHECK (current_flag IN (0,1)) DEFAULT 1`
- `created_at TEXT NOT NULL DEFAULT (datetime('now'))`

### Business Columns
Business columns are generated from current scalar fields and item-derived fields (`_cnt`, `_dCnt`, `_ttlP`) plus new required fields.

## 1.4 Proposed SQLite DDL (Deliverable)
```sql
PRAGMA foreign_keys = OFF;

CREATE TABLE receipts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  receipt_nr TEXT NOT NULL,
  current_flag INTEGER NOT NULL CHECK (current_flag IN (0,1)) DEFAULT 1,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  customer_name TEXT,
  customer_address TEXT,
  document_id TEXT,
  payment_date TEXT,
  note TEXT,
  ch3n_cnt INTEGER DEFAULT 0,
  ch3n_d_cnt INTEGER DEFAULT 0,
  ch3n_ttl_p INTEGER DEFAULT 0,
  ch2n_cnt INTEGER DEFAULT 0,
  ch2n_d_cnt INTEGER DEFAULT 0,
  ch2n_ttl_p INTEGER DEFAULT 0,
  linn_cnt INTEGER DEFAULT 0,
  linn_d_cnt INTEGER DEFAULT 0,
  linn_ttl_p INTEGER DEFAULT 0,
  e_p15_cnt INTEGER DEFAULT 0,
  e_p15_d_cnt INTEGER DEFAULT 0,
  e_p15_ttl_p INTEGER DEFAULT 0,
  e_p6_cnt INTEGER DEFAULT 0,
  e_p6_d_cnt INTEGER DEFAULT 0,
  e_p6_ttl_p INTEGER DEFAULT 0,
  c_p15_cnt INTEGER DEFAULT 0,
  c_p15_d_cnt INTEGER DEFAULT 0,
  c_p15_ttl_p INTEGER DEFAULT 0,
  c_p6_cnt INTEGER DEFAULT 0,
  c_p6_d_cnt INTEGER DEFAULT 0,
  c_p6_ttl_p INTEGER DEFAULT 0,
  c_p5_cnt INTEGER DEFAULT 0,
  c_p5_d_cnt INTEGER DEFAULT 0,
  c_p5_ttl_p INTEGER DEFAULT 0,
  tent_cnt INTEGER DEFAULT 0,
  tent_d_cnt INTEGER DEFAULT 0,
  tent_ttl_p INTEGER DEFAULT 0,
  cpr_cnt INTEGER DEFAULT 0,
  cpr_d_cnt INTEGER DEFAULT 0,
  cpr_ttl_p INTEGER DEFAULT 0,
  cvn_cnt INTEGER DEFAULT 0,
  cvn_d_cnt INTEGER DEFAULT 0,
  cvn_ttl_p INTEGER DEFAULT 0,
  e_o_cnt INTEGER DEFAULT 0,
  e_o_d_cnt INTEGER DEFAULT 0,
  e_o_ttl_p INTEGER DEFAULT 0,
  dog_cnt INTEGER DEFAULT 0,
  dog_d_cnt INTEGER DEFAULT 0,
  dog_ttl_p INTEGER DEFAULT 0,
  car_pk_cnt INTEGER DEFAULT 0,
  car_pk_d_cnt INTEGER DEFAULT 0,
  car_pk_ttl_p INTEGER DEFAULT 0,
  car_cp_cnt INTEGER DEFAULT 0,
  car_cp_d_cnt INTEGER DEFAULT 0,
  car_cp_ttl_p INTEGER DEFAULT 0,
  bike_cp_cnt INTEGER DEFAULT 0,
  bike_cp_d_cnt INTEGER DEFAULT 0,
  bike_cp_ttl_p INTEGER DEFAULT 0,
  bike_pk_cnt INTEGER DEFAULT 0,
  bike_pk_d_cnt INTEGER DEFAULT 0,
  bike_pk_ttl_p INTEGER DEFAULT 0,
  bus_pk_cnt INTEGER DEFAULT 0,
  bus_pk_d_cnt INTEGER DEFAULT 0,
  bus_pk_ttl_p INTEGER DEFAULT 0,
  cpr_pk_cnt INTEGER DEFAULT 0,
  cpr_pk_d_cnt INTEGER DEFAULT 0,
  cpr_pk_ttl_p INTEGER DEFAULT 0,
  trail_cnt INTEGER DEFAULT 0,
  trail_d_cnt INTEGER DEFAULT 0,
  trail_ttl_p INTEGER DEFAULT 0,
  m_fee_cnt INTEGER DEFAULT 0,
  m_fee_d_cnt INTEGER DEFAULT 0,
  m_fee_ttl_p INTEGER DEFAULT 0,
  fee_free_persons_cnt INTEGER DEFAULT 0,
  fee_free_persons_d_cnt INTEGER DEFAULT 0,
  fee_free_persons_ttl_p INTEGER DEFAULT 0,
  receipt_ttl_p INTEGER DEFAULT 0,
  aux_item_text TEXT,
  aux_item_amount INTEGER DEFAULT 0,
  deposit_invoice_number TEXT,
  deposit_amount INTEGER DEFAULT 0,
  balance_due INTEGER DEFAULT 0
);
 

CREATE INDEX IF NOT EXISTS idx_receipts_current_receipt_nr
  ON receipts(receipt_nr, current_flag);

CREATE INDEX IF NOT EXISTS idx_receipts_created_at
  ON receipts(created_at);

CREATE INDEX IF NOT EXISTS idx_receipts_current_only
  ON receipts(current_flag);

CREATE UNIQUE INDEX IF NOT EXISTS idx_receipts_unique_current
  ON receipts(receipt_nr)
  WHERE current_flag = 1;
```

## 1.5 Historization Behavior
### Save new receipt
- Insert one row with `current_flag = 1`.

### Update existing receipt
- Transaction:
  1. `UPDATE receipts SET current_flag = 0 WHERE receipt_nr = ? AND current_flag = 1`
  2. `INSERT ... current_flag = 1`
- Commit atomically to avoid two current versions.

### Load receipt
- Query current version only:
  - `SELECT * FROM receipts WHERE receipt_nr = ? AND current_flag = 1`

### Next receipt number
- Use max numeric receipt number among current rows:
  - `SELECT COALESCE(MAX(CAST(receipt_nr AS INTEGER)), 0) + 1 FROM receipts WHERE current_flag = 1`

## 1.6 `ReceiptDataManager` Compatibility Plan
Keep method signatures and behavior surface:
- `get_next_receipt_number()`
- `load_receipt(receipt, receipt_nr)`
- `save_receipt(receipt)`
- `create_backup()`
- `create_export()`
- `list_receipts()`

Only internal persistence logic changes from ODS APIs to SQLite (`sqlite3`).

## 1.7 Export to ODS from Template
### New behavior
`create_export()` no longer copies primary data file.

### Proposed flow
1. Open ODS template (`uctenkyTemplate.ods`).
2. Query all current rows from SQLite (`current_flag=1`).
3. Fill header row with canonical field codes.
4. Write one row per current receipt.
5. Save generated file into export folder with timestamped name.

### Why this is low risk
- Existing user-visible export contract remains ODS file output.
- Source of truth moves to SQLite without changing export destination format.

## 1.8 Config Additions (Design)
Add config keys (no implementation in this phase):
- `mainDbFile` (example: `./data/uctenky.sqlite`)
- `odsExportTemplate` (example: `./template/uctenkyTemplate.ods`)

Keep existing keys for backward-compatible startup and transition period.

## 1.9 Open Type Decisions
- Currency and totals remain integer CZK to align with existing code and printing.
- Dates remain text in current UI format for compatibility.
- Consider future ISO timestamp normalization as separate refactor.
