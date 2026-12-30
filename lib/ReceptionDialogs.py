"""Výsledky jednotlivých kroků recepce a výběr částek k vrácení."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from .FiscalStore import OutboxItem
from .Payment import Payment
from .PaymentOperations import RefundBalance


def czk(value: int) -> str:
    return f"{value:,} Kč".replace(",", " ")


def method_label(method: str) -> str:
    return {"cash": "Hotovost", "qr": "QR na recepci"}[method]


class ReceptionResults(ttk.Frame):
    """Výsledky deníku se obnovují z SQLite, výstupy platí pro aktuální pokus."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, padding=(4, 3))
        self.document = tk.StringVar(self)
        self.payment = tk.StringVar(self)
        self.pdf = tk.StringVar(self)
        self.printer = tk.StringVar(self)
        self.eet = tk.StringVar(self)
        for column, value in enumerate(
            (self.document, self.payment, self.pdf, self.printer)
        ):
            self.columnconfigure(column, weight=1, uniform="results")
            ttk.Label(self, textvariable=value, wraplength=235).grid(
                row=0, column=column, sticky="nw"
            )
        ttk.Label(self, textvariable=self.eet, wraplength=960).grid(
            row=1, column=0, columnspan=4, sticky="w"
        )

    def reset_outputs(self) -> None:
        self.pdf.set("PDF: —")
        self.printer.set("Tisk: —")

    def show_journal(
        self, payments: tuple[Payment, ...] | None, sales: tuple[OutboxItem, ...]
    ) -> None:
        if payments is None:
            self.payment.set("Platbu nelze ověřit")
            self.eet.set("EET nelze ověřit – vyžaduje zásah")
            return
        if not payments:
            self.payment.set("Bez platby na recepci")
            self.eet.set("EET: bez tržby")
            return
        self.payment.set(
            "Vratka uložena" if payments[-1].kind == "refund" else "Platba uložena"
        )
        states = {item.state for item in sales}
        labels = {
            "rejected": "EET vyžaduje zásah – odmítnuto",
            "uncertain": "EET čeká – výsledek nejistý",
            "retry": "EET čeká na opakování",
            "sending": "EET čeká na odpověď",
            "pending": "EET čeká na odeslání",
            "warning": "EET potvrzeno s varováním",
            "confirmed": "EET potvrzeno",
        }
        messages = [label for state, label in labels.items() if state in states]
        linked = {item.sale.payment_id for item in sales if item.part == "payment"}
        if any(p.eet_amount_czk and p.payment_id not in linked for p in payments):
            messages.insert(0, "EET vyžaduje zásah – chybí tržba")
        self.eet.set("  |  ".join(messages) or "EET: bez tržby")

    def output_notice(self) -> str:
        return f"{self.payment.get()}. {self.eet.get()}.\n"


class RefundDialog(simpledialog.Dialog):
    """Částky se zadávají kladně, znaménko přidá až příkaz k vratce."""

    result: tuple[Payment, int, int] | None

    def __init__(
        self,
        parent: tk.Misc,
        options: tuple[RefundBalance, ...],
        proposed_amount: int,
        proposed_fee: int,
    ) -> None:
        self.options = options
        self.amount = tk.StringVar(parent)
        self.fee = tk.StringVar(parent, "0")
        if len(options) == 1 and proposed_amount > 0:
            self.amount.set(str(proposed_amount))
            self.fee.set(str(proposed_fee))
        super().__init__(parent, "Vrátit platbu – opravný doklad")

    def body(self, master: tk.Misc) -> ttk.Entry:
        ttk.Label(master, text="Původní inkaso a dosud nevrácená část:").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.original = ttk.Combobox(
            master,
            state="readonly",
            width=80,
            values=[
                f"{o.original.paid_at:%d.%m.%Y %H:%M:%S} | "
                f"{method_label(o.original.method)} {czk(o.original.amount_czk)} | "
                f"zbývá {czk(o.total_czk)}, obec {czk(o.fee_czk)}"
                for o in self.options
            ],
        )
        self.original.current(0)
        self.original.grid(row=1, column=0, columnspan=2, pady=6)
        ttk.Label(master, text="Vrátit celkem (Kč):").grid(row=2, column=0, sticky="w")
        amount = ttk.Entry(master, textvariable=self.amount, justify="right")
        amount.grid(row=2, column=1, sticky="e")
        ttk.Label(master, text="Z toho poplatek obci (Kč):").grid(
            row=3, column=0, sticky="w"
        )
        ttk.Entry(master, textvariable=self.fee, justify="right").grid(
            row=3, column=1, sticky="e"
        )
        ttk.Button(
            master, text="Vyplnit celý zůstatek", command=self.fill_remaining
        ).grid(row=4, column=1, sticky="e", pady=6)
        ttk.Label(
            master,
            text="Pro částečnou vratku nejprve upravte položky dokladu bez uložení.\n"
            "Při úplném stornu bez externí zálohy se položky vynulují automaticky.",
        ).grid(row=5, column=0, columnspan=2, sticky="w")
        return amount

    def buttonbox(self) -> None:
        buttons = ttk.Frame(self)
        buttons.pack(pady=8)
        ttk.Button(buttons, text="Pokračovat", command=self.ok).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(buttons, text="Zrušit", command=self.cancel).pack(side=tk.LEFT)
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)

    def fill_remaining(self) -> None:
        selected = self.options[self.original.current()]
        self.amount.set(str(selected.total_czk))
        self.fee.set(str(selected.fee_czk))

    def validate(self) -> bool:
        selected = self.options[self.original.current()]
        try:
            amount, fee = int(self.amount.get()), int(self.fee.get())
        except ValueError:
            messagebox.showerror(
                "Vratka", "Obě částky zadejte v celých Kč.", parent=self
            )
            return False
        try:
            selected.validate(amount, fee)
        except ValueError as error:
            messagebox.showerror("Vratka", str(error), parent=self)
            return False
        self.result = selected.original, amount, fee
        return True
