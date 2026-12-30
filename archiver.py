import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, IntVar, simpledialog
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
from fpdf import FPDF

sys.path.append(str(Path(__file__).parent))

from lib.Receipt import Receipt
from lib.Config import Config
from lib.ReceiptDataManager import ReceiptDataManager


###########################################################         

class ArchiverForm:
    def __init__(self, root):
        self.root = root
        self.root.title("Tisk příjmových dokladů pro archivaci v účetnictví")
        self.root.geometry("500x200")
        
        self.config = Config()
        self.current_receipt = Receipt()
        self.current_receipt.receipt_nr.set_value("0")
       
        self.data_manager = ReceiptDataManager(self.config)
        if self.data_manager.playground:
            self.root.title("PLAYGROUND – archiv testovacích dokladů")

        self.create_form()


    def create_form(self):
        def validate_digits(P):
            return P.isdigit() or P == ""

        vcmd = (self.root.register(validate_digits), '%P')

        # Main frame
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Set larger font size for the entire application
        font_size = 13
        default_font = ('Helvetica', font_size)  # Increase from default (typically 9 or 10)
        
        # Apply font to all widget types
        self.root.option_add("*Font", default_font)
        
        # Configure ttk styles with the custom font
        style = ttk.Style()
        style.configure("TButton", font=default_font)
        style.configure("TLabel", font=default_font)
        style.configure("TEntry", font=default_font)
        style.configure("TFrame", font=default_font)

        # Číslo prvního dokladu
        self.first_receipt_number_row = ttk.Frame(main_frame)
        self.first_receipt_number_row.pack(fill=tk.X, pady=(0, 5))
        self.first_receipt_number_row.grid_columnconfigure(0, weight=1)

        ttk.Label(self.first_receipt_number_row, text="Číslo prvního dokladu:").grid(row=0, column=0, padx=5, sticky="w" )
        self.first_receipt_var = IntVar()
        self.first_receipt_entry = ttk.Entry( self.first_receipt_number_row, textvariable=self.first_receipt_var
                                            , validate='key', validatecommand=vcmd, width=10, justify='right')
        self.first_receipt_entry.bind("<FocusIn>", lambda event: self.first_receipt_entry.select_range(0, 'end'))
        self.first_receipt_entry.grid(row=0, column=2, padx=5, sticky="e" )

        # Číslo posledního dokladu
        self.last_receipt_number_row = ttk.Frame(main_frame)
        self.last_receipt_number_row.pack(fill=tk.X, pady=(0, 5))
        self.last_receipt_number_row.grid_columnconfigure(0, weight=1)

        ttk.Label(self.last_receipt_number_row, text="Číslo posledního dokladu:").grid(row=0, column=0, padx=5, sticky="w" )
        self.last_receipt_var = IntVar()
        self.last_receipt_entry = ttk.Entry( self.last_receipt_number_row, textvariable=self.last_receipt_var
                                           , validate='key', validatecommand=vcmd, width=10, justify='right')
        self.last_receipt_entry.bind("<FocusIn>", lambda event: self.last_receipt_entry.select_range(0, 'end'))
        self.last_receipt_entry.grid(row=0, column=2, padx=5, sticky="e" )



        self.save_button_row = ttk.Frame(main_frame)
        self.save_button_row.pack(fill=tk.X, pady=(0, 5))
        self.save_button_row.grid_columnconfigure(0, weight=1)

        ttk.Button(self.save_button_row, text="Ulož PDF", command=self.on_save_pdf).pack(pady=20)

    def open_file_dialog(self, first_receipt_nr, last_receipt_nr):
        """Open a file dialog to select the output file path."""
        from tkinter import filedialog
        if self.data_manager.playground:
            try:
                Path(self.config.archive_pdf_path).mkdir(parents=True, exist_ok=True)
            except OSError as error:
                messagebox.showerror("Playground", f"Nelze připravit testovací archiv: {error}")
                return None
        file_path = filedialog.asksaveasfilename( defaultextension=".pdf"
                                                , initialdir=self.config.get("archive_pdf_path", "")
                                                , initialfile=f"uctenky_{first_receipt_nr}-{last_receipt_nr}__{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                                                , title="Uložit PDF jako"
                                                , filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")])
        if not file_path:
            messagebox.showwarning("Upozornění", "Nebyl vybrán žádný soubor.")
            return None
        return file_path

    def _request_export_password(self) -> Optional[str]:
        """Request password for export from user."""
        password = simpledialog.askstring("Export", "Zadejte heslo pro export dat:", show='*')
        if not password:
            messagebox.showerror("Chyba", "Export zrušen. Heslo nebylo zadáno.")
            return None
        return password

    def _calculate_password_hash(self, password: str) -> str:
        """Calculate a hash of the export password."""
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()

    def _validate_requested_range(self) -> Optional[Tuple[int, int]]:
        """Validate and normalize receipt range entered by user."""
        first = self.first_receipt_var.get()
        last = self.last_receipt_var.get()

        if first <= 0:
            messagebox.showerror("Chyba", "Číslo prvního dokladu musí být větší než 0.")
            return None

        if last <= 0:
            last = first

        if last < first:
            messagebox.showerror("Chyba", "Číslo posledního dokladu nesmí být menší než číslo prvního dokladu.")
            return None

        return first, last

    def _load_receipts_for_range(self, first: int, last: int) -> Tuple[List[Receipt], List[int]]:
        """Load persisted receipts for a requested range and track missing numbers."""
        loaded_receipts: List[Receipt] = []
        found: set[int] = set()
        # Rozsah je číselný, ale klíč v SQLite musí zůstat textový (např. „007“).
        for receipt_number in self.data_manager.list_receipts():
            if not receipt_number.isdecimal():
                continue
            number = int(receipt_number)
            if not first <= number <= last:
                continue
            receipt = Receipt()
            if self.data_manager.load_receipt(receipt, receipt_number, show_not_found_error=False):
                loaded_receipts.append(receipt)
                found.add(number)

        skipped_receipt_numbers = [n for n in range(first, last + 1) if n not in found]
        return loaded_receipts, skipped_receipt_numbers

    def _render_archive_texts(self, receipts: List[Receipt]) -> List[str]:
        """Render archive text using Receipt as the single formatting authority."""
        label = "PLAYGROUND – NEPLATNÝ DOKLAD\n" if self.data_manager.playground else ""
        return [label + receipt.get_archive_text() for receipt in receipts]

    def _show_skipped_receipts_info(self, skipped_receipt_numbers: List[int]) -> None:
        """Show a single informational message about skipped receipt numbers."""
        if not skipped_receipt_numbers:
            return
        skipped_text = ", ".join(str(number) for number in skipped_receipt_numbers)
        messagebox.showinfo("Upozornění", f"Tyto doklady nebyly nalezeny a byly přeskočeny: {skipped_text}")

    def create_pdf(self, file_path, text_to_be_printed):
        """Create a PDF file with the given text."""

        if not file_path:
            return False

        if self.data_manager.playground and not Path(file_path).resolve().is_relative_to(
            Path(self.config.archive_pdf_path).resolve()
        ):
            messagebox.showerror("Playground", "Uložte archiv do složky testovacích dokladů.")
            return False

        if not text_to_be_printed:
            messagebox.showwarning("Upozornění", "Ve zvoleném rozsahu nebyly nalezeny žádné doklady.")
            return False

        # Create PDF with UTF-8 support
        pdf = FPDF(format='A4')
        pdf.add_page()
        # Use a font that supports Czech characters
        pdf.add_font('Courier New', '', 'c:/windows/fonts/cour.ttf', uni=True)
        pdf.set_font("Courier New", size=9)


        # Testovací pdf pro zjištění výšky dokladu
        testpdf = FPDF(format='A4')
        testpdf.add_page()
        # Use a font that supports Czech characters
        testpdf.add_font('Courier New', '', 'c:/windows/fonts/cour.ttf', uni=True)
        testpdf.set_font("Courier New", size=9)

        # Split the text into lines and add them to the PDF
        for receipt in text_to_be_printed:
            testpdf.set_xy( 0, 0)
            testpdf.write(3.4, receipt)
            if (testpdf.get_y() + pdf.get_y()) > 277:
                pdf.add_page()

            pdf.write(3.4, receipt)

        try:
            pdf.output(file_path)
            messagebox.showinfo("Uloženo", f"PDF bylo uloženo do {file_path}")
            return True
        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se uložit PDF: {str(e)}")
            return False

    # Ulož PDF tlačítko
    def on_save_pdf(self):
        password = self._request_export_password()
        if password is None:
            return

        password_hash = self._calculate_password_hash(password)

        stored_password_hash = self.config.get("export_password_hash")
        if password_hash != stored_password_hash:
            messagebox.showerror("Chyba", "Zadané heslo je nesprávné. Export do PDF nebude proveden.")
            return

        validated_range = self._validate_requested_range()
        if validated_range is None:
            return

        first, last = validated_range

        loaded_receipts, skipped_receipt_numbers = self._load_receipts_for_range(first, last)
        archive_texts = self._render_archive_texts(loaded_receipts)

        if not archive_texts:
            messagebox.showwarning("Upozornění", "Ve zvoleném rozsahu nebyly nalezeny žádné doklady.")
            self._show_skipped_receipts_info(skipped_receipt_numbers)
            return

        file_path = self.open_file_dialog(first, last)
        pdf_created = self.create_pdf(file_path, archive_texts)
        if not pdf_created:
            return

        self._show_skipped_receipts_info(skipped_receipt_numbers)



if __name__ == "__main__":
    root = tk.Tk()
    try:
        app = ArchiverForm(root)
    except (sqlite3.Error, OSError, ValueError, KeyError) as error:
        messagebox.showerror("Nelze otevřít archivaci", str(error), parent=root)
        root.destroy()
        raise SystemExit(1) from error
    else:
        root.mainloop()