---
name: uctenky-dev
description: "Domain knowledge, test generation, and refactoring guidance for the uctenky campground receipt application. Use when: writing automated tests, generating pytest stubs, refactoring Receipt/ReceiptItem/ReceiptDataManager/ReceiptValidator, explaining pricing rules, mapping use cases to code, or understanding business logic for Kemp Horka receipts."
argument-hint: "Task scope: e.g. 'generate tests for UC-04', 'refactor ReceiptItem', 'explain save logic'"
user-invocable: true
tools: [read, search, edit]
---

# uctenky Developer Skill

Campground cash-receipt desktop app (Tkinter, Python 3, Windows). Data stored in ODS spreadsheet via `odfpy`. PDFs via Jinja2 HTML template + `xhtml2pdf`. ESC/POS thermal printer via `python-escpos`.

## When to Use
- Generating pytest unit/integration tests for any module
- Refactoring domain model classes (`Receipt`, `ReceiptItem`, subclasses)
- Refactoring data layer (`ReceiptDataManager`)
- Explaining or validating business rules (pricing, validation, ODS storage)
- Mapping use case IDs (UC-01…UC-12) to code locations

## Entry Points
| File | Purpose |
|------|---------|
| `form2.py` | Main receipt form GUI — `ReceiptForm` class |
| `archiver.py` | Batch archive PDF — `ArchiverForm` class |
| `hashlib_1.py` | Admin utility: generate SHA-256 hash for config password |

## Module Map
| Module | Class | Key responsibility |
|--------|-------|--------------------|
| `lib/Config.py` | `Config` | Load `config.json`; typed attributes |
| `lib/Receipt.py` | `Receipt` | Domain model: 7 scalar fields + 22 line items; price calc; archive text |
| `lib/ReceiptItem.py` | `ReceiptItem` | Base item: `price × count × day_count` |
| `lib/ReceiptItemChallet.py` | `ReceiptItemChallet` | Override: `price × day_count` (count not used in price) |
| `lib/ReceiptItemLinen.py` | `ReceiptItemLinen` | Override: `price × count` (day_count not used) |
| `lib/ScalarString.py` | `ScalarString` | Typed string field with `template_code` |
| `lib/ScalarInt.py` | `ScalarInt` | Typed int field; `.set_value()` / `.get_value()` |
| `lib/ReceiptDataManager.py` | `ReceiptDataManager` | ODS CRUD, backup, export, next receipt number |
| `lib/ReceiptValidator.py` | `ReceiptValidator` | Pre-save/print validation; calls `messagebox` on failure |
| `lib/ReceiptPrinterManager.py` | `ReceiptPrinterManager` | Serial printer lifecycle; `initialized` flag |
| `lib/Printer.py` | `Printer` | ESC/POS formatting; COM1, 9600 baud, TM-T20II |

## Key Design Constraints
- `total_price` on `ReceiptItem` is a `tkinter.IntVar` — requires a Tk root to exist; **mock with `unittest.mock` or create a minimal Tk root in test fixtures**
- `ReceiptValidator` and `ReceiptDataManager` call `tkinter.messagebox` directly — **must be patched in unit tests**
- `documentId` must always be stored/read as string (ODS `valuetype="string"`) — never cast to int
- `fee_free_persons` and `camping_person_5` are **excluded** from `calculate_total_price()`
- `ReceiptItemChallet.calculate_price()` sets `total_price` but does **not** update `receipt_count`

## Procedures

### Generate Tests
1. Load [domain model reference](./domain-model.md) for pricing rules and item catalogue
2. Load [test procedures reference](./test-procedures.md) for fixture patterns and mock helpers
3. Identify the target use case (UC-01…UC-12) or module
4. Emit pytest stubs following the `test_<uc_id>_<scenario_slug>` naming convention
5. Use in-memory fixtures — never require a live ODS file or physical printer for unit tests

### Refactor Code
1. Read the target module(s) from `lib/`
2. Consult [domain model reference](./domain-model.md) to confirm business rules are preserved
3. Check the [test procedures reference](./test-procedures.md) to verify refactoring does not break test contracts
4. Apply changes; preserve all public method signatures unless the task explicitly changes them
5. Do not add Tkinter dependencies to pure domain classes (`Receipt`, `ReceiptItem`, scalar types)