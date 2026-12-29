# Architecture Design Overview (Post-Review Input)

## Purpose
This document set describes architecture and implementation strategy for requested changes from `analytic_resources/requested_changes.md`.

This is design-only output. No application code changes are part of this document set.

## Design Principles
- Minimize code changes and preserve current class boundaries where possible.
- Keep existing use cases and UI flow stable.
- Tie every planned change to one explicit functional requirement.
- Use phased rollout with low-risk migration path and rollback options.

## Current Baseline (As-Is)
- Primary store is ODS file (`config.main_data_file`) loaded/saved in `ReceiptDataManager`.
- `Receipt` is the core domain object and already provides a dictionary-like data shape via `get_data_dict()` and `__getitem__`.
- Template codes (`template_code`) in receipt items are shared by persistence and PDF/print export dictionary generation.
- `form2.py` uses `ReceiptDataManager` methods directly (`get_next_receipt_number`, `load_receipt`, `save_receipt`, `create_export`).

## Proposed Document Structure
1. `01_sqlite_persistence_architecture.md`
   - SQLite table design, DDL, indexing strategy, historization mechanics
   - `ReceiptDataManager` migration strategy with minimal refactoring
   - ODS export redesign from template
2. `02_new_attributes_design.md`
   - New fields: auxiliary item, deposit, balance due
   - Domain/UI/print/PDF/export impact
3. `03_mapping_and_template_codes.md`
   - Canonical field codes and mapping plan (Receipt <-> DB <-> templates)
   - Minimal DAO design and type conventions
4. `04_phased_implementation_plan.md`
   - Work breakdown by requirement order
   - Verification strategy, risk control, fallback steps

## Notes About Skill Usage
All available skill instruction files in current environment were reviewed and considered for workflow consistency. They do not impose domain constraints on this repository migration task, but they were used as process guidance (structured, scoped, and traceable outputs).
