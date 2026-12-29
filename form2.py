import os
import tkinter as tk
from tkinter import ttk, messagebox, StringVar, IntVar, simpledialog
import sys
from pathlib import Path
from datetime import datetime

sys.path.append(str(Path(__file__).parent))

from lib.Receipt import Receipt
from lib.Config import Config
from lib.ReceiptDataManager import ReceiptDataManager
from lib.ReceiptUIRenderer import ReceiptUIRenderer
from lib.ReceiptPrinterManager import ReceiptPrinterManager
from lib.ReceiptValidator import ReceiptValidator
from lib.ReceiptPdfRenderer import ReceiptPdfRenderer

class ReceiptForm:
    def __init__(self, root):
        self.root = root
        self.root.title("Tisk příjmového dokladu")
        self.root.geometry("1000x980")
        
        self.config = Config()
        self.current_receipt = Receipt()
        self.current_receipt.receipt_nr.set_value("0")
        
        # Initialize helper classes
        self.data_manager = ReceiptDataManager(self.config)
        self.ui_renderer = ReceiptUIRenderer()
        self.validator = ReceiptValidator()
        
        #xself.printer_manager = ReceiptPrinterManager()
        #x# Check printer availability
        #xif not self.printer_manager.is_ready():
        #x    messagebox.showerror("Chyba", f"Nenalezena tiskárna účenek.\n\nZkontrolujte, že je připojená a zapnutá a spusťe program znovu.")
        #x    self.root.destroy()
        #x    return

        self.create_form()
    
    def update_customer_name(self, event):
        self.current_receipt.customer_name.set_value(self.client_name_entry.get())

    def update_document_id(self, event):
        self.current_receipt.document_id.set_value(self.document_id_entry.get())

    def update_customer_address(self, event):
        self.current_receipt.customer_address.set_value(self.client_address_entry.get())
    
    def update_payment_date(self, event):
        self.current_receipt.payment_date.set_value(self.payment_date_entry.get())

    def update_note(self, event):
        self.current_receipt.note.set_value(self.note_entry.get("1.0", tk.END).strip())

    def update_aux_item_text(self, event):
        self.current_receipt.aux_item_text.set_value(self.aux_item_text_entry.get().strip())

    def update_aux_item_amount(self, event):
        value = self.validator.parse_optional_non_negative_int(self.aux_item_amount_entry.get(), "Pomocná položka (Kč)")
        if value is None:
            self.aux_item_amount_entry.delete(0, tk.END)
            self.aux_item_amount_entry.insert(0, str(self.current_receipt.aux_item_amount.get_value()))
            return

        self.current_receipt.aux_item_amount.set_value(value)
        self.refresh_total_and_balance()

    def update_deposit_invoice_number(self, event):
        self.current_receipt.deposit_invoice_number.set_value(self.deposit_invoice_number_entry.get().strip())

    def update_deposit_amount(self, event):
        value = self.validator.parse_optional_non_negative_int(self.deposit_amount_entry.get(), "Záloha (Kč)")
        if value is None:
            self.deposit_amount_entry.delete(0, tk.END)
            self.deposit_amount_entry.insert(0, str(self.current_receipt.deposit_amount.get_value()))
            return

        self.current_receipt.deposit_amount.set_value(value)
        self.refresh_total_and_balance()

    def refresh_total_and_balance(self):
        self.current_receipt.calculate_total_price()
        self.total_price_var.set(self.current_receipt.get_total_price())
        self.balance_due_var.set(self.current_receipt.balance_due.get_value())

    def update_account_transfer_flag(self):
        self.current_receipt.account_transfer_flag.set_value(self.account_transfer_flag_var.get())
    
    def update_total_price(self):
        self.refresh_total_and_balance()
    
    def disable_form_fields(self):
        """Disable all input fields in the form"""
        self.client_name_entry.config(state="disabled")
        self.document_id_entry.config(state="disabled")
        self.client_address_entry.config(state="disabled")
        self.payment_date_entry.config(state="disabled")
        self.note_entry.configure(state="disabled")
        self.aux_item_text_entry.config(state="disabled")
        self.aux_item_amount_entry.config(state="disabled")
        self.deposit_invoice_number_entry.config(state="disabled")
        self.deposit_amount_entry.config(state="disabled")
        self.account_transfer_checkbutton.config(state="disabled")
      
        for item in self.current_receipt:
            if hasattr(item, 'form_pointer_count') and item.form_pointer_count:
                item.form_pointer_count.config(state="disabled")
            if hasattr(item, 'form_pointer_days') and item.form_pointer_days:
                item.form_pointer_days.config(state="disabled")

        self.print_button.config(state="disabled")
        self.save_button.config(state="disabled")

    def refocus_main_window(self):
        """Refocus the main window to ensure it is active"""
        temp = tk.Toplevel(self.root)
        temp.geometry("1x1+0+0")  # Make it tiny and position at corner
        temp.focus_force()  # Force focus to the temporary window
        
        # Schedule destruction and refocus to main window
        def refocus():
            temp.destroy()
            self.root.focus_force()
            # Extra measure - explicitly ensure entry widgets are in correct state
            self.client_name_entry.focus_set()
        
        # Short delay to ensure focus cycle completes
        self.root.after(100, refocus)

    def enable_form_fields(self):
        """Enable all input fields in the form"""
        self.client_name_entry.config(state="normal")
        self.document_id_entry.config(state="normal")
        self.client_address_entry.config(state="normal")
        self.payment_date_entry.config(state="normal")
        self.note_entry.configure(state="normal")
        self.aux_item_text_entry.config(state="normal")
        self.aux_item_amount_entry.config(state="normal")
        self.deposit_invoice_number_entry.config(state="normal")
        self.deposit_amount_entry.config(state="normal")

        self.client_name_entry.state(["!disabled","!readonly"])
        self.document_id_entry.state(["!disabled","!readonly"]) 
        self.client_address_entry.state(["!disabled","!readonly"])
        self.payment_date_entry.state(["!disabled","!readonly"])
        self.aux_item_text_entry.state(["!disabled", "!readonly"])
        self.aux_item_amount_entry.state(["!disabled", "!readonly"])
        self.deposit_invoice_number_entry.state(["!disabled", "!readonly"])
        self.deposit_amount_entry.state(["!disabled", "!readonly"])
        self.account_transfer_checkbutton.config(state="normal")

        for item in self.current_receipt:
            if hasattr(item, 'form_pointer_count') and item.form_pointer_count:
                item.form_pointer_count.config(state="normal")
                item.form_pointer_count.state(["!disabled","!readonly"])
            if hasattr(item, 'form_pointer_days') and item.form_pointer_days:
                item.form_pointer_days.config(state="normal")
                item.form_pointer_days.state(["!disabled","!readonly"])

        self.print_button.config(state="normal")
        self.save_button.config(state="normal")
        ## refrest main window:
        self.refocus_main_window()

    def sync_form_to_receipt(self):
        """Synchronize form values to receipt object"""
        self.current_receipt.customer_name.set_value(self.client_name_entry.get())
        self.current_receipt.document_id.set_value(self.document_id_entry.get())
        self.current_receipt.customer_address.set_value(self.client_address_entry.get())
        self.current_receipt.payment_date.set_value(self.payment_date_entry.get())
        self.current_receipt.note.set_value(self.note_entry.get("1.0", tk.END).strip())
        self.current_receipt.aux_item_text.set_value(self.aux_item_text_entry.get().strip())
        self.current_receipt.deposit_invoice_number.set_value(self.deposit_invoice_number_entry.get().strip())
        self.current_receipt.account_transfer_flag.set_value(self.account_transfer_flag_var.get())

        aux_amount = self.validator.parse_optional_non_negative_int(self.aux_item_amount_entry.get(), "Pomocná položka (Kč)")
        if aux_amount is None:
            return False

        deposit_amount = self.validator.parse_optional_non_negative_int(self.deposit_amount_entry.get(), "Záloha (Kč)")
        if deposit_amount is None:
            return False

        self.current_receipt.aux_item_amount.set_value(aux_amount)
        self.current_receipt.deposit_amount.set_value(deposit_amount)
        self.refresh_total_and_balance()
        return True

        

    def print_button_click_handler(self):
        """Handle the print button click event"""
        # Validate form
        validation_ok = self.validator.validate_customer_data(
            self.client_name_entry.get(),
            self.document_id_entry.get(),
            self.client_address_entry.get(),
            self.payment_date_entry.get()
        )
        
        if not validation_ok:
            return
        
        # preventivni prenacteni formulare do receipt objektu
        if not self.sync_form_to_receipt():
            return

        # Save form content
        self.data_manager.save_receipt(self.current_receipt)
        # self.data_manager.create_export()
        self.render_pdf_image(self.current_receipt)
        
        # Print receipt
        printer_manager = ReceiptPrinterManager()

        print_ok = printer_manager.print_receipt(self.current_receipt)
        if print_ok:
            self.disable_form_fields()

        try:
            printer_manager.close()
        except Exception as e:
            print( f"Nepodařilo se zavřít tiskárnu: {e}")

    def save_button_click_handler(self):
        """Handle the save button click event"""
        # Validate form
        validation_ok = self.validator.validate_customer_data(
            self.client_name_entry.get(),
            self.document_id_entry.get(),
            self.client_address_entry.get(),
            self.payment_date_entry.get()
        )

        if not validation_ok:
            return
        
        # preventivni prenacteni formulare do receipt objektu
        if not self.sync_form_to_receipt():
            return
            
        # Save form content
        self.data_manager.save_receipt(self.current_receipt)
        #self.data_manager.create_export()
        self.render_pdf_image(self.current_receipt)
        
        # Disable form fields after saving
        self.disable_form_fields()

    def export_button_click_handler(self):
        """Handle the export button click event"""

        def request_password():
            """Request password for export"""
            password = tk.simpledialog.askstring("Export", "Zadejte heslo pro export dat:", show='*')
            if not password:
                messagebox.showerror("Chyba", "Export zrušen. Heslo nebylo zadáno.")
                return None
            return password
        
        def calculate_password_hash(password):
            """Calculate a hash of the password for export"""
            import hashlib
            return hashlib.sha256(password.encode()).hexdigest()

        password = request_password()
        password_hash = calculate_password_hash(password)

        stored_password_hash = self.config.get("export_password_hash")
        if password_hash != stored_password_hash:
            messagebox.showerror("Chyba", "Zadané heslo je nesprávné. Export dat nebude proveden.")
            return
        
        self.data_manager.create_export()
        messagebox.showinfo("Export dokončen", "Data byla úspěšně exportována.")


    def create_new_receipt(self):
        """Create empty receipt"""
        self.current_receipt.erase()
        
        # Get new receipt number
        new_receipt_nr = self.data_manager.get_next_receipt_number()
        
        # Set the new receipt number
        self.current_receipt.receipt_nr.set_value(str(new_receipt_nr))
        self.receipt_number_var.set(str(new_receipt_nr))
        self.receipt_nr_to_edit_entry.delete(0, tk.END)
        
        self.enable_form_fields()

        self.update_form()
        #self.client_name_entry.focus_set()


    def get_edit_receipt_nr(self):
        """Load a receipt by its number for editing"""
        receipt_nr = self.receipt_nr_to_edit_entry.get()

        if not self.validator.validate_receipt_number(receipt_nr):
            return
        
        self.current_receipt.erase()    
        self.current_receipt.receipt_nr.set_value(str(receipt_nr))
        self.enable_form_fields()
        
        if self.data_manager.load_receipt(self.current_receipt, receipt_nr):
            self.update_form()

    def update_form(self):
        """Update UI elements after loading a receipt"""

        #print(f"\nrendering receipt content:\n {str(self.current_receipt)}")

        # Update basic receipt information
        self.receipt_number_var.set(self.current_receipt.receipt_nr.value)
        
        # Update customer information fields
        self.client_name_entry.delete(0, tk.END)
        self.client_name_entry.insert(0, self.current_receipt.customer_name.value)
        #print(f"Updating customer name: `{self.current_receipt.customer_name.value}`")
        if self.current_receipt.customer_name.value == "":
            self.client_name_entry.insert(0, self.current_receipt.backup_customer_name)
        
        self.document_id_entry.delete(0, tk.END)
        self.document_id_entry.insert(0, self.current_receipt.document_id.value)
        
        self.client_address_entry.delete(0, tk.END)
        self.client_address_entry.insert(0, self.current_receipt.customer_address.value)
        
        self.payment_date_entry.delete(0, tk.END)
        self.payment_date_entry.insert(0, self.current_receipt.payment_date.value)
        
        self.note_entry.delete("1.0", tk.END)
        self.note_entry.insert("1.0", self.current_receipt.note.value)
        self.aux_item_text_entry.delete(0, tk.END)
        self.aux_item_text_entry.insert(0, self.current_receipt.aux_item_text.value)
        self.aux_item_amount_entry.delete(0, tk.END)
        self.aux_item_amount_entry.insert(0, str(self.current_receipt.aux_item_amount.get_value()))
        self.deposit_invoice_number_entry.delete(0, tk.END)
        self.deposit_invoice_number_entry.insert(0, self.current_receipt.deposit_invoice_number.value)
        self.deposit_amount_entry.delete(0, tk.END)
        self.deposit_amount_entry.insert(0, str(self.current_receipt.deposit_amount.get_value()))
        self.account_transfer_flag_var.set(self.current_receipt.account_transfer_flag.get_value())

        # Update receipt items
        for item in self.current_receipt:
            if hasattr(item, 'form_pointer_count'):
                item.form_pointer_count.delete(0, tk.END)
                item.form_pointer_count.insert(0, item.count)

            if hasattr(item, 'form_pointer_days'):
                item.form_pointer_days.delete(0, tk.END)
                item.form_pointer_days.insert(0, item.day_count)

            item.calculate_price() 
            if hasattr(item, 'form_pointer_total'):
                item.form_pointer_total.set(item.total_price.get())

        # Update total price
        self.refresh_total_and_balance()

    def create_form(self):
        """Create the visual form for data input"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding=8)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Set larger font size for the entire application
        font_size = 12
        default_font = ('Helvetica', font_size)  # Increase from default (typically 9 or 10)
        self.ui_renderer.bold_font = ('Helvetica', font_size, 'bold')  # Update bold font too

        # Apply font to all widget types
        self.root.option_add("*Font", default_font)
        
        # Configure ttk styles with the custom font
        style = ttk.Style()
        style.configure("TButton", font=default_font)
        style.configure("TLabel", font=default_font)
        style.configure("TEntry", font=default_font)
        style.configure("TFrame", font=default_font)
        

        # Receipt number row
        self.receipt_number_row = ttk.Frame(main_frame)
        self.receipt_number_row.pack(fill=tk.X, pady=(0, 5))
        self.receipt_number_row.grid_columnconfigure(0, weight=1)
        
        ttk.Button(self.receipt_number_row, text="Nový doklad", command=self.create_new_receipt, ).grid(row=0, column=0, padx=5, sticky="w" )
        ttk.Button(self.receipt_number_row, text="Upravit doklad", command=self.get_edit_receipt_nr).grid(row=0, column=1, padx=5, sticky="w")
        self.receipt_nr_to_edit_entry = ttk.Entry(self.receipt_number_row, width=10)
        self.receipt_nr_to_edit_entry.grid(row=0, column=2, padx=5, sticky="w")
        self.receipt_nr_to_edit_entry.bind("<FocusIn>", lambda event: self.receipt_nr_to_edit_entry.select_range(0, 'end'))
        
        ttk.Label(self.receipt_number_row, text="Číslo aktuálního dokladu:").grid(row=0, column=3, padx=5, sticky="e")
        self.receipt_number_var = StringVar()
        self.receipt_number_label = ttk.Label(self.receipt_number_row, textvariable=self.receipt_number_var)
        self.receipt_number_label.grid(row=0, column=4, padx=5, sticky="e")
        self.receipt_number_var.set(self.current_receipt.receipt_nr.value)

        # Client identification
        self.client_identification = ttk.Frame(main_frame)
        self.client_identification.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(self.client_identification, text="Jméno:").grid(row=0, column=0, padx=5, sticky="e")
        self.client_name_entry = ttk.Entry(self.client_identification, width=55)
        self.client_name_entry.grid(row=0, column=1, padx=5, sticky="w")
        self.client_name_entry.bind("<Leave>", self.update_customer_name)
        
        ttk.Label(self.client_identification, text=" Číslo OP nebo pasu:").grid(row=0, column=2, padx=5, sticky="e")
        self.document_id_entry = ttk.Entry(self.client_identification, width=24)
        self.document_id_entry.grid(row=0, column=3, padx=5, sticky="e")
        self.document_id_entry.bind("<Leave>", self.update_document_id)

        # Client address
        self.client_address_and_payment_dt_row = ttk.Frame(main_frame)
        self.client_address_and_payment_dt_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(self.client_address_and_payment_dt_row, text="Adresa:").grid(row=0, column=0, padx=5, sticky="e")
        self.client_address_entry = ttk.Entry(self.client_address_and_payment_dt_row, width=67)
        self.client_address_entry.grid(row=0, column=1, padx=5, sticky="w")
        self.client_address_entry.bind("<Leave>", self.update_customer_address)

        # Payment date
        #self.payment_date_row = ttk.Frame(main_frame)
        #self.payment_date_row.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(self.client_address_and_payment_dt_row, text="Datum platby:").grid(row=0, column=2, padx=5, sticky="e")
        self.payment_date_entry = ttk.Entry(self.client_address_and_payment_dt_row, width=18)
        self.payment_date_entry.grid(row=0, column=3, padx=5, sticky="w")
        current_date = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        self.payment_date_entry.insert(0, current_date)
        self.current_receipt.payment_date.set_value(current_date)
        self.payment_date_entry.bind("<Leave>", self.update_payment_date)

        # Note section
        self.note_row = ttk.Frame(main_frame)
        self.note_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(self.note_row, text="Poznámka:").grid(row=0, column=0, padx=5, sticky="e")
        self.note_entry = tk.Text(self.note_row, width=97, height=1, wrap=tk.WORD)
        self.note_entry.grid(row=0, column=1, padx=5, sticky="w")
        self.note_entry.bind("<Leave>", self.update_note)
        
        # Cabin accommodation section
        self.challet = self.ui_renderer.create_header_section(main_frame, "Ubytování v chatkách")
        self.ui_renderer.create_receipt_row(self.challet, self.current_receipt.challet_3plus_nights, 1, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.challet, self.current_receipt.challet_1_2_nights, 2, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.challet, self.current_receipt.bed_linen, 3, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.challet, self.current_receipt.extra_person_15plus, 4, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.challet, self.current_receipt.extra_person_6_14, 5, self.update_total_price)

        # Camping section
        self.camping = self.ui_renderer.create_header_section(main_frame, "Ubytování v kempu (stany, karavany)")
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_person_15plus, 1, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_person_6_14, 2, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_tent, 3, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_caravan, 4, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_trailer, 5, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_electric_hookup, 6, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.camping, self.current_receipt.camping_dog, 7, self.update_total_price)

        # Parking section
        self.parking = self.ui_renderer.create_header_section(main_frame, "Parkování")
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_car_parking_lot, 1, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_car_camping, 2, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_bike_camping, 3, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_bike_parking_lot, 4, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_bus, 5, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_caravan, 6, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.parking, self.current_receipt.parking_trailer, 7, self.update_total_price)

        # Municipality fee
        self.municipal_fee = self.ui_renderer.create_header_section(main_frame, "Rekreační poplatek obci a evidence osob")
        self.ui_renderer.create_receipt_row(self.municipal_fee, self.current_receipt.municipal_fee, 1, self.update_total_price)
        self.ui_renderer.create_receipt_row(self.municipal_fee, self.current_receipt.fee_free_persons, 2, self.update_total_price)


        # Auxiliary item and deposit section
        self.aux_deposit = self.ui_renderer.create_aux_header_section(main_frame, "Ostatní")

        ttk.Label(self.aux_deposit, text="Další služby:").grid(row=1, column=0, padx=5, sticky="w")
        self.aux_item_text_entry = ttk.Entry(self.aux_deposit, width=55)
        self.aux_item_text_entry.grid(row=1, column=1, padx=5, pady=1, sticky="w")
        self.aux_item_text_entry.bind("<Leave>", self.update_aux_item_text)

        self.aux_item_amount_entry = ttk.Entry(self.aux_deposit, width=10, justify='right')
        self.aux_item_amount_entry.grid(row=1, column=2, padx=5,  pady=1,sticky="e")
        self.aux_item_amount_entry.insert(0, "0")
        self.aux_item_amount_entry.bind("<Leave>", self.update_aux_item_amount)

        ttk.Label(self.aux_deposit, text="Číslo zálohové faktury a uhrazená záloha:").grid(row=2, column=0, padx=5, sticky="w")
        self.deposit_invoice_number_entry = ttk.Entry(self.aux_deposit, width=20, justify='right')                                                      
        self.deposit_invoice_number_entry.grid(row=2, column=1, padx=5, sticky="w")
        self.deposit_invoice_number_entry.bind("<Leave>", self.update_deposit_invoice_number)

        self.deposit_amount_entry = ttk.Entry(self.aux_deposit, width=10, justify='right')
        self.deposit_amount_entry.grid(row=2, column=2, padx=5, pady=1, sticky="e")
        self.deposit_amount_entry.insert(0, "0")
        self.deposit_amount_entry.bind("<Leave>", self.update_deposit_amount)

        # Total price row
        self.total_price_row = ttk.Frame(main_frame)
        self.total_price_row.pack(fill=tk.X, pady=(8, 5))
        self.total_price_row.grid_columnconfigure(0, weight=1)
        ttk.Label(self.total_price_row, text="QR platba", font=self.ui_renderer.bold_font, width=12).grid(row=0, column=0, padx=5, pady=1, sticky="e")
        self.account_transfer_flag_var = IntVar(value=self.current_receipt.account_transfer_flag.get_value())
        self.account_transfer_checkbutton = ttk.Checkbutton(
            self.total_price_row,
            variable=self.account_transfer_flag_var,
            command=self.update_account_transfer_flag,
        )
        self.account_transfer_checkbutton.grid(row=0, column=1, padx=(0, 20), pady=1, sticky="w")
        ttk.Label(self.total_price_row, text="Celkem Kč", font=self.ui_renderer.bold_font, width=15).grid(row=0, column=2, padx=5, pady=1, sticky="w")

        self.total_price_var = IntVar()
        self.total_price_var.set(self.current_receipt.get_total_price())
        self.total_price_label = ttk.Label(self.total_price_row, textvariable=self.total_price_var, font=self.ui_renderer.bold_font, width=8)
        self.total_price_label.grid(row=0, column=3, padx=3, pady=1, sticky="e")

        ttk.Label(self.total_price_row, text="Doplatek Kč", font=self.ui_renderer.bold_font, width=15).grid(row=1, column=2, padx=5, pady=1, sticky="w")
        self.balance_due_var = IntVar()
        self.balance_due_var.set(self.current_receipt.balance_due.get_value())
        self.balance_due_label = ttk.Label(self.total_price_row, textvariable=self.balance_due_var, font=self.ui_renderer.bold_font, width=8)
        self.balance_due_label.grid(row=1, column=3, padx=3, pady=1, sticky="e")

        # Print button
        self.button_row = ttk.Frame(main_frame)
        self.button_row.pack(fill=tk.X, pady=(1, 0))
        
        # Center the buttons by using a frame with grid
        center_frame = ttk.Frame(self.button_row)
        center_frame.pack(expand=True)
        
        self.print_button = ttk.Button(center_frame, text="Uložit a vytisknout", command=self.print_button_click_handler)        
        self.print_button.grid(row=0, column=0, padx=5)
        self.save_button = ttk.Button(center_frame, text="Pouze uložit", command=self.save_button_click_handler)        
        self.save_button.grid(row=0, column=1, padx=5)
        self.export_button = ttk.Button(center_frame, text="Export dat", command=self.export_button_click_handler)        
        self.export_button.grid(row=0, column=2, padx=5)
        #self.print_button = ttk.Button(main_frame, text="Uložit a vytisknout", command=self.print_button_click_handler)
        #self.print_button.pack(pady=(20, 0))        

        # Initially disable all fields until a receipt is created or loaded
        self.disable_form_fields()
        self.data_manager.create_backup()
        self.refocus_main_window()

##################################  PDF Renderer ########################################
    def get_receipt_dictionary(self) :
        """Converts a Receipt object to a dictionary for rendering"""
    
        def render_print_row(self, itm, ctx):
                """Render a single receipt item"""
                ctx[itm.template_code+"_cnt"] = itm.count
                ctx[itm.template_code+"_dCnt"] = itm.day_count
                ctx[itm.template_code+"_ttlP"] = itm.total_price.get()
                ctx["items"][itm.template_code] = {
                    "label": itm.label,
                    "price_label": itm.price_label,
                    "count": itm.count,
                    "day_count": itm.day_count,
                    "total_price": itm.total_price.get(),
                }


        receipt_dict = {"items": {}}
        # Hlavička dokladu
        receipt_dict["receiptNr"] = self.current_receipt.receipt_nr.value
        receipt_dict["customerName"] = self.current_receipt.customer_name.value
        receipt_dict["documentId"] = self.current_receipt.document_id.value
        receipt_dict["customerAddress"] = self.current_receipt.customer_address.value
        receipt_dict["paymentDate"] = self.current_receipt.payment_date.value
        receipt_dict["note"] = self.current_receipt.note.value
        receipt_dict["auxItemText"] = self.current_receipt.aux_item_text.value
        receipt_dict["auxItemAmount"] = self.current_receipt.aux_item_amount.get_value()
        receipt_dict["depositInvoiceNumber"] = self.current_receipt.deposit_invoice_number.value
        receipt_dict["depositAmount"] = self.current_receipt.deposit_amount.get_value()
        receipt_dict["balanceDue"] = self.current_receipt.balance_due.get_value()
        receipt_dict["account_transfer_flag"] = self.current_receipt.get_account_transfer_text()
        
        # Chatky
        render_print_row(self, itm=self.current_receipt.challet_3plus_nights, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.challet_1_2_nights, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.bed_linen, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.extra_person_15plus, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.extra_person_6_14, ctx=receipt_dict)

        # Ubytování v kempu (stany, karavany)
        render_print_row(self, itm=self.current_receipt.camping_person_15plus, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_person_6_14, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_person_5, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_tent, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_caravan, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_trailer, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_electric_hookup, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.camping_dog, ctx=receipt_dict)

        # Parkování
        render_print_row(self, itm=self.current_receipt.parking_car_parking_lot, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_car_camping, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_bike_camping, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_bike_parking_lot, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_bus, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_caravan, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.parking_trailer, ctx=receipt_dict)

        # Rekreační poplatek obci
        render_print_row(self, itm=self.current_receipt.municipal_fee, ctx=receipt_dict)
        render_print_row(self, itm=self.current_receipt.fee_free_persons, ctx=receipt_dict)

        # Celková cena
        receipt_dict["receiptTtlP"] = self.current_receipt.total_price.get_value()
        return receipt_dict

    def render_pdf_image(self, receipt: Receipt):
        """Vygeneruje PDF podobu dokladu pro archivaci podle HTML šablony (Jinja2)
        uložené v souboru podle klíče pdfTemplateLocation v config.json"""
        output_folder = Path(self.config.pdf_output_folder_single_docs)
        output_folder.mkdir(parents=True, exist_ok=True)

        output_file = output_folder / f"doklad_{receipt.receipt_nr.get_value().zfill(5)}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"

        renderer = ReceiptPdfRenderer(self.config.pdf_template_location)
        renderer.render_pdf(self.get_receipt_dictionary(), output_file)

        # Open the generated PDF in the default program
        os.startfile(str(output_file))
        
###########################################################         

if __name__ == "__main__":
    root = tk.Tk()
    app = ReceiptForm(root)
    root.mainloop()