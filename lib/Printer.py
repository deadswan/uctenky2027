from escpos.printer import Serial

from .Receipt import Receipt


class Printer:
    def __init__(self):
        self.p = Serial( devfile='COM1',
                         baudrate=9600,
                         bytesize=8,
                         parity='N',
                         stopbits=1,
                         timeout=1,
                         dsrdtr=True,
                         profile="TM-T20II",
                       )
        
    def print_header(self, receipt_nr: str, date_time: str):
        """Vytiskne hlavičku účtenky"""
        self.p.set(normal_textsize=True)
        self.p.textln("DOKLAD O ÚHRADĚ".center(48))
        #self.p.textln("Daňový doklad".center(48) )
        self.p.textln("Číslo dokladu: " + receipt_nr.center(48) )
        self.p.textln("Datum a čas:" + date_time.center(48) )
        self.p.ln()

        self.p.textln("Provozovna:")
        self.p.textln("  Kemp Horka")
        self.p.textln("  Buda 22, 28522 Horka II")
        self.p.textln("Provozovatel:")
        self.p.textln("  Ing. Jana Měkotová")  
        self.p.textln("  Chabeřice 79")  
        self.p.textln("  285 22 Chabeřice")  
        self.p.textln("  IČO: 210 97 933")  
        self.p.textln("  Podnikatel zapsaný v živnostenském rejstříku")  
        self.p.ln()



    def print_receipt(self, receipt: Receipt) -> bool:
        """Vytiskne účtenku"""
        self.print_header(receipt.receipt_nr.get_value(), receipt.payment_date.get_value())
        self.p.textln(f"QR platba: {receipt.get_account_transfer_text()}")
        if receipt.adjustment_text:
            self.p.textln(receipt.adjustment_text)

        self.p.set(normal_textsize=True)
        self.p.textln("                    Počet      Cena     Částka")
        self.p.textln("------------------------------------------------")

        for item in receipt:
            if item.receipt_count == 0:
                continue
            self.p.textln(item.receipt_label)
            self.p.textln(f"{item.receipt_count}".rjust(25) + item.unit_price_text().rjust(12) + f"{item.total_price.get()}".rjust(8)+',-')

        if receipt.aux_item_text.get_value() and receipt.aux_item_amount.get_value() > 0:
            aux_text = receipt.aux_item_text.get_value() 
            self.p.textln(f"{aux_text}:".ljust(36) + f"{receipt.aux_item_amount.get_value()},- Kč".rjust(12))

        self.p.textln("------------------------------------------------")

        if receipt.deposit_amount.get_value() > 0:
            self.p.set(double_height=True)
            self.p.textln(f"Celkem:                     {receipt.total_price.get_value()},- Kč")
            self.p.set(normal_textsize=True) 
            self.p.textln("Uhrazená záloha:".ljust(36) + f"{receipt.deposit_amount.get_value()},- Kč".rjust(12))
            if receipt.deposit_invoice_number.get_value():
                self.p.textln(f"Číslo zálohové faktury: {receipt.deposit_invoice_number.get_value()}")
            label = "Doplatek po opravě:" if receipt.adjustment_text else "Doplatek k úhradě:"
            self.p.textln(label.ljust(36) + f"{receipt.balance_due.get_value()},- Kč".rjust(12))
        else:
            self.p.set(double_height=True)
            label = "Celkem po opravě:" if receipt.adjustment_text else "Celkem k úhradě:"
            self.p.textln(f"{label}                     {receipt.total_price.get_value()},- Kč")
            self.p.set(normal_textsize=True)   


        self.p.ln()
        self.p.textln("Nejsme plátci DPH".center(48) )
        self.p.cut()
        return True

    def close_printer(self):
        """Zavře tiskárnu"""
        self.p.close()