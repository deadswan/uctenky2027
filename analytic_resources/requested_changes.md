**Description of Requested Changes**

This document contains an analytical description of requested changes to the system's operation. It is intended for an AI agent to use when proposing the architecture and implementation.

**Strategy**

- **Minimize changes**: Make the smallest possible changes to existing code to reduce the risk of introducing new bugs.
- **Change-per-requirement**: Every code change must be tied to a specific functional requirement.
- **Phased implementation**: The implementation proposal should be divided into sub-steps that follow the same structure as the "Required Changes" section below.
- **Order of work**: Implement in the order listed in "Required Changes" unless you identify a better sequence—if so, explain why the alternate order is preferable.

**Required Changes**

**1. Change primary data store to SQLite**

- **Goal**: Replace the current primary data store (a LibreOffice *.ods spreadsheet) with a SQLite database.
- **Scope**: All primary records currently stored in the *.ods spreadsheet will be stored in a single SQLite table (see Database Structure below).

**Database Structure (SQLite)**

- **Mapping source**: Table structure will be generated based on the current data model in the `Receipt` and `ReceiptDataManager` objects.
- **Single table**: Store all logical record fields in one table.
- **Auxiliary audit/technical columns**:
  - **surrogate primary key**: sequential integer primary key (surrogate).
  - **current_flag**: integer flag (0 or 1) indicating whether the row is the current version of the record.
  - **created_at**: timestamp with date and time of row creation.
- **Indexes**: The SQL script must create all necessary indexes for efficient queries.
- **Deliverable**: A SQLite DDL script to create the table and its indexes.

**Open question — how to map data fields to DB columns**

- **Current `ReceiptItem` design**: The `ReceiptItem` object currently contains:
  - Variable values (data)
  - Constants used in price calculations
  - Labels for frontend presentation
  - Labels for printing on receipts
  - Codes used for import/export from the *.ods spreadsheet and for PDF printing
- **Architectural options**:
  - Extend existing objects (e.g., add DB column names into `ReceiptItem`) — quick but less clean architecturally.
  - Introduce a dedicated DAO layer to separate persistence mapping from business objects — cleaner, but a larger rewrite.
- **Recommendation constraint**: Minimize refactoring; prefer solutions that avoid large-scale rewrites while keeping future improvements possible. If proposing DAO, justify scope and migration cost.

**Export to LibreOffice *.ods**

- **Current behavior**: Export was previously implemented by copying the primary storage file (the *.ods database copy) into an export folder for the user.
- **New behavior**: Always generate a new export file based on the template uctenkyTemplate.ods.
  - The export process must fill the template with current data and produce a new *.ods file.

**Loading and saving data (persistence behavior)**

- **New `ReceiptDataManager`**: Implement a new version of `ReceiptDataManager` that supports the same use cases as the existing class but operates on SQLite.
- **Historization/versioning**:
  - Records must be historized: on update, the previous row’s `current_flag` is set to 0 and a new row is inserted with `current_flag = 1`.
  - The DB must therefore contain full history for records.

**2. Add new attributes**

- **Scope of addition**: The new fields must be added to:
  - The database (SQLite)
  - The frontend UI
  - The *.ods export
  - The printed receipt (when filled)
  - Both PDF exports (when filled)
- **Templates**: Both templates (uctenkyTemplate.ods and receiptTemplate3.odt) will need extension. For the template updates in this task, only generate the field/codes names that will be filled—do not necessarily edit the template files themselves here.

**New fields to add**

- **Auxiliary item (optional)**:
  - **text**: free-form text entered by the user.
  - **amount**: final total amount for this auxiliary item.
  - **Note**: No notion of quantity, nights, or people for this item—treat it as a single-priced line.

- **Paid deposit (optional)**:
  - **deposit_invoice_number**: optional invoice number for the deposit.
  - **deposit_amount**: amount of the deposit paid.
  - **Behavior**: `deposit_amount` will be subtracted from the total amount due.

- **Balance / additional payment**:
  - **Requirement**: If a deposit is provided, the system must distinguish between:
    - **total_price**: the total amount owed for the receipt (`Receipt.total_price`).
    - **balance_due**: calculated as `balance_due = total_price - deposit_amount`.

**Notes and constraints for implementers**

- **Keep changes minimal**: Favor pragmatic mapping strategies that require minimal refactoring of existing classes.
- **Versioning logic**: Implement historization at persistence-layer level (update old row -> set `current_flag=0`, insert new current row).
- **Template field generation**: Provide the canonical field codes/names that templates and PDF exporters will use to fill new fields.
- **Deliverables summary**:
  - SQLite DDL script (table + indexes).
  - Updated `ReceiptDataManager` implementation to operate on SQLite and maintain historized rows.
  - Mapping plan for `Receipt` / `ReceiptItem` fields → DB columns (or a minimal DAO).
  - Export logic to produce *.ods files from uctenkyTemplate.ods.
  - A list of new template field codes for both uctenkyTemplate.ods and receiptTemplate3.odt.

**Open questions to resolve during design**

- Exact column types and lengths for all mapped fields (strings, numeric types, currency precision, timestamps).
- Whether to embed DB column names inside existing `ReceiptItem` objects or implement a thin mapping/DAO layer.
- Indexing strategy (which fields will be queried/filtered in normal use).

