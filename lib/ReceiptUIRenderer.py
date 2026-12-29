import tkinter as tk
from tkinter import ttk, messagebox, StringVar, IntVar

class ReceiptUIRenderer:
    """Handles rendering UI elements for the receipt form"""
    
    def __init__(self):
        self.bold_font = ("Arial", 10, "bold")
    
    def create_header_section(self, parent, label):
        """Creates a header section in the form"""
        form_frame = ttk.Frame(parent, style="Custom.TFrame")
        style = ttk.Style()
        style.configure("Custom.TFrame", borderwidth=1, relief="solid")
        form_frame.pack(fill=tk.X, pady=(4, 1))

        ttk.Label(form_frame, text=label, font=self.bold_font, width=50).grid(row=0, column=0, padx=5, pady=1, sticky="w")
        ttk.Label(form_frame, text="", font=self.bold_font, width=7).grid(row=0, column=1, padx=5, pady=1, sticky="w")
        ttk.Label(form_frame, text="Počet", font=self.bold_font, width=15).grid(row=0, column=2, padx=5, pady=1, sticky="e")
        ttk.Label(form_frame, text="Počet dní/nocí", font=self.bold_font, width=15).grid(row=0, column=3, padx=5, pady=1, sticky="e")
        ttk.Label(form_frame, text="Celkem Kč", font=self.bold_font, width=10).grid(row=0, column=4, padx=0, pady=1, sticky="e")

        return form_frame
    
    def create_aux_header_section(self, parent, label):
        """Creates a header section in the form"""
        form_frame = ttk.Frame(parent, style="Custom.TFrame")
        style = ttk.Style()
        style.configure("Custom.TFrame", borderwidth=1, relief="solid")
        form_frame.pack(fill=tk.X, pady=(4, 1))

        ttk.Label(form_frame, text=label, font=self.bold_font, width=32).grid(row=0, column=0, padx=5, pady=1, sticky="w")
        ttk.Label(form_frame, text="", font=self.bold_font, width=2).grid(row=0, column=1, padx=5, pady=1, sticky="w")
        ttk.Label(form_frame, text="Kč", font=self.bold_font, width=5).grid(row=0, column=2, padx=0, pady=1, sticky="e")

        return form_frame

    def create_receipt_row(self, parent, row_object, row_number, update_callback):
        """Creates a row for a receipt item"""
        def on_count_focus_out(event):
            try:
                count_value = int(row_object_count.get())
                row_object.set_count(count_value)
                row_object.calculate_price()
                row_object_total_var.set(row_object.total_price.get())
                update_callback()
            except ValueError:
                messagebox.showerror("Chyba", "Pole může obsahovat pouze čísla")
                row_object_count.focus()

        ttk.Label(parent, text=row_object.label).grid(row=row_number, column=0, padx=5, pady=1, sticky="w")
        ttk.Label(parent, text=row_object.price_label, font=self.bold_font).grid(row=row_number, column=1, padx=5, pady=1, sticky="e")
        
        row_object_count = ttk.Entry(parent, width=14, justify='right')
        row_object_count.grid(row=row_number, column=2, padx=5, pady=1, sticky="w")
        row_object_count.insert(0, row_object.count)
        row_object_count.bind("<FocusIn>", lambda event: row_object_count.select_range(0, 'end'))
        row_object_count.bind("<FocusOut>", on_count_focus_out)
        row_object.form_pointer_count = row_object_count

        def on_days_focus_out(event):
            try:
                days_value = int(row_object_days.get())
                row_object.set_day_count(days_value)
                row_object.calculate_price()
                row_object_total_var.set(row_object.total_price.get())
                update_callback()
            except ValueError:
                messagebox.showerror("Chyba", "Pole může obsahovat pouze čísla")
                row_object_days.focus()

        row_object_days = ttk.Entry(parent, width=14, justify='right')
        row_object_days.grid(row=row_number, column=3, padx=5, pady=1, sticky="w")
        row_object_days.insert(0, row_object.day_count)
        row_object_days.bind("<FocusIn>", lambda event: row_object_days.select_range(0, 'end'))
        row_object_days.bind("<FocusOut>", on_days_focus_out)
        row_object.form_pointer_days = row_object_days
        
        row_object_total_var = IntVar()
        row_object_total_var.set(row_object.total_price.get())
        row_object_total_label = ttk.Label(parent, textvariable=row_object_total_var)
        row_object_total_label.grid(row=row_number, column=4, padx=5, pady=1, sticky="e")
        row_object.form_pointer_total = row_object_total_var