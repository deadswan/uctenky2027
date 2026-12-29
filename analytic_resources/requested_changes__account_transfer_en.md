# Description of Requested Changes

This document contains an analytical description of the requested changes to the system's operation. It is intended for processing by an agent to propose architecture and implementation.

## Strategy

When implementing the changes, care must be taken to keep modifications to the existing code as small as possible to minimize the risk of introducing new bugs. All code changes must be tied to a specific functional change request. The implementation proposal will be divided into partial steps corresponding to the structure of the "Requested change" chapter below. It is assumed that implementation will follow the order in which changes are listed in the "Requested change" chapter. If the proposed order is not optimal, point this out and propose a different order, including an explanation of why you suggest the change.

## Requested Change

### Add a flag indicating that the payment was made by account transfer (payment via QR code)

A flag indicating that the payment was made by account transfer will be added. This flag will take values 0 (no) and 1 (yes). If the value is not filled in, it has the same meaning as value 0. The flag will be added to the following functional areas:

#### SQLite database

The database storage structure will be extended with a column `account_transfer_flag` of type `number(1)`.

The output will be a script to extend the table in the SQLite database.

#### Export to LibreOffice *.ods spreadsheet

The LibreOffice .ods export will be extended to populate a column with the account transfer payment flag. The column is identified in the header metadata on the first row of the spreadsheet by the string "account_transfer_flag". If the flag value is 1, it will be saved in the spreadsheet as "ano", otherwise the string "ne" will be saved.

#### Saving and loading data

The `ReceiptDataManager` class needs to be extended with the `account_transfer_flag` attribute.

#### Frontend application

In the frontend application, the flag will be displayed and editable as a checkbox labeled "QR platba". The label and checkbox will be placed in the `self.total_price_row` object to the left of the "Celkem Kč" text.

#### In both PDF exports

In the PDF exports the flag value will be translated as "ano" (for value 1) or "ne" (for all other values). In the template the field for the translated value of the flag will be `${account_transfer_flag}`.
