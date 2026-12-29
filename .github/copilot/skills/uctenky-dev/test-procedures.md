# uctenky Test Procedures

Use this reference when generating or refactoring tests for the uctenky desktop application.

## Scope

This project mixes:
- pure-ish domain logic in `lib/Receipt.py`, `lib/ReceiptItem*.py`, `lib/Scalar*.py`
- Tkinter UI orchestration in `form2.py` and `archiver.py`
- filesystem and ODS persistence in `lib/ReceiptDataManager.py`
- hardware integration in `lib/Printer.py` and `lib/ReceiptPrinterManager.py`

Prefer small unit tests first. Use integration-style tests only for ODS read/write behavior and cross-method flows.

## Test Framework

- Use `pytest`
- Place tests under `tests/`
- Name files `test_<area>.py`
- Name functions `test_<uc_id>_<scenario_slug>` when tied to a use case
- Keep each test mapped to one primary use case or one concrete method contract

## Core Constraints

### Tkinter root is required
`ReceiptItem.total_price` is a `tkinter.IntVar`, so constructing `Receipt` or `ReceiptItem` requires a live Tk root.

Use a shared fixture:

```python
import tkinter as tk
import pytest

@pytest.fixture(scope="session")
def tk_root():
    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()
```

Any test that constructs `Receipt`, `ReceiptItem`, `ReceiptItemChallet`, or `ReceiptItemLinen` should depend on `tk_root`.

### Patch message boxes
These modules call `tkinter.messagebox` directly and should be patched in unit tests:
- `lib.ReceiptValidator`
- `lib.ReceiptDataManager`
- `lib.ReceiptPrinterManager`

Patch at the import site, for example:

```python
from unittest.mock import patch

with patch("lib.ReceiptValidator.messagebox") as mock_messagebox:
    ...
```

### Never use live external dependencies in unit tests
Do not require:
- a real ODS file in the repository
- a real serial printer on `COM1`
- a GUI file picker
- `os.startfile`

Use temp files, mocks, and small in-memory fixtures instead.

## Recommended Test Layout

Suggested files:
- `tests/test_receipt_items.py`
- `tests/test_receipt_totals.py`
- `tests/test_receipt_validator.py`
- `tests/test_receipt_data_manager_load.py`
- `tests/test_receipt_data_manager_save.py`
- `tests/test_receipt_data_manager_files.py`
- `tests/test_printer.py`
- `tests/test_receipt_printer_manager.py`
- `tests/test_archiver.py`
- `tests/test_hashing.py`

## Reusable Fixtures

### Minimal config object
`ReceiptDataManager` only needs a config-like object with attributes. A `SimpleNamespace` is enough.

```python
from types import SimpleNamespace

def make_config(tmp_path, ods_path):
    return SimpleNamespace(
        main_data_file=str(ods_path),
        backup_folder=str(tmp_path / "zalohy"),
        export_folder=str(tmp_path / "export"),
        pdf_template_location=str(tmp_path / "template.html"),
        pdf_output_folder_single_docs=str(tmp_path / "pdf" / "jednotlive"),
        pdf_output_folder_weekly_bundles=str(tmp_path / "pdf" / "tydny"),
        archive_pdf_path=str(tmp_path / "archive"),
        export_password_hash="6460358a539e7210ef18cd80d9827bd17db45761d3f0aff1ebc5accb8ed84d6b",
    )
```

### ODS fixture builder
Build ODS files in a temp directory instead of using repository data.

```python
from odf.opendocument import OpenDocumentSpreadsheet
from odf import table, text

def create_ods(tmp_path, header_codes, data_rows):
    doc = OpenDocumentSpreadsheet()
    sheet = table.Table(name="Sheet1")
    doc.spreadsheet.appendChild(sheet)

    header_row = table.TableRow()
    for code in header_codes:
        cell = table.TableCell()
        cell.appendChild(text.P(text=str(code)))
        header_row.appendChild(cell)
    sheet.appendChild(header_row)

    for values in data_rows:
        row = table.TableRow()
        for value in values:
            cell = table.TableCell()
            if value not in ("", None):
                cell.appendChild(text.P(text=str(value)))
            row.appendChild(cell)
        sheet.appendChild(row)

    ods_path = tmp_path / "uctenky.ods"
    doc.save(str(ods_path))
    return ods_path
```

### Receipt factory
Use a helper for common setup.

