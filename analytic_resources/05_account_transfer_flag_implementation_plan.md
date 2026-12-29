# 5. Account Transfer Flag Implementation Plan

## 5.1 Requirement Summary
Add a new 0/1 flag indicating that the receipt was paid by account transfer (QR payment).

Required functional coverage:
- SQLite: add column `account_transfer_flag`
- ODS export: write `ano` for `1`, otherwise `ne`, into header column `account_transfer_flag`
- Save/load: extend `ReceiptDataManager`
- UI: add checkbox `QR platba` into `self.total_price_row`, left of `Celkem Kč`
- PDF outputs: expose translated value `ano` / `ne`

## 5.2 Current Architecture Findings
The existing implementation already has a low-risk extension pattern for new scalar receipt data:

- `lib/Receipt.py` owns scalar receipt fields and exposes them through `get_data_dict()`.
- `lib/ReceiptDataManager.py` maps receipt fields to SQLite columns, performs historized save/load, and regenerates the ODS export.
- `form2.py` builds the total summary row directly; this UI slice is not delegated to `ReceiptUIRenderer`.
- `form2.py::get_receipt_dictionary()` prepares the template context for the single-receipt ODT/PDF export.
- `archiver.py` does not build a template context. It loads persisted `Receipt` objects and renders archive text through `Receipt.get_archive_text()`.

This means the change should be implemented as one new scalar field in `Receipt`, with narrow follow-up changes in persistence, UI binding, ODS export formatting, and both PDF output paths.

## 5.3 Recommended Implementation Order
The requested document lists the change by functional area, starting with the database. For implementation, a slightly different order is lower risk:

1. Extend the domain model and canonical field mapping.
2. Add the SQLite migration and schema bootstrap handling.
3. Extend save/load behavior in `ReceiptDataManager`.
4. Add the UI checkbox and form synchronization.
5. Add output translation for ODS and both PDF paths.
6. Run roundtrip and export verification.

Reason for this order:
- The new flag is conceptually a receipt scalar field, so defining it once in `Receipt` gives one source of truth for the rest of the application.
- `ReceiptDataManager` already derives most schema/export behavior from receipt field definitions, so the domain change should exist before persistence logic is extended.
- UI and export changes become mechanical once the field is already loadable and savable.

For requirement traceability, the detailed steps below are still grouped by functional area.

## 5.4 Design Decisions

### 5.4.1 Domain Representation
Represent the new flag in `Receipt` as a scalar integer field:

- Attribute name: `account_transfer_flag`
- Wrapper type: `ScalarInt`
- Stored values: `0` or `1`
- Default value: `0`

Recommended template/data key inside `Receipt.get_data_dict()`:
- `account_transfer_flag`

Rationale:
- Keeps the field aligned with the requested external names for SQLite, ODS, and the PDF template placeholder `${account_transfer_flag}`.
- Avoids adding a special translation layer only to convert a camelCase internal key into the required snake_case external key.
- Fits the existing `ScalarInt` pattern without introducing any new Tkinter dependency into the domain model.

### 5.4.2 Translation Policy
The persisted value remains numeric (`0` or `1`). Translation to `ano` / `ne` should happen only at export/render boundaries.

Recommended helper policy:
- `1` -> `ano`
- all other values, including `None` -> `ne`

This preserves simple persistence semantics and satisfies the backward-compatibility rule that missing values behave as `0`.

### 5.4.3 UI Ownership
The checkbox should be implemented directly in `form2.py`, not in `ReceiptUIRenderer.py`.

Rationale:
- The target placement is in `self.total_price_row`, and that row is already assembled directly in `form2.py`.
- Changing `ReceiptUIRenderer.py` would expand scope without reducing duplication.

### 5.4.4 PDF Interpretation
There are two different PDF output paths:

- Single receipt PDF: ODT template rendered from `get_receipt_dictionary()`
- Archive PDF: plain text rendered from `Receipt.get_archive_text()` and written by `archiver.py`

Therefore the requirement "in both PDF exports" should be implemented in two different ways:

- Single receipt PDF: inject key `account_transfer_flag` with value `ano` / `ne`
- Archive PDF: add a textual output line with translated value inside `Receipt.get_archive_text()`

The `${account_transfer_flag}` placeholder applies only to the ODT-template-based PDF export.

## 5.5 Detailed Implementation Steps

### 5.5.1 SQLite Database
Goal: extend the `receipts` table with a persisted numeric flag.

Implementation steps:
1. Add a migration script that executes:

```sql
ALTER TABLE receipts
ADD COLUMN account_transfer_flag INTEGER DEFAULT 0 CHECK (account_transfer_flag IN (0, 1));
```

2. Store the script in a dedicated migration location. Recommended file:
   `analytic_resources/sql/01_add_account_transfer_flag.sql`

3. Extend `ReceiptDataManager._ensure_schema()` so fresh databases also get the column automatically.

4. Treat missing legacy values as `0` during load and export.

Notes:
- SQLite cannot add a named `number(1)` type in a strict Oracle-style sense; the equivalent in this codebase is `INTEGER` with `CHECK (value IN (0,1))`.
- This is consistent with the existing use of `INTEGER` and `CHECK` for `current_flag`.

### 5.5.2 Saving and Loading Data
Goal: roundtrip the new flag through `ReceiptDataManager` without changing public method signatures.

Files:
- `lib/Receipt.py`
- `lib/ReceiptDataManager.py`

Implementation steps in `lib/Receipt.py`:
1. Add `self.account_transfer_flag = ScalarInt("account_transfer_flag")` in scalar initialization.
2. Initialize it to `0` in `__init__()`.
3. Reset it to `0` in `erase()`.
4. Add `"account_transfer_flag": self.account_transfer_flag.get_value()` to `get_data_dict()`.

Implementation steps in `lib/ReceiptDataManager.py`:
1. Extend `_field_to_column_map()` to include the new scalar field explicitly, even though the normalized name would match.
2. Extend `_ensure_schema()` so `account_transfer_flag` is created as an integer defaulting to `0`.
3. Extend `_coerce_value_for_field()` so `None`, invalid values, or legacy rows resolve to `0` for this field.
4. Extend `load_receipt()` with a dedicated assignment branch:
   `receipt.account_transfer_flag.set_value(int(value))`
5. No public API changes are needed in `save_receipt()` because it already builds the insert payload from `get_data_dict()` and the field map.

Backward compatibility behavior:
- old rows without the column in historical backups -> treated as `0`
- rows with `NULL` in the new column -> treated as `0`

### 5.5.3 Frontend Application
Goal: allow the operator to view and edit the flag through a checkbox.

File:
- `form2.py`

Implementation steps:
1. Add a Tk `IntVar` for the checkbox state, for example `self.account_transfer_flag_var`.
2. In `self.total_price_row`, add a label `QR platba` and a `ttk.Checkbutton` before the existing `Celkem Kč` label.
3. Keep the layout change local to `self.total_price_row`; do not refactor the rest of the form.
4. In `sync_form_to_receipt()`, copy the checkbox state into `self.current_receipt.account_transfer_flag`.
5. In the form reload/update path, set the checkbox state from the loaded receipt.
6. In receipt reset/new-receipt flow, reset the checkbox to `0`.

Behavior note:
- This flag does not affect total calculation, so no change is needed in `refresh_total_and_balance()`.

### 5.5.4 ODS Export
Goal: write the translated value into ODS column header `account_transfer_flag`.

File:
- `lib/ReceiptDataManager.py`

Implementation steps:
1. Keep the database row value numeric.
2. In `export_database_into_spreadsheet()`, detect when the normalized header is `account_transfer_flag`.
3. For that header only, write:
   - `ano` when DB value is `1`
   - `ne` for `0`, `NULL`, or any unexpected value
4. Leave the existing generic row-to-header mapping untouched for all other columns.

Rationale:
- This is the smallest change because the ODS export currently reads directly from DB column names.
- Adding translation only at the export boundary avoids contaminating persistence logic with presentation strings.

