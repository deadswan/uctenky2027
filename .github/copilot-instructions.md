# uctenky — Repository Baseline

## What This Is

**uctenky** (Účtenky = Receipts) is a Tkinter desktop GUI application for managing cash payment receipts at "Kemp Horka" campground (Czech Republic). Windows only, Python 3.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| GUI | Tkinter |
| Data store | SQLite (`./data/uctenky.db`) via `sqlite3`; ODS (`./data/uctenky.ods`) retained for export only |
| PDF generation | HTML template (`jinja2`, `./template/receiptTemplate.html`) → PDF via `xhtml2pdf`; no LibreOffice |
| Archive PDF | `fpdf` library |
| Thermal printer | ESC/POS via `python-escpos` (Epson TM-T20II, COM1, 9600 baud) |
| Config | `config.json` at working directory |
| Virtual environment | `./uctenky/` — do not modify files under it |

## Entry Points

| File | Purpose |
|------|---------|
| `form2.py` | Main receipt form GUI — `ReceiptForm` class |
| `archiver.py` | Batch archive PDF — `ArchiverForm` class |
| `hashlib_1.py` | Admin utility: generate SHA-256 hash for config password |

## Module Map (`lib/`)

| Module | Class | Responsibility |
|--------|-------|----------------|
| `Config.py` | `Config` | Load `config.json`; typed snake_case attributes |
| `Receipt.py` | `Receipt` | Domain model: 12 scalar fields + 22 line items; price calc; archive text |
| `ReceiptItem.py` | `ReceiptItem` | Base line item: `price × count × day_count` |
| `ReceiptItemChallet.py` | `ReceiptItemChallet` | Override: `price × day_count` (class exists but challet items currently use base `ReceiptItem`) |
| `ReceiptItemLinen.py` | `ReceiptItemLinen` | Override: `price × count` (day_count ignored) |
| `ScalarString.py` | `ScalarString` | Typed string field with `template_code` |
| `ScalarInt.py` | `ScalarInt` | Typed int field; `.set_value()` / `.get_value()` |
| `ReceiptDataManager.py` | `ReceiptDataManager` | SQLite CRUD with historization, backup, ODS export |
| `ReceiptUIRenderer.py` | `ReceiptUIRenderer` | Build Tkinter header sections and item rows |
| `ReceiptValidator.py` | `ReceiptValidator` | Pre-save/print validation; calls `messagebox` on failure |
| `ReceiptPrinterManager.py` | `ReceiptPrinterManager` | Serial printer lifecycle; `initialized` flag |
| `ReceiptPdfRenderer.py` | `ReceiptPdfRenderer` | Fill Jinja2 HTML template and convert it to the archive PDF via `xhtml2pdf` |
| `Printer.py` | `Printer` | ESC/POS formatting |

## Critical Constraints

1. **Tkinter IntVar in domain model** — `ReceiptItem.total_price` is a `tkinter.IntVar`. Constructing `Receipt` or any `ReceiptItem` requires a live Tk root. In tests, use a session-scoped `tk.Tk()` fixture with `.withdraw()`.

2. **`documentId` is always a string** — ID card/passport numbers must never be cast to int at any point (SQLite column is `TEXT`).

3. **`messagebox` in library code** — `ReceiptValidator` and `ReceiptDataManager` call `tkinter.messagebox` directly. Patch at the import site in unit tests.

4. **Excluded items** — `fee_free_persons` and `camping_person_5` are intentionally excluded from `calculate_total_price()` (both have `unit_price = 0`).

5. **`calculate_total_price()` includes `aux_item_amount`** — the auxiliary item amount (`ScalarInt`) is added to the item sum and then `calculate_balance_due()` is called automatically.

6. **SQLite historization** — `save_receipt()` never updates rows in-place; it sets `current_flag = 0` on the existing row and inserts a new `current_flag = 1` snapshot. Always query `WHERE current_flag = 1` when reading live data.

## Key Naming Conventions

- ODS row 0 contains **template codes** used as column identifiers (e.g. `receiptNr`, `customerName`, `ch3n_cnt`).
- Item columns: three per item — `<template_code>_cnt` (count), `<template_code>_dCnt` (day_count), `<template_code>_ttlP` (total_price).
- Python attributes use `snake_case`; config JSON keys use `camelCase` (mapped via `Config.get()`).

## Design Documents

Architecture notes and planned changes are in `analytic_resources/`:
- `00_architecture_overview.md` — current architecture
- `01_sqlite_persistence_architecture.md` — planned SQLite migration
- `02_new_attributes_design.md` — new receipt fields
- `03_mapping_and_template_codes.md` — ODS template code reference
- `04_phased_implementation_plan.md` — phased rollout plan

## Agent and Skill Guide

| Need | Use |
|------|-----|
| Write / fix / debug Python code | **Python programming expert** agent |
| Design / plan / architect a change | **Python implementation architect** agent |
| Document or test use cases | **Use Case Analyst** agent |
| Review code for quality issues | **Python Review Auditor** agent |
| Review project diff + draft presentation | **Project Review Presenter** agent |
| Audit agent/skill/instruction files | **Customization Auditor** agent |
| Generate tests or refactor domain classes | **uctenky-dev** skill |