```python
def make_receipt(tk_root):
    from lib.Receipt import Receipt
    receipt = Receipt()
    receipt.erase()
    receipt.receipt_nr.set_value("1")
    receipt.customer_name.set_value("Jan Novak")
    receipt.document_id.set_value("AB123456")
    receipt.customer_address.set_value("Praha 1")
    receipt.payment_date.set_value("08.05.2026 14:30:00")
    return receipt
```

## Test Strategy by Area

### 1. Receipt item pricing
Target:
- `lib.ReceiptItem.ReceiptItem.calculate_price`
- `lib.ReceiptItemChallet.ReceiptItemChallet.calculate_price`
- `lib.ReceiptItemLinen.ReceiptItemLinen.calculate_price`

Verify:
- standard item uses `price × count × day_count`
- challet uses `price × day_count`
- linen uses `price × count`
- zero count/day_count cases return zero where applicable

Important code fact:
- `ReceiptItemChallet.calculate_price()` does not update `receipt_count`
- do not invent behavior that is not in code

### 2. Receipt total calculation
Target:
- `lib.Receipt.Receipt.calculate_total_price`
- `lib.Receipt.Receipt.calculate_items_price`

Verify:
- all contributing items are summed
- `fee_free_persons` is excluded
- `camping_person_5` is excluded
- mixed item types produce expected totals

### 3. Receipt reset behavior
Target:
- `lib.Receipt.Receipt.erase`

Verify:
- scalar text fields are cleared
- `backup_customer_name` becomes empty string
- `payment_date` is reset to current datetime string
- `receipt_nr` becomes `"0"`
- all item counts/day_counts become `0`
- item prices are recalculated to zero
- total price is zero

### 4. Validation
Target:
- `lib.ReceiptValidator.ReceiptValidator.validate_customer_data`
- `lib.ReceiptValidator.ReceiptValidator.validate_receipt_number`

Verify:
- each missing required field returns `False`
- success path returns `True`
- `messagebox.showerror` is called on failures
- no ODS access is needed for validator tests

### 5. ODS load behavior
Target:
- `lib.ReceiptDataManager.ReceiptDataManager.load_receipt`
- `lib.ReceiptDataManager.ReceiptDataManager.get_next_receipt_number`

Verify:
- receipt lookup by `receiptNr`
- header-based template code mapping
- string round-trip for `documentId`
- missing receipt returns `False`
- corrupt/non-integer rows are skipped when computing next receipt number

### 6. ODS save behavior
Target:
- `lib.ReceiptDataManager.ReceiptDataManager.save_receipt`

Verify:
- update existing row when `receiptNr` already exists
- reuse first empty row when available
- append when no reusable row exists
- `documentId` is stored as string
- numeric values are stored as ODS float where applicable
- success path returns `True`
- failure path shows error and returns `False`

### 7. Backup/export file operations
Target:
- `lib.ReceiptDataManager.ReceiptDataManager.create_backup`
- `lib.ReceiptDataManager.ReceiptDataManager.create_export`

Verify:
- destination folder creation
- correct output filenames
- copy invoked with `shutil.copy2`
- failure path returns `False` and shows error

### 8. Printer formatting
Target:
- `lib.Printer.Printer.print_receipt`

Patch:
- `lib.Printer.Serial`

Verify:
- CP1250 charcode is set
- only nonzero `receipt_count` items are printed
- total row is printed
- cut and close are called
- method returns `True`

### 9. Printer manager behavior
Target:
- `lib.ReceiptPrinterManager.ReceiptPrinterManager`
- `lib.ReceiptPrinterManager.ReceiptPrinterManager.print_receipt`
- `lib.ReceiptPrinterManager.ReceiptPrinterManager.close`

Patch:
- `lib.ReceiptPrinterManager.Printer`
- `lib.ReceiptPrinterManager.messagebox`

Verify:
- init success sets `initialized = True`
- init failure sets `initialized = False`
- print failure shows messagebox error
- close is safe when not initialized

Important code fact:
- `print_receipt()` in `ReceiptPrinterManager` does not reliably return `False` on every failure path
- tests should assert the observed behavior, not an idealized API

### 10. Archive behavior
Target:
- `archiver.ArchiverForm.get_merged_receipt_text`
- `archiver.ArchiverForm.create_pdf`

Patch:
- password dialog
- save dialog
- `FPDF`
- `messagebox`

Verify:
- missing receipts in range are skipped
- `last < first` collapses to a single receipt at `first`
- only nonzero items appear in archive text
- page break logic is exercised through mocked `FPDF.get_y()`

