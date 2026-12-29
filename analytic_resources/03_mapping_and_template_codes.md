# 3. Mapping Plan and Template Field Codes

## 3.1 Mapping Strategy
Use one centralized mapping definition in persistence layer:
- Source: `Receipt.get_data_dict()` + explicitly added new scalar fields.
- Target: SQLite column names and ODS/PDF template keys.

No DB metadata stored directly in `ReceiptItem` objects.

## 3.2 Canonical Naming Rules
- Keep existing template code semantics to avoid breaking ODS/PDF templates.
- DB column names use lowercase snake_case where practical.
- Existing mixed-case external field names may still be accepted at adapter boundary.

## 3.3 Scalar Field Mapping
| Domain key | DB column | Template key |
|---|---|---|
| receiptNr | receipt_nr | receiptNr |
| customerName | customer_name | customerName |
| customerAddress | customer_address | customerAddress |
| documentId | document_id | documentId |
| paymentDate | payment_date | paymentDate |
| note | note | note |
| receiptTtlP | receipt_ttlp | receiptTtlP |

## 3.4 Existing Item Mapping Pattern
For each item code `X`:
- `X_cnt` -> `x_cnt`
- `X_dCnt` -> `x_dcnt`
- `X_ttlP` -> `x_ttlp`

Applied to current codes:
`ch3n`, `ch2n`, `linn`, `eP15`, `eP6`, `cP15`, `cP6`, `cP5`, `tent`, `cpr`, `cvn`, `eO`, `dog`, `carPk`, `carCp`, `bikeCp`, `bikePk`, `busPk`, `cprPk`, `trail`, `mFee`, `feeFreePersons`.

## 3.5 New Field Codes (Canonical Deliverable)
### For ODS template (`uctenkyTemplate.ods`)
- `auxItemText`
- `auxItemAmount`
- `depositInvoiceNumber`
- `depositAmount`
- `balanceDue`

### For ODT/PDF template (`receiptTemplate3.odt`)
- `auxItemText`
- `auxItemAmount`
- `depositInvoiceNumber`
- `depositAmount`
- `balanceDue`

### DB columns
- `aux_item_text`
- `aux_item_amount`
- `deposit_invoice_number`
- `deposit_amount`
- `balance_due`

## 3.6 Thin Mapper Pseudocode
```python
FIELD_MAP = {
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
}

# Item-derived keys appended dynamically from receipt items.
```

## 3.7 Indexing Strategy Justification
- `receipt_nr + current_flag` index for fast load/update by receipt number.
- partial unique index for current row uniqueness.
- `created_at` for history browsing/export windows.

## 3.8 Open Question Resolution Proposal
Question: embed DB names in domain objects vs DAO?

Recommendation:
- Implement thin mapper module now (minimal change).
- Defer full DAO extraction to future refactor milestone.
