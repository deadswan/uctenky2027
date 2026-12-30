import tkinter as tk
from collections.abc import Iterable
from tkinter import ttk, messagebox, IntVar

from .ReceiptItem import ReceiptItem

class ReceiptUIRenderer:
    """Handles rendering UI elements for the receipt form"""
    
    def __init__(self):
        self.bold_font: tuple[str, int, str] = ("Arial", 10, "bold")

    @staticmethod
    def create_scrollable_body(root: tk.Misc) -> ttk.Frame:
        """Položky lze posouvat, zatímco částky a akce zůstávají na obrazovce."""
        holder = ttk.Frame(root)
        holder.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(holder, highlightthickness=0, width=1, height=1)
        scroll = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        body = ttk.Frame(canvas, padding=(4, 4))
        window = canvas.create_window(0, 0, anchor=tk.NW, window=body)

        def resize(_event: tk.Event) -> None:
            canvas.itemconfigure(window, width=max(canvas.winfo_width(), body.winfo_reqwidth()))
            canvas.configure(scrollregion=canvas.bbox("all"))

        def scroll_to_field(event: tk.Event) -> None:
            widget = event.widget
            if not str(widget).startswith(f"{body}."):
                return
            top = widget.winfo_rooty() - canvas.winfo_rooty()
            bottom = top + widget.winfo_height() - canvas.winfo_height()
            if top < 0 or bottom > 0:
                offset = top if top < 0 else bottom
                canvas.yview_moveto((canvas.canvasy(0) + offset) / max(body.winfo_height(), 1))

        body.bind("<Configure>", resize)
        canvas.bind("<Configure>", resize)
        root.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-int(e.delta / 120), "units"), add="+")
        root.bind("<FocusIn>", scroll_to_field, add="+")
        return body
    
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

    @staticmethod
    def _read_quantity(entry: ttk.Entry) -> int | None:
        try:
            return int(entry.get())
        except ValueError:
            messagebox.showerror("Chyba", "Pole může obsahovat pouze čísla")
            entry.focus_set()
            return None

    def sync_rows(self, items: Iterable[ReceiptItem]) -> bool:
        """Převezme změny až po kontrole všech zadaných počtů a dní."""
        changes = []
        for item in items:
            count = self._read_quantity(item.form_pointer_count)
            if count is None:
                return False
            days = self._read_quantity(item.form_pointer_days)
            if days is None:
                return False
            if (count, days) != (item.count, item.day_count):
                changes.append((item, count, days))

        for item, count, days in changes:
            item.set_count(count)
            item.set_day_count(days)
            item.calculate_price()
            item.form_pointer_total.set(item.total_price.get())
        return True

    def create_receipt_row(self, parent, row_object, row_number, update_callback):
        """Creates a row for a receipt item"""
        def on_row_focus_out(_event):
            if self.sync_rows((row_object,)):
                update_callback()

        ttk.Label(parent, text=row_object.label).grid(row=row_number, column=0, padx=5, pady=1, sticky="w")
        ttk.Label(parent, text=row_object.price_label, font=self.bold_font).grid(row=row_number, column=1, padx=5, pady=1, sticky="e")
        
        row_object_count = ttk.Entry(parent, width=14, justify='right')
        row_object_count.grid(row=row_number, column=2, padx=5, pady=1, sticky="w")
        row_object_count.insert(0, row_object.count)
        row_object_count.bind("<FocusIn>", lambda event: row_object_count.select_range(0, 'end'))
        row_object_count.bind("<FocusOut>", on_row_focus_out)
        row_object.form_pointer_count = row_object_count

        row_object_days = ttk.Entry(parent, width=14, justify='right')
        row_object_days.grid(row=row_number, column=3, padx=5, pady=1, sticky="w")
        row_object_days.insert(0, row_object.day_count)
        row_object_days.bind("<FocusIn>", lambda event: row_object_days.select_range(0, 'end'))
        row_object_days.bind("<FocusOut>", on_row_focus_out)
        row_object.form_pointer_days = row_object_days
        
        row_object_total_var = IntVar()
        row_object_total_var.set(row_object.total_price.get())
        row_object_total_label = ttk.Label(parent, textvariable=row_object_total_var)
        row_object_total_label.grid(row=row_number, column=4, padx=5, pady=1, sticky="e")
        row_object.form_pointer_total = row_object_total_var