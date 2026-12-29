# 4. Phased Implementation Plan

## 4.1 Execution Order
The plan follows requested change order, because requirement 2 (new fields) must be persisted in the new primary store and exported by the new export pipeline.

## 4.2 Phase 0 - Preparation
- Add architecture notes and mapping definitions.
- Add migration test dataset (few representative receipts).
- Prepare SQL DDL script and review with user.

Exit criteria:
- DDL approved.
- Mapping list approved.

## 4.3 Phase 1 - SQLite Primary Store (Requirement 1)
### Step 1.1
Implement SQLite schema bootstrap and connection handling.
This step is finished.

### Step 1.2
Replace internals of `ReceiptDataManager` methods with SQLite logic while preserving signatures.
This step is finished.

### Step 1.3
Implement historized save transaction (`current_flag` deactivation + insert new current row).
This step is finished.

### Step 1.4
Implement load/list/next-number queries against current rows.

Exit criteria:
- Existing save/load/edit/export buttons still work from UI.
- Re-saving same receipt creates history rows correctly.
This step is finished.

## 4.4 Phase 2 - ODS Export Regeneration from Template (Requirement 1 subpart)
### Step 2.1
Read `uctenkyTemplate.ods` and generate output file from DB current rows.
This step is finished.

### Step 2.2
Map DB row data to template column headers by canonical codes.

Exit criteria:
- Export creates a fresh ODS file from template every run.
- Export no longer depends on copying primary storage file.
This step is finished.

## 4.5 Phase 3 - New Attributes End-to-End (Requirement 2)
### Step 3.1
Domain: add new `Receipt` scalar fields and calculation updates (`balance_due`).
This step is finished.

### Step 3.2
Persistence: add DB columns + mapping + save/load behavior.
This step is finished.

### Step 3.3
UI: add fields, bind events, update total and balance view.
This step is finished.

### Step 3.4
Print/PDF/ODS export: include new template keys and conditional output.
This step is finished.

Exit criteria:
- New fields persist, reload, export, and print correctly when populated.
- Empty optional fields keep prior behavior unchanged.

## 4.6 Verification Strategy
- Unit-level checks:
  - Save/load roundtrip for legacy fields and new fields.
  - Historization semantics for repeated save.
- Scenario checks:
  - New receipt with no deposit.
  - Receipt with deposit and auxiliary item.
  - Re-edit existing receipt and verify previous row becomes non-current.
- Export checks:
  - ODS generated from template with expected columns.
  - PDF placeholders replaced for new keys.

## 4.7 Risks and Mitigation
- Risk: mismatch between old template keys and DB columns.
  - Mitigation: one canonical map and explicit adapter tests.
- Risk: duplicate current rows under concurrent saves.
  - Mitigation: transaction + partial unique index on current row.
- Risk: unintended change in printed totals.
  - Mitigation: preserve `total_price` meaning and add explicit `balance_due` line only when deposit exists.

## 4.8 Rollback Strategy
- Keep legacy ODS `ReceiptDataManager` as fallback class during transition branch.
- Use config switch (`mainDataFile` vs `mainDbFile`) during initial verification period.
