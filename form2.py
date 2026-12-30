import argparse
import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, StringVar, IntVar, simpledialog
import sys
from contextlib import closing
from pathlib import Path
from datetime import datetime
from tempfile import TemporaryDirectory
from uuid import uuid4

from jinja2 import TemplateError

sys.path.append(str(Path(__file__).parent))

from lib.FiscalStore import OutboxItem, RegisterIdentity, outbox_for_case
from lib.Payment import Payment, ReceiptLink, calculate_eet_amount, validate_deposit
from lib.PaymentOperations import RecordedPayment, RefundBalance, validate_refund_document
from lib.PaymentStore import PaymentRequest, correct_sale, payments_for
from lib.ReceptionDialogs import ReceptionResults, RefundDialog, czk, method_label
from lib.Receipt import Receipt
from lib.Config import Config, RECEIPT_COUNTER_FILE
from lib.ReceiptDataManager import ReceiptDataManager
from lib.ReceiptUIRenderer import ReceiptUIRenderer
from lib.ReceiptPrinterManager import PrintResult, ReceiptPrinterManager
from lib.ReceiptValidator import ReceiptValidator
from lib.ReceiptPdfRenderer import ReceiptPdfRenderer
from lib.SeasonDatabase import connect, create_database, sync_receipt_counter


def payment_time() -> datetime:
    return datetime.now().astimezone()


class TrainingConfig:
    """Nácvik nepoužije provozní konfiguraci, čítače ani výstupní adresáře."""

    def __init__(self, directory: Path) -> None:
        self.database_environment = "playground"
        self.main_db_file = directory / "nacvik.db"
        self.backup_folder = directory / "zalohy"
        self.pdf_output_folder_single_docs = directory / "pdf"
        self.pdf_template_location = Path(__file__).resolve().parent / "template" / "receiptTemplate.html"
        create_database(self.main_db_file, first_receipt=7, width=3, environment=self.database_environment)


