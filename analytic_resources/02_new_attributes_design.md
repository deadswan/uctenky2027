# 2. New Attributes Design

## 2.1 Requirement Scope
Add fields across DB, UI, ODS export, receipt print, and PDF export:
- Auxiliary item: text + amount
- Deposit: invoice number + amount
- Balance due: `total_price - deposit_amount`

## 2.2 Domain Model Additions (Minimal)
Extend `Receipt` with scalar-style fields:
- `aux_item_text`
- `aux_item_amount`
- `deposit_invoice_number`
- `deposit_amount`
- `balance_due`

### Rationale
- Follows existing scalar-field pattern (`customer_name`, `note`, etc.).
- Avoids introducing a new `ReceiptItem` subtype for a single-price auxiliary line.

## 2.3 Calculation Rules
- `total_price` stays as existing gross total from standard receipt items.
- `aux_item_amount` is included in `total_price` (business intent: optional paid line on receipt).
- `balance_due = total_price - deposit_amount`.
- Guardrail: if `deposit_amount` is empty, treat as 0.
- Optional guardrail (business confirmation needed): cap `balance_due` at 0 when deposit exceeds total.

## 2.4 UI Changes (Design)
In main form:
- Add row section for auxiliary item:
  - Text entry (`aux_item_text`)
  - Amount numeric entry (`aux_item_amount`)
- Add row section for deposit:
  - Invoice number entry (`deposit_invoice_number`)
  - Amount numeric entry (`deposit_amount`)
- Add computed display label for `balance_due` under total.

Behavior:
- Recalculate total and balance on focus-out of relevant fields.
- Include fields in `sync_form_to_receipt()` and `update_form()`.

## 2.5 Print Output Changes (Thermal Receipt)
Current print skips items with `receipt_count == 0`.

Design:
- Add conditional print lines:
  - Auxiliary item (if text or amount is present)
  - Deposit line (if deposit amount > 0)
  - Final payable line using `balance_due`
- Preserve existing layout style.

## 2.6 PDF/ODT Export Changes
`get_receipt_dictionary()` gains keys for new fields:
- `auxItemText`
- `auxItemAmount`
- `depositInvoiceNumber`
- `depositAmount`
- `balanceDue`

Both PDF export paths should consume same keys:
- Single document PDF via `receiptTemplate3.odt` renderer.
- Archive/bundle output should include balance-aware textual output.

## 2.7 ODS Export Changes
Template fill rows include new columns with canonical names (see mapping document).

## 2.8 Validation Additions
- `aux_item_amount`, `deposit_amount` must be integer >= 0.
- `deposit_invoice_number` optional text.
- `aux_item_text` optional text.

## 2.9 Backward Compatibility
- Existing records without new fields load as empty/zero.
- UI and print behave exactly as now when all new fields are empty.

## 2.10 ArchiverForm Handling Design
`ArchiverForm` should stay a batch export orchestrator, not a second editor for the new fields.

Design decision:
- Do not add `aux_item_text`, `aux_item_amount`, `deposit_invoice_number`, `deposit_amount`, or `balance_due` inputs into `archiver.py`.
- Keep those values owned by persisted `Receipt` records and loaded through `ReceiptDataManager`.
- Keep final archive text formatting centralized in `Receipt.get_archive_text()` so thermal print and archive PDF stay consistent.

Recommended responsibilities in `ArchiverForm`:
- Validate the requested receipt range.
- Load each receipt from storage.
- Optionally report skipped receipt numbers that were not found.
- Delegate archive rendering to `Receipt.get_archive_text()`.
- Merge rendered texts into a single PDF document.

Calculation policy:
- Archive output should reflect the historically saved receipt exactly, always usine persisted scalar values as loaded, especially for `deposit_amount` and `balance_due`.

Minimal implementation recommendation:
- Keep the current UI unchanged.
- Refactor the internal flow into separate steps: range validation, receipt loading, archive text rendering, and PDF writing.
- Do not duplicate auxiliary/deposit/balance text assembly in `ArchiverForm`; rely on `Receipt` as the single formatting authority.
