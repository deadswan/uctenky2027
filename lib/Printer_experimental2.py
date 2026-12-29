from escpos.constants import *

from escpos.printer import Serial

from .Receipt import Receipt

from datetime import datetime

from serial.tools import list_ports


class Printer:

    def find_printer_port(fallback="COM7"):
        for p in list_ports.comports():
            if p.vid == 0x04B8:
                return p.device
            if p.description and "EPSON" in p.description.upper():
                return p.device
        return fallback

    def __init__(self):
        self.p = Serial( devfile=Printer.find_printer_port(),
                         baudrate=9600,
                         bytesize=8,
                         parity='N',
                         stopbits=1,
                         timeout=1,
                         dsrdtr=True,
                         profile="TM-T20II",
                       )
        self.p.device.write_timeout = 5
        #self.p.charcode("CP1250")
        
    def print_header(self, receipt_nr: str, date_time: str):
        """Vytiskne hlavičku účtenky"""
        self.p.set(normal_textsize=True)
        self.p.textln("HOTOVOSTNÍ DOKLAD O ÚHRADĚ".center(48) )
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



    def print_receipt(self, receipt: Receipt):
        """Vytiskne účtenku"""
        #self.p.open()
        self.__init__()
        self.p.charcode("CP1250")
        #self.print_header(receipt.receipt_nr.get_value(), datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        self.print_header(receipt.receipt_nr.get_value(), receipt.payment_date.get_value())

        self.p.set(normal_textsize=True)
        self.p.textln("                    Počet      Cena     Částka")
        self.p.textln("------------------------------------------------")

        for item in receipt:
            if item.receipt_count == 0:
                continue
            self.p.textln(item.receipt_label)
            self.p.textln(f"{item.receipt_count}".rjust(25) + f"{item.price},-".rjust(12) + f"{item.total_price.get()}".rjust(8)+',-')

        if receipt.aux_item_text.get_value() and receipt.aux_item_amount.get_value() > 0:
            aux_text = receipt.aux_item_text.get_value() 
            self.p.textln(f"{aux_text}:".ljust(36) + f"{receipt.aux_item_amount.get_value()},- Kč".rjust(12))

        self.p.textln("------------------------------------------------")

        if receipt.deposit_amount.get_value() > 0:
            self.p.set(double_height=True)
            self.p.textln(f"Celkem:                     {receipt.total_price.get_value()},- Kč")
            self.p.set(normal_textsize=True) 
            self.p.textln(f"Uhrazená záloha:".ljust(36) + f"{receipt.deposit_amount.get_value()},- Kč".rjust(12))
            if receipt.deposit_invoice_number.get_value():
                self.p.textln(f"Číslo zálohové faktury: {receipt.deposit_invoice_number.get_value()}")
            self.p.textln(f"Doplatek k úhradě:".ljust(36) + f"{receipt.balance_due.get_value()},- Kč".rjust(12))
        else:
            self.p.set(double_height=True)
            self.p.textln(f"Celkem k úhradě:                     {receipt.total_price.get_value()},- Kč")
            self.p.set(normal_textsize=True)   


        self.p.ln()
        self.p.textln("Nejsme plátci DPH".center(48) )
        self.p.cut()
        self.p.close()
        return True

    def close_printer(self):
        """Zavře tiskárnu"""
        self.p.close()