### 5.5.5 Single-Receipt PDF Export
Goal: expose `${account_transfer_flag}` in the ODT template as `ano` / `ne`.

File:
- `form2.py`

Implementation steps:
1. Extend `get_receipt_dictionary()` with key `account_transfer_flag`.
2. Set its value using the shared translation policy:
   - `ano` when `self.current_receipt.account_transfer_flag.get_value() == 1`
   - otherwise `ne`
3. Keep the existing numeric value out of the PDF template context unless there is a separate explicit requirement for it.

Template impact:
- The ODT template must contain placeholder `${account_transfer_flag}`.

### 5.5.6 Archive PDF Export
Goal: render the same information into the archival PDF output.

Files:
- `lib/Receipt.py`
- `archiver.py`

Implementation steps:
1. Add a new line into `Receipt.get_archive_text()` that prints the translated flag value.
2. Keep `archiver.py` unchanged unless formatting issues require line-wrap adjustments.
3. Use `Receipt` as the single formatting authority so archiver continues to act only as a batch orchestrator.

Recommended text label:
- `QR platba:` followed by `ano` or `ne`

Placement recommendation:
- Near the final payment summary, after the total and before the footer, so the information is visible but does not disrupt item rows.

## 5.6 File-Level Change List
Expected code changes are limited to these files:

- `lib/Receipt.py`
- `lib/ReceiptDataManager.py`
- `form2.py`
- optional template file for single-receipt ODT/PDF placeholder
- optional SQL migration file

No change is recommended in:

- `lib/ReceiptUIRenderer.py`
- `archiver.py` UI flow
- `lib/ReceiptValidator.py`

Reason:
- Checkbox state is already naturally constrained to `0/1` by Tkinter.
- The existing archiver orchestration is already correctly centered around persisted `Receipt` objects.

## 5.7 Verification Plan

### 5.7.1 Persistence Roundtrip
1. Create a new receipt with checkbox unchecked.
2. Save and reload it.
3. Verify `account_transfer_flag == 0`.
4. Repeat with checkbox checked and verify `account_transfer_flag == 1`.

### 5.7.2 Legacy Compatibility
1. Open an older database or a row created before the migration.
2. Load the receipt.
3. Verify the checkbox remains unchecked.
4. Save the same receipt and verify the new current row contains `0` unless the operator changed it.

### 5.7.3 ODS Export
1. Export at least one receipt with flag `1` and one with flag `0`.
2. Verify the spreadsheet column `account_transfer_flag` contains `ano` and `ne` respectively.

### 5.7.4 Single PDF Export
1. Render a single receipt PDF with the flag checked.
2. Verify the `${account_transfer_flag}` placeholder is replaced by `ano`.
3. Repeat with unchecked state and verify `ne`.

### 5.7.5 Archive PDF Export
1. Generate archive PDF for a range containing mixed receipt values.
2. Verify each rendered receipt text contains the correct `QR platba` value.

## 5.8 Risks and Mitigation

### Risk 1: Inconsistent key naming between internal model and PDF template
Mitigation:
- Use `account_transfer_flag` as the canonical external key in `Receipt.get_data_dict()` and `get_receipt_dictionary()`.

### Risk 2: Legacy rows without the new column or with null values
Mitigation:
- Normalize all missing values to `0` in `_coerce_value_for_field()`.

### Risk 3: UI layout regression in `self.total_price_row`
Mitigation:
- Keep the change local to that row and avoid broader layout refactoring.

### Risk 4: Mixing storage value and presentation value
Mitigation:
- Persist only integers.
- Translate to `ano` / `ne` only in ODS and PDF output layers.

## 5.9 Final Recommendation
This change should be implemented as a minimal scalar-field extension, not as a new receipt item or a broader payment subsystem refactor.

That approach is the best fit for the current codebase because:
- it aligns with the existing `Receipt` scalar pattern,
- it keeps `ReceiptDataManager` as the only persistence adapter,
- it limits UI edits to a single row in `form2.py`,
- and it satisfies the new ODS/PDF requirements with translation logic at the output boundary only.