class ReceiptForm:
    def __init__(
        self, root, *, register: RegisterIdentity | None = None, training_dir: Path | None = None
    ):
        self.root = root
        self.training = training_dir is not None
        self.config: Config | TrainingConfig
        self.register: RegisterIdentity | None
        if training_dir is not None:
            if register is not None:
                raise ValueError("Nácvik nepřebírá identitu pokladny.")
            self.config = TrainingConfig(training_dir)
            self.register = RegisterIdentity("playground", "CZ00000019", "11", "NACVIK")
            self.root.title("NÁCVIK – Účtenky – bez odesílání")
        else:
            self.config = Config()
            self.register = register
            self.root.title("Účtenky – recepce")
        self.current_receipt = Receipt()
        self.current_receipt.receipt_nr.set_value("0")
        self.data_manager = ReceiptDataManager(self.config)
        self.playground = self.data_manager.playground
        if self.data_manager.register is not None:
            if self.register is not None:
                raise ValueError("Konfigurovanou identitu nelze přepsat při startu.")
            self.register = self.data_manager.register
        if self.register is not None and self.register.environment != self.data_manager.environment:
            raise ValueError("Identita a databáze pokladny patří jinému prostředí.")
        if not self.training:
            sync_receipt_counter(
                self.data_manager.db_path,
                counter_file=getattr(self.config, "receipt_counter_file", RECEIPT_COUNTER_FILE),
                environment=self.data_manager.environment,
            )
        self.ui_renderer = ReceiptUIRenderer()
        self.validator = ReceiptValidator()
        self._payment_busy = False
        self._payments: tuple[Payment, ...] | None = ()
        self._refund_options: tuple[RefundBalance, ...] = ()
        self._sales: tuple[OutboxItem, ...] = ()
        
        self.create_form()

    def _prepare_training_example(self) -> None:
        """Rozpracovaný příklad A06 bez předvolby způsobu či potvrzení platby."""
        self.create_new_receipt()
        receipt = self.current_receipt
        if receipt.receipt_nr.get_value() == "0":
            return
        receipt.customer_name.set_value("Cvičný host")
        receipt.customer_address.set_value("Testov 1")
        receipt.document_id.set_value("TEST-007")
        receipt.challet_3plus_nights.set_count(1)
        receipt.challet_3plus_nights.set_day_count(3)
        receipt.municipal_fee.set_count(2)
        receipt.municipal_fee.set_day_count(3)
        receipt.calculate_items_price()
        receipt.calculate_total_price()
        self.update_form()
    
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

    def _reset_deposit_verification(self, *_args: str) -> None:
        self.deposit_verified_var.set(False)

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
        self._show_payment_summary()
        self._update_payment_actions()

    def _validate_deposit(self) -> None:
        receipt = self.current_receipt
        validate_deposit(
            total_czk=receipt.get_total_price(),
            municipal_fee_czk=receipt.municipal_fee.total_price.get(),
            deposit_invoice_number=receipt.deposit_invoice_number.get_value(),
            deposit_amount_czk=receipt.deposit_amount.get_value(),
            deposit_verified=self.deposit_verified_var.get(),
        )

    def _show_payment_summary(self) -> None:
        receipt = self.current_receipt
        self.balance_caption.configure(text="Dle dokladu Kč" if self._payments else "Doplatek Kč")
        if self._payments is None:
            self.payment_summary_var.set("Stav plateb nelze ověřit. Načtěte doklad znovu.")
        elif self._payments:
            paid = sum(p.amount_czk for p in self._payments)
            fee = sum(p.municipal_fee_czk for p in self._payments)
            self.payment_summary_var.set(
                f"Na recepci: {czk(paid)}   Obec: {czk(fee)}   Pro EET: {czk(paid - fee)}"
            )
        elif receipt.receipt_nr.get_value() == "0":
            self.payment_summary_var.set("")
        else:
            amount = receipt.balance_due.get_value()
            fee = receipt.municipal_fee.total_price.get()
            try:
                self._validate_deposit()
                fiscal = calculate_eet_amount(amount, fee)
            except ValueError as error:
                self.payment_summary_var.set(str(error))
            else:
                if not amount:
                    self.payment_summary_var.set("Bez doplatku – jen doklad, bez inkasa a EET.")
                    return
                self.payment_summary_var.set(
                    f"Uhrazeno předem: {czk(receipt.deposit_amount.get_value())}   "
                    f"Obec: {czk(fee)}   Pro EET: {czk(fiscal)}"
                )

    def _restore_payments(self) -> None:
        case_id = self.current_receipt.case_id
        self._payments = ()
        self._sales = ()
        if case_id is not None:
            try:
                with closing(connect(
                    self.data_manager.db_path, environment=self.data_manager.environment
                )) as db:
                    db.execute("BEGIN")
                    self._payments = payments_for(db, case_id)
                    self._sales = outbox_for_case(db, case_id)
            except (sqlite3.Error, ValueError) as error:
                self._payments = None
                messagebox.showerror("Nelze ověřit platby", str(error), parent=self.root)
        if self._payments:
            self.payment_method_var.set(self._payments[0].method)
        movements = self._payments or ()
        self._refund_options = tuple(
            balance for p in movements if p.kind == "collection"
            if (balance := RefundBalance.remaining(p, movements)).total_czk > 0
        )
        self.results.show_journal(self._payments, self._sales)
        if self._correction_target() is not None:
            self.results.eet.set(self.results.eet.get() + "  |  Částka vyžaduje opravu")
        self._show_payment_summary()
        self._update_payment_actions()

    def _correction_target(self) -> tuple[OutboxItem, Payment] | None:
        """Opravuje se doložený nesoulad s inkasem, nikoli částka přepsaná na formuláři."""
        if not self._payments:
            return None
        corrected = {item.sale.original_number for item in self._sales}
        for item in self._sales:
            if (
                item.part != "payment" or item.register != self.register
                or item.state not in ("confirmed", "warning")
                or item.sale.porad_cis in corrected
            ):
                continue
            for payment in self._payments:
                if (
                    payment.kind == "collection" and payment.payment_id == item.sale.payment_id
                    and payment.eet_amount_czk > 0 and payment.eet_amount_czk != item.sale.amount_czk
                ):
                    return item, payment
        return None

    def update_total_price(self):
        self.refresh_total_and_balance()
    
    def _set_inputs_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.copy_button.configure(
            state="normal" if self.current_receipt.version_id is not None else "disabled"
        )
        for field in (
            self.client_name_entry,
            self.document_id_entry,
            self.client_address_entry,
            self.payment_date_entry,
            self.note_entry,
            self.aux_item_text_entry,
            self.aux_item_amount_entry,
            self.deposit_invoice_number_entry,
            self.deposit_amount_entry,
            self.deposit_verified_check,
        ):
            field.configure(state=state)
        for item in self.current_receipt:
            item.form_pointer_count.configure(state=state)
            item.form_pointer_days.configure(state=state)
        self._update_payment_actions()

    def _update_payment_actions(self) -> None:
        active = self.register is not None and not self._payment_busy
        opened = self.current_receipt.receipt_nr.get_value() != "0"
        receipt = self.current_receipt
        no_balance = receipt.balance_due.get_value() == 0 and (
            receipt.version_id is not None or receipt.deposit_amount.get_value() > 0
        )
        can_collect = active and self._payments == () and opened and not no_balance
        self.refund_button.configure(
            state="normal" if active and self._payments and self._refund_options else "disabled"
        )
        self.correct_button.configure(
            state="normal" if active and self._correction_target() is not None else "disabled"
        )
        for button in (self.accept_button, self.accept_print_button):
            button.configure(state="normal" if can_collect else "disabled")
        for option in (self.cash_option, self.qr_option):
            option.configure(
                state="normal" if opened and not self._payment_busy and self._payments == () else "disabled"
            )

    def disable_form_fields(self):
        """Disable all input fields in the form"""
        self._set_inputs_enabled(False)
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
        self._set_inputs_enabled(True)
        self.print_button.config(state="normal")
        self.save_button.config(state="normal")
        self.refocus_main_window()

    def sync_form_to_receipt(self) -> bool:
        """Synchronize form values to receipt object"""
        if not self.ui_renderer.sync_rows(self.current_receipt):
            return False

        self.current_receipt.customer_name.set_value(self.client_name_entry.get())
        self.current_receipt.document_id.set_value(self.document_id_entry.get())
        self.current_receipt.customer_address.set_value(self.client_address_entry.get())
        self.current_receipt.payment_date.set_value(self.payment_date_entry.get())
        self.current_receipt.note.set_value(self.note_entry.get("1.0", tk.END).strip())
        self.current_receipt.aux_item_text.set_value(self.aux_item_text_entry.get().strip())
        self.current_receipt.deposit_invoice_number.set_value(self.deposit_invoice_number_entry.get().strip())
        method = self.payment_method_var.get()
        if method in ("cash", "qr") and self._payments == ():
            self.current_receipt.account_transfer_flag.set_value(int(method == "qr"))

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

    def print_button_click_handler(self) -> None:
        self._save_receipt(with_print=True)

    def save_button_click_handler(self) -> None:
        self._save_receipt(with_print=False)

    def _load_saved_receipt(self) -> Receipt | None:
        """Pro výstupy načte přesnou verzi bez zásahu do rozepsaného dokladu."""
        version_id = self.current_receipt.version_id
        if version_id is None:
            messagebox.showerror("Výstup dokladu", "Nejdříve uložte nebo načtěte doklad.")
            return None
        snapshot = Receipt()
        number = self.current_receipt.receipt_nr.get_value()
        if not self.data_manager.load_receipt(snapshot, number, version_id=version_id):
            return None
        return snapshot

    def copy_button_click_handler(self) -> None:
        """Vytiskne uloženou verzi, nikoli neuložené změny ve formuláři."""
        snapshot = self._load_saved_receipt()
        if snapshot is not None:
            self._print_saved_receipt(snapshot)
        else:
            self.results.printer.set("Tisk neproveden")

    def _save_receipt(self, *, with_print: bool) -> None:
        """Obě tlačítka ověří a uloží tentýž doklad právě jednou."""
        if self.save_button.instate(["disabled"]):
            return
        if not self._prepare_receipt():
            return
        if self.data_manager.save_receipt(self.current_receipt):
            self._finish_receipt(with_print=with_print)
        else:
            self.results.document.set("Změny neuloženy")

    def _prepare_receipt(self) -> bool:
        if not self.validator.validate_customer_data(
            self.client_name_entry.get(),
            self.document_id_entry.get(),
            self.client_address_entry.get(),
            self.payment_date_entry.get(),
        ):
            return False
        if not self.sync_form_to_receipt():
            return False
        try:
            self._validate_deposit()
        except ValueError as error:
            messagebox.showerror("Prověřte vyúčtování", str(error), parent=self.root)
            return False
        return True

    def _finish_receipt(self, *, with_print: bool, adjustment: ReceiptLink | None = None) -> None:
        """Výstupy jsou až za hranicí potvrzeného zápisu."""
        self.results.reset_outputs()
        if adjustment is not None:
            if not self.data_manager.load_receipt(
                self.current_receipt, adjustment.receipt_nr, version_id=adjustment.receipt_version_id
            ):
                self._payments = None
                self.results.document.set("Oprava uložena, načtěte znovu")
                self.results.show_journal(None, ())
                self._show_payment_summary()
                self.disable_form_fields()
                self.copy_button.configure(state="disabled")
                return
            self._set_inputs_enabled(True)
            self.update_form()
        else:
            self.receipt_number_var.set(self.current_receipt.receipt_nr.get_value())
            self.results.document.set("Doklad uložen")
            self._show_recorded_flag()
            self._restore_payments()
        self.disable_form_fields()
        snapshot = self._load_saved_receipt()
        if snapshot is None:
            self.results.pdf.set("PDF nevytvořeno")
            if with_print:
                self.results.printer.set("Tisk neproveden")
            return
        if not self.render_pdf_image(snapshot):
            if with_print:
                self.results.printer.set("Tisk neproveden – lze vytisknout kopii")
            return
        if with_print:
            self._print_saved_receipt(snapshot)

    def _record_payment(self, receipt: Receipt, request: PaymentRequest) -> RecordedPayment | None:
        try:
            return self.data_manager.save_with_payment(receipt, request)
        except (sqlite3.Error, ValueError, OverflowError) as error:
            try:
                saved = self.data_manager.recover_payment(receipt, request)
            except (sqlite3.Error, ValueError, OverflowError) as check_error:
                self._payments = None
                self.results.show_journal(None, ())
                self._show_payment_summary()
                messagebox.showerror(
                    "Nelze ověřit zápis",
                    f"{error}\n{check_error}\nNeopakujte pohyb peněz. Ověřte doklad v deníku.",
                    parent=self.root,
                )
                return None
            if saved is not None:
                return saved
            self._restore_payments()
            if self._payments is not None:
                if request.original_payment_id is not None:
                    self.results.payment.set("Vratka neuložena")
                elif not self._payments:
                    self.results.payment.set("Platba neuložena")
            messagebox.showerror(
                "Platbu nelze uložit",
                f"{error}\nPokud už byly peníze předány, neopakujte jejich předání.",
                parent=self.root,
            )
            return None

    def accept_payment(self, *, with_print: bool = False) -> None:
        """Obě volby inkasa provedou tentýž zápis, tisk se liší až po něm."""
        if self._payment_busy or self.accept_button.instate(["disabled"]):
            return
        if self.register is None or not self._prepare_receipt():
            return
        if self.current_receipt.balance_due.get_value() == 0:
            messagebox.showinfo(
                "Bez doplatku", "Nic nevybírejte. Použijte „Uložit doklad“ nebo „Uložit a vytisknout“.",
                parent=self.root,
            )
            return
        method = self.payment_method_var.get()
        if method not in ("cash", "qr"):
            messagebox.showerror("Přijmout platbu", "Zvolte způsob úhrady.", parent=self.root)
            return
        self._payment_busy = True
        self._update_payment_actions()
        try:
            receipt = self.current_receipt
            amount = receipt.balance_due.get_value()
            fee = receipt.municipal_fee.total_price.get()
            try:
                fiscal = calculate_eet_amount(amount, fee)
            except ValueError as error:
                messagebox.showerror("Prověřte vyúčtování", str(error), parent=self.root)
                return
            instruction = (
                "Potvrďte při převzetí peněz."
                if method == "cash"
                else "Potvrďte až při vydání příkazu hostem v bankovní aplikaci."
            )
            if self.training:
                instruction = "NÁCVIK – nepřevádějte skutečné peníze.\n" + instruction
            elif self.playground:
                instruction = "PLAYGROUND – pouze smyšlená platba.\n" + instruction
            if not messagebox.askokcancel(
                "Přijmout platbu",
                f"Právě přijímám: {czk(amount)} – {method_label(method)}\n\n"
                f"Cena pobytu: {czk(receipt.get_total_price())}\n"
                f"Uhrazeno předem: {czk(receipt.deposit_amount.get_value())}\n"
                f"Z toho pro obec: {czk(fee)}\n"
                f"Pro EET: {czk(fiscal)}\n\n{instruction}",
                parent=self.root, default=messagebox.CANCEL,
            ):
                return
            request = PaymentRequest(
                operation_key=uuid4(), register=self.register, amount_czk=amount,
                method="cash" if method == "cash" else "qr",
                paid_at=payment_time(),
                deposit_verified=self.deposit_verified_var.get(),
            )
            if self._record_payment(receipt, request) is not None:
                self._finish_receipt(with_print=with_print)
        finally:
            self._payment_busy = False
            self._update_payment_actions()

    def refund_payment(self) -> None:
        """Vrací se skutečně přijaté peníze, ne částka odhadnutá z dokladu."""
        if self._payment_busy or self.register is None or not self._payments or not self._refund_options:
            return
        if not self._prepare_receipt():
            return
        saved = self._load_saved_receipt()
        if saved is None:
            return
        receipt = self.current_receipt
        if (
            receipt.deposit_amount.get_value() != saved.deposit_amount.get_value()
            or receipt.deposit_invoice_number.get_value() != saved.deposit_invoice_number.get_value()
        ):
            messagebox.showerror("Vratka", "Externí zálohu nelze měnit vratkou.", parent=self.root)
            return
        self._payment_busy = True
        self._update_payment_actions()
        try:
            paid = sum(p.amount_czk for p in self._payments)
            municipal = sum(p.municipal_fee_czk for p in self._payments)
            selection = RefundDialog(
                self.root, self._refund_options, paid - receipt.balance_due.get_value(),
                municipal - receipt.municipal_fee.total_price.get(),
            ).result
            if selection is None:
                return
            original, amount, fee = selection
            if amount == paid and not saved.deposit_amount.get_value():
                # Úplné storno připravíme mimo rozepsaný formulář až do potvrzení.
                saved.cancel_charges()
                receipt = saved
            try:
                validate_refund_document(
                    self._payments, amount, fee, receipt.balance_due.get_value(),
                    receipt.municipal_fee.total_price.get(),
                )
            except ValueError as error:
                messagebox.showerror("Opravný doklad", str(error), parent=self.root)
                return
            if not messagebox.askokcancel(
                "Vrátit platbu",
                f"Doklad {original.receipt.receipt_nr} – {method_label(original.method)}\n"
                f"Původní platba: {czk(original.amount_czk)}\n"
                f"Právě vracím: {czk(amount)}, z toho pro obec {czk(fee)}\n"
                f"Pro EET: {czk(calculate_eet_amount(-amount, -fee))}\n"
                f"Cena po opravě: {czk(receipt.get_total_price())}\n\n"
                "Potvrďte při skutečném vrácení peněz původním způsobem.",
                parent=self.root, default=messagebox.CANCEL,
            ):
                return
            now = payment_time()
            receipt.payment_date.set_value(now.strftime("%d.%m.%Y %H:%M:%S"))
            request = PaymentRequest(
                operation_key=uuid4(), register=self.register, amount_czk=-amount,
                method=original.method, paid_at=now, original_payment_id=original.payment_id,
                refund_fee_czk=-fee,
            )
            result = self._record_payment(receipt, request)
            if result is not None:
                self._finish_receipt(with_print=False, adjustment=result.payment.receipt)
        finally:
            self._payment_busy = False
            self._update_payment_actions()

    def correct_fiscal_sale(self) -> None:
        target = self._correction_target()
        if self._payment_busy or target is None:
            return
        if not self._prepare_receipt():
            return
        saved = self._load_saved_receipt()
        if saved is None:
            return
        if saved.get_data_dict() != self.current_receipt.get_data_dict():
            messagebox.showerror(
                "Opravit tržbu", "Oprava tržby vychází z uloženého dokladu. "
                "Rozpracované změny nejdříve vyřešte samostatně.", parent=self.root,
            )
            return
        item, payment = target
        self._payment_busy = True
        self._update_payment_actions()
        try:
            if not messagebox.askokcancel(
                "Opravit tržbu",
                f"Doklad {payment.receipt.receipt_nr}, tržba {item.sale.porad_cis}\n"
                f"Skutečně přijato: {czk(payment.amount_czk)}, pro obec {czk(payment.municipal_fee_czk)}\n"
                f"Původně vykázáno: {czk(item.sale.amount_czk)}\n"
                f"Oprava EET: {czk(-item.sale.amount_czk)} a +{czk(payment.eet_amount_czk)}\n\n"
                "Vystavit opravný doklad? Hostovi nic nevracejte ani znovu neúčtujte.",
                parent=self.root, default=messagebox.CANCEL,
            ):
                return
            try:
                correction = correct_sale(
                    self.data_manager.db_path, uuid4(), item.sale.porad_cis,
                    receipt=ReceiptLink.from_saved(saved), corrected_at=payment_time(),
                )
            except (sqlite3.Error, ValueError, OverflowError) as error:
                self._restore_payments()
                messagebox.showerror(
                    "Opravit tržbu", f"{error}\nOvěřte stav po novém načtení dokladu.", parent=self.root,
                )
                return
            self._finish_receipt(with_print=False, adjustment=correction.receipt)
        finally:
            self._payment_busy = False
            self._update_payment_actions()

    def _print_saved_receipt(self, receipt: Receipt) -> None:
        """Každý další pokus opakuje jen termotisk již uloženého dokladu."""
        while True:
            if self.training:
                result = PrintResult.UNAVAILABLE
                detail = "\nNÁCVIK – tiskárna je úmyslně odpojena. Zrušte opakování tisku."
            elif self.playground:
                self.results.printer.set("Testovací doklad – bez tisku")
                messagebox.showinfo("Playground", "Fyzický tisk je v Playgroundu vypnutý.", parent=self.root)
                return
            else:
                manager = ReceiptPrinterManager()
                result = manager.print_receipt(receipt)
                detail = f"\n{manager.last_error}" if manager.last_error else ""
            if result is PrintResult.SUCCESS:
                self.results.printer.set("Vytištěno")
                return
            self.results.printer.set("Tisk se nezdařil")
            reason = (
                "Tiskárna není dostupná. Zkontrolujte připojení a napájení."
                if result is PrintResult.UNAVAILABLE
                else "Tisk se nezdařil. Před opakováním zkontrolujte vytištěný výstup."
            )
            if not messagebox.askretrycancel(
                "Tisk dokladu",
                f"Doklad {receipt.receipt_nr.get_value()} je uložen.\n"
                f"{self.results.output_notice()}{reason}{detail}\n\n"
                "Neopakujte platbu. Opakovat pouze tisk?",
                parent=self.root,
            ):
                return

    def export_button_click_handler(self):
        """Handle the export button click event"""
        if isinstance(self.config, TrainingConfig):
            messagebox.showinfo("Nácvik", "V nácviku nelze exportovat data.", parent=self.root)
            return

        def request_password():
            """Request password for export"""
            password = simpledialog.askstring("Export", "Zadejte heslo pro export dat:", show='*')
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
        
        if self.data_manager.create_export():
            messagebox.showinfo("Export dokončen", "Data byla úspěšně exportována.")


    def create_new_receipt(self):
        """Create empty receipt"""
        new_receipt_nr = self.data_manager.get_next_receipt_number()
        if new_receipt_nr is None:
            return
        self.current_receipt.erase()
        self._payments = ()
        self.current_receipt.receipt_nr.set_value(new_receipt_nr)
        self.receipt_nr_to_edit_entry.delete(0, tk.END)
        
        self.enable_form_fields()

        self.update_form()
        #self.client_name_entry.focus_set()


    def get_edit_receipt_nr(self):
        """Load a receipt by its number for editing"""
        receipt_nr = self.receipt_nr_to_edit_entry.get().strip()

        if not self.validator.validate_receipt_number(receipt_nr):
            return

        self._payments = ()
        if not self.data_manager.load_receipt(self.current_receipt, receipt_nr):
            self.current_receipt.erase()
            # Zakázaná pole Tkinteru nelze vymazat pomocí delete().
            self._set_inputs_enabled(True)
            self.update_form()
            self.disable_form_fields()
            self.receipt_nr_to_edit_entry.focus_set()
            return

        self.enable_form_fields()
        self.update_form()

    def _show_recorded_flag(self) -> None:
        receipt = self.current_receipt
        text = ""
        if receipt.version_id is not None:
            text = "Doklad: QR označeno" if receipt.account_transfer_flag.get_value() else "Doklad: bez označení QR"
        self.receipt_flag_var.set(text)

    def update_form(self):
        """Update UI elements after loading a receipt"""

        #print(f"\nrendering receipt content:\n {str(self.current_receipt)}")

        # Update basic receipt information
        number = self.current_receipt.receipt_nr.get_value()
        if self.current_receipt.version_id is None and number != "0":
            number = f"{number} (návrh)"
        self.receipt_number_var.set(number)
        self.results.reset_outputs()
        if self.current_receipt.version_id is None:
            self.results.document.set("Návrh dokladu" if number != "0" else "Bez dokladu")
        elif self.current_receipt.adjustment_text:
            self.results.document.set("Opravný doklad uložen")
        else:
            self.results.document.set("Doklad uložen")
        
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
        self.payment_method_var.set("")
        self._show_recorded_flag()

        # Update receipt items
        for item in self.current_receipt:
            if hasattr(item, 'form_pointer_count'):
                item.form_pointer_count.delete(0, tk.END)
                item.form_pointer_count.insert(0, str(item.count))

            if hasattr(item, 'form_pointer_days'):
                item.form_pointer_days.delete(0, tk.END)
                item.form_pointer_days.insert(0, str(item.day_count))

            if hasattr(item, 'form_pointer_total'):
                item.form_pointer_total.set(item.total_price.get())

        self.total_price_var.set(self.current_receipt.get_total_price())
        self.balance_due_var.set(self.current_receipt.balance_due.get_value())
        self._restore_payments()

    def create_form(self):
        """Create the visual form for data input"""
        height = min(980, self.root.winfo_screenheight() - 100)
        self.root.geometry(f"1040x{height}")
        if self.training:
            tk.Label(
                self.root, bg="#723109", fg="white", font=("Arial", 12, "bold"), pady=5,
                text="NÁCVIK – pouze fiktivní údaje a platby. Bez přenosu na FS. Tiskárna mimo provoz.",
            ).pack(fill=tk.X)
        elif self.playground:
            tk.Label(
                self.root, bg="#673019", fg="white", font=("Arial", 12, "bold"), pady=5,
                text="PLAYGROUND / normal – pouze smyšlené údaje. Bez odesílání a fyzického tisku.",
            ).pack(fill=tk.X)
        elif self.register is None:
            ttk.Label(
                self.root, text="Bez identity pokladny – lze ukládat a tisknout doklady, nikoli přijímat platby.",
            ).pack(fill=tk.X, padx=10)
        footer = ttk.Frame(self.root, padding=(8, 2, 8, 6))
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        main_frame = self.ui_renderer.create_scrollable_body(self.root)
        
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
        self.deposit_verified_var = tk.BooleanVar(master=self.root, value=False)
        self.invoice_var = StringVar(master=self.root)
        self.deposit_var = StringVar(master=self.root)
        for field in (self.invoice_var, self.deposit_var):
            field.trace_add("write", self._reset_deposit_verification)
        self.deposit_invoice_number_entry = ttk.Entry(
            self.aux_deposit, width=20, justify="right", textvariable=self.invoice_var
        )
        self.deposit_invoice_number_entry.grid(row=2, column=1, padx=5, sticky="w")
        self.deposit_invoice_number_entry.bind("<Leave>", self.update_deposit_invoice_number)

        self.deposit_amount_entry = ttk.Entry(
            self.aux_deposit, width=10, justify="right", textvariable=self.deposit_var
        )
        self.deposit_amount_entry.grid(row=2, column=2, padx=5, pady=1, sticky="e")
        self.deposit_amount_entry.insert(0, "0")
        self.deposit_amount_entry.bind("<Leave>", self.update_deposit_amount)
        self.deposit_verified_check = ttk.Checkbutton(
            self.aux_deposit, text="Úhrada zálohy ověřena podle výpisu z účtu",
            variable=self.deposit_verified_var, command=self._show_payment_summary,
        )
        self.deposit_verified_check.grid(row=3, column=1, columnspan=2, padx=5, sticky="w")

        # Total price row
        self.total_price_row = ttk.Frame(footer)
        self.total_price_row.pack(fill=tk.X, pady=(8, 5))
        self.total_price_row.grid_columnconfigure(0, weight=1)
        self.payment_method_var = StringVar(master=self.root, value="")
        self.receipt_flag_var = StringVar(master=self.root, value="")
        methods = ttk.Frame(self.total_price_row)
        methods.grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(methods, text="Způsob úhrady:", font=self.ui_renderer.bold_font).pack(side=tk.LEFT)
        self.cash_option = ttk.Radiobutton(
            methods, text="Hotovost", variable=self.payment_method_var, value="cash"
        )
        self.qr_option = ttk.Radiobutton(
            methods, text="QR na recepci", variable=self.payment_method_var, value="qr"
        )
        self.cash_option.pack(side=tk.LEFT, padx=8)
        self.qr_option.pack(side=tk.LEFT)
        ttk.Label(methods, textvariable=self.receipt_flag_var).pack(side=tk.LEFT, padx=12)
        self.payment_summary_var = StringVar(master=self.root)
        ttk.Label(self.total_price_row, textvariable=self.payment_summary_var).grid(
            row=1, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(self.total_price_row, text="Celkem Kč", font=self.ui_renderer.bold_font, width=15).grid(row=0, column=2, padx=5, pady=1, sticky="w")

        self.total_price_var = IntVar()
        self.total_price_var.set(self.current_receipt.get_total_price())
        self.total_price_label = ttk.Label(self.total_price_row, textvariable=self.total_price_var, font=self.ui_renderer.bold_font, width=8)
        self.total_price_label.grid(row=0, column=3, padx=3, pady=1, sticky="e")

        self.balance_caption = ttk.Label(
            self.total_price_row, text="Doplatek Kč", font=self.ui_renderer.bold_font, width=15
        )
        self.balance_caption.grid(row=1, column=2, padx=5, pady=1, sticky="w")
        self.balance_due_var = IntVar()
        self.balance_due_var.set(self.current_receipt.balance_due.get_value())
        self.balance_due_label = ttk.Label(self.total_price_row, textvariable=self.balance_due_var, font=self.ui_renderer.bold_font, width=8)
        self.balance_due_label.grid(row=1, column=3, padx=3, pady=1, sticky="e")

        self.results = ReceptionResults(footer)
        self.results.pack(fill=tk.X)
        self.button_row = ttk.Frame(footer)
        self.button_row.pack(fill=tk.X)
        ttk.Label(self.button_row, text="Doklad", font=self.ui_renderer.bold_font).grid(
            row=0, column=0, sticky="w", padx=4
        )
        self.save_button = ttk.Button(
            self.button_row, text="Uložit doklad", command=self.save_button_click_handler
        )
        self.print_button = ttk.Button(
            self.button_row, text="Uložit a vytisknout", command=self.print_button_click_handler
        )
        self.copy_button = ttk.Button(
            self.button_row, text="Vytisknout kopii", command=self.copy_button_click_handler
        )
        self.export_button = ttk.Button(
            self.button_row, text="Export dat", command=self.export_button_click_handler
        )
        if self.training:
            self.export_button.configure(state="disabled")
        ttk.Label(self.button_row, text="Platba", font=self.ui_renderer.bold_font).grid(
            row=1, column=0, sticky="w", padx=4
        )
        self.accept_button = ttk.Button(
            self.button_row, text="Přijmout platbu", command=self.accept_payment
        )
        self.accept_print_button = ttk.Button(
            self.button_row, text="Přijmout a vytisknout",
            command=lambda: self.accept_payment(with_print=True),
        )
        self.refund_button = ttk.Button(
            self.button_row, text="Vrátit platbu", command=self.refund_payment
        )
        self.correct_button = ttk.Button(
            self.button_row, text="Opravit tržbu", command=self.correct_fiscal_sale
        )
        for column, (document, payment) in enumerate((
            (self.save_button, self.accept_button),
            (self.print_button, self.accept_print_button),
            (self.copy_button, self.refund_button),
            (self.export_button, self.correct_button),
        ), start=1):
            self.button_row.columnconfigure(column, weight=1)
            document.grid(row=0, column=column, padx=3, pady=2, sticky="ew")
            payment.grid(row=1, column=column, padx=3, pady=2, sticky="ew")

        # Initially disable all fields until a receipt is created or loaded
        self.disable_form_fields()
        self.data_manager.create_backup()
        if self.training:
            self._prepare_training_example()
        else:
            self.refocus_main_window()

##################################  PDF Renderer ########################################
    def get_receipt_dictionary(self, receipt: Receipt | None = None) -> dict[str, object]:
        """Připraví ploché i vnořené hodnoty šablony z jediného dokladu."""
        source = self.current_receipt if receipt is None else receipt
        return {
            **source.get_data_dict(),
            "training": self.training,
            "playground": self.playground,
            "account_transfer_flag": source.get_account_transfer_text(),
            "adjustment_text": source.adjustment_text,
            "items": {
                item.template_code: {
                    "label": item.label,
                    "price_label": item.unit_price_text(),
                    "count": item.count,
                    "day_count": item.day_count,
                    "total_price": item.total_price.get(),
                }
                for item in source.all_items()
            },
        }

    def render_pdf_image(self, receipt: Receipt) -> bool:
        """Vytvoří archivní PDF; případné opakování neukládá další verzi."""
        output_folder = Path(self.config.pdf_output_folder_single_docs)
        number = receipt.receipt_nr.get_value()
        output_file = output_folder / f"doklad_{number.zfill(5)}_{datetime.now():%Y%m%d_%H%M%S}_v{receipt.version_id}.pdf"
        renderer = ReceiptPdfRenderer(self.config.pdf_template_location)
        context = self.get_receipt_dictionary(receipt)
        while True:
            try:
                output_folder.mkdir(parents=True, exist_ok=True)
                renderer.render_pdf(context, output_file)
                self.results.pdf.set("PDF uloženo")
                break
            except (OSError, RuntimeError, TemplateError, ValueError) as error:
                self.results.pdf.set("Vytvoření PDF selhalo")
                if not messagebox.askretrycancel(
                    "Vytvoření PDF",
                    f"Doklad {number} je uložen, ale vytvoření PDF selhalo:\n{error}"
                    f"\n{self.results.output_notice()}\nOpakovat pouze vytvoření PDF?",
                    parent=self.root,
                ):
                    return False

        if self.training or self.playground:
            return True
        try:
            os.startfile(str(output_file))
        except OSError as error:
            self.results.pdf.set("PDF uloženo, otevření selhalo")
            messagebox.showwarning(
                "Otevření PDF",
                f"PDF je uloženo v {output_file}, ale nepodařilo se ho otevřít:\n{error}",
                parent=self.root,
            )
        return True
        
###########################################################         

def run_application(training_dir: Path | None = None) -> None:
    root = tk.Tk()
    try:
        ReceiptForm(root, training_dir=training_dir)
    except (sqlite3.Error, OSError, ValueError, KeyError) as error:
        messagebox.showerror("Nelze otevřít pokladnu", str(error), parent=root)
        root.destroy()
        raise SystemExit(1) from error
    else:
        root.mainloop()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Účtenky – recepce", allow_abbrev=False)
    parser.add_argument(
        "--demo", action="store_true",
        help="Nácvik QR úhrady v dočasné databázi, bez skutečné tiskárny a bez přenosu na FS.",
    )
    args = parser.parse_args(argv)
    if args.demo:
        with TemporaryDirectory(prefix="uctenky-nacvik-") as directory:
            run_application(Path(directory))
    else:
        run_application()


if __name__ == "__main__":
    main()