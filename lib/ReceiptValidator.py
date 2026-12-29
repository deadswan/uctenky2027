from tkinter import messagebox

class ReceiptValidator:
    """Kontroluje doklad, nikoli přijetí peněz."""
    
    def validate_customer_data(self, name, document_id, address, payment_date):
        """Datum je povinný text na dokladu, nikoli ověřený okamžik platby."""
        if not name:
            messagebox.showerror("Chyba", "Vyplňte jméno plátce")
            return False
            
        if not document_id:
            messagebox.showerror("Chyba", "Vyplňte číslo OP nebo pasu")
            return False
            
        if not address:
            messagebox.showerror("Chyba", "Vyplňte adresu plátce")
            return False
            
        if not payment_date:
            messagebox.showerror("Chyba", "Vyplňte datum platby")
            return False
            
        return True
    
    def validate_receipt_number(self, receipt_nr):
        """Validates receipt number for editing"""
        if not receipt_nr:
            messagebox.showerror("Chyba", "Zadejte číslo dokladu pro úpravu")
            return False
        return True

    def parse_optional_non_negative_int(self, raw_value, field_label):
        """Parses optional integer field and validates non-negative values."""
        text = str(raw_value).strip()
        if not text:
            return 0

        try:
            value = int(text)
        except ValueError:
            messagebox.showerror("Chyba", f"Pole '{field_label}' musí obsahovat celé číslo")
            return None

        if value < 0:
            messagebox.showerror("Chyba", f"Pole '{field_label}' nesmí být záporné")
            return None

        return value