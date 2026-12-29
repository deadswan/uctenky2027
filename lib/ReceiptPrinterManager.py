from enum import Enum, auto

from escpos.exceptions import DeviceNotFoundError, Error as EscposError

from lib.Printer import Printer
from lib.Receipt import Receipt


class PrintResult(Enum):
    SUCCESS = auto()
    UNAVAILABLE = auto()
    FAILED = auto()


_PRINTER_ERRORS = (OSError, EscposError, RuntimeError, ValueError)


class ReceiptPrinterManager:
    """Jedno připojení pro jeden pokus o tisk, bez dialogů a zápisů dokladu."""

    def __init__(self) -> None:
        self.initialized = False
        self.printer: Printer | None = None
        self.init_error: str | None = None
        self.last_error: str | None = None
        try:
            self.printer = Printer()
            self.printer.p.charcode("CP1250")
            self.initialized = True
        except _PRINTER_ERRORS as error:
            self.init_error = str(error)
            self.last_error = self.init_error
            self.close()

    def is_ready(self) -> bool:
        return self.initialized

    def get_init_error(self) -> str | None:
        return self.init_error

    def close(self) -> bool:
        """Uzavře i částečně inicializovanou tiskárnu nejvýše jednou."""
        printer, self.printer = self.printer, None
        self.initialized = False
        if printer is None:
            return True
        try:
            printer.close_printer()
        except _PRINTER_ERRORS as error:
            self.last_error = f"Nepodařilo se uzavřít spojení s tiskárnou: {error}"
            return False
        return True

    def print_receipt(self, receipt: Receipt) -> PrintResult:
        """Rozliší nedostupnost zařízení od chyby během tisku."""
        if not self.initialized or self.printer is None:
            return PrintResult.UNAVAILABLE

        result = PrintResult.SUCCESS
        try:
            if not self.printer.print_receipt(receipt):
                self.last_error = "Ovladač nepotvrdil dokončení tisku."
                result = PrintResult.FAILED
        except DeviceNotFoundError as error:
            self.last_error = str(error)
            result = PrintResult.UNAVAILABLE
        except _PRINTER_ERRORS as error:
            self.last_error = str(error)
            result = PrintResult.FAILED
        finally:
            closed = self.close()
        return result if closed else PrintResult.FAILED