### 11. Password hashing
Target:
- `hashlib.sha256`
- password checks in form2.py export flow and archiver.py archive flow

Verify:
- empty password aborts
- wrong hash blocks action
- correct hash allows action
- known hash outputs remain stable

## Mocking Patterns

### Patch `messagebox`
```python
from unittest.mock import patch

with patch("lib.ReceiptDataManager.messagebox") as mock_messagebox:
    result = manager.create_backup()
    assert result is False
    mock_messagebox.showerror.assert_called_once()
```

### Patch printer serial backend
```python
from unittest.mock import MagicMock, patch

with patch("lib.Printer.Serial") as MockSerial:
    serial_instance = MagicMock()
    MockSerial.return_value = serial_instance
    printer = Printer()
```

### Patch filesystem copy
```python
from unittest.mock import patch

with patch("lib.ReceiptDataManager.shutil.copy2") as mock_copy:
    ok = manager.create_export()
    assert ok is True
    mock_copy.assert_called_once()
```

## Assertions to Prefer

Prefer direct business assertions over implementation noise.

Good:
- `assert item.total_price.get() == 600`
- `assert receipt.total_price.get_value() == expected_total`
- `assert result is False`
- `assert mock_messagebox.showerror.called`

Less useful:
- asserting internal loop counts
- asserting incidental local variable values
- asserting unrelated widget calls in model tests

## Example Test Skeleton

```python
def test_uc04_standard_item_price_normal(tk_root):
    """Standard item: count=2, day_count=3 -> total_price=600 and receipt_count=6."""
    from lib.ReceiptItem import ReceiptItem

    # Arrange
    item = ReceiptItem("Test", "100,-", 100, "test", "Test label")

    # Act
    item.set_count(2)
    item.set_day_count(3)
    item.calculate_price()

    # Assert
    assert item.total_price.get() == 600
    assert item.receipt_count == 6
```

## Parametrization Pattern

```python
import pytest

@pytest.mark.parametrize(
    "count,day_count,expected_price,expected_receipt_count",
    [
        (2, 3, 600, 6),
        (0, 5, 0, 0),
        (3, 0, 0, 0),
    ],
)
def test_uc04_standard_item_price_cases(
    tk_root, count, day_count, expected_price, expected_receipt_count
):
    from lib.ReceiptItem import ReceiptItem

    item = ReceiptItem("Test", "100,-", 100, "test", "Test label")
    item.set_count(count)
    item.set_day_count(day_count)
    item.calculate_price()

    assert item.total_price.get() == expected_price
    assert item.receipt_count == expected_receipt_count
```

## Coverage Map

| Use case | Primary targets |
|---|---|
| UC-01 | `Receipt.erase`, `ReceiptDataManager.get_next_receipt_number` |
| UC-02 | `ReceiptDataManager.load_receipt`, `ReceiptValidator.validate_receipt_number` |
| UC-03 | `ReceiptValidator.validate_customer_data` |
| UC-04 | `ReceiptItem`, `ReceiptItemChallet`, `ReceiptItemLinen` |
| UC-05 | `Receipt.calculate_items_price`, `Receipt.calculate_total_price` |
| UC-06 | `ReceiptDataManager.save_receipt` |
| UC-07 | `Printer.print_receipt`, `ReceiptPrinterManager` |
| UC-08 | `Receipt.get_data_dict` and PDF-preparation helpers |
| UC-09 | export password flow, `ReceiptDataManager.create_export` |
| UC-10 | `ArchiverForm.get_merged_receipt_text`, `Receipt.get_archive_text`, `ArchiverForm.create_pdf` |
| UC-11 | `ReceiptDataManager.create_backup` |
| UC-12 | SHA-256 utility and hash consistency |

## Known Repository-Specific Pitfalls

- `camping_person_5` exists on `Receipt` but is not yielded by `Receipt.__iter__()`
- `ReceiptItemChallet.calculate_price()` does not set `receipt_count`
- `ReceiptPrinterManager.print_receipt()` catches exceptions but does not return a clear boolean on all failure paths
- the skill file currently references `./references/domain-model.md` and `./references/test-procedures.md`, but the actual skill directory currently stores files directly beside SKILL.md

## Guidance for Test-Generating Agents

When generating tests for this repository:
1. Do not invent validation rules beyond what the code enforces.
2. Prefer temp ODS fixtures over real repository data.
3. Patch every GUI or hardware boundary.
4. Preserve Czech strings exactly when asserting message text.
5. If behavior looks odd, test the current behavior first; propose refactoring separately.
```
