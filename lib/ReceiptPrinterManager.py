import threading
import queue
from tkinter import messagebox
from lib.Printer import Printer

class ReceiptPrinterManager:
    """Manages printer operations and error handling"""
    
    def __init__(self):
        self.initialized = False
        try:
            self.printer = Printer()
            self.initialized = True
            #print(f"printer online: {self.printer.p.is_online()}")
            
        except Exception as e:
            self.initialized = False
            self.init_error = str(e)
            print("printer not initialized:" + self.init_error)

        if self.initialized:
            self.printer.p.charcode("CP1250")   
    
    def is_ready(self):
        """Checks if printer is initialized and ready"""
        return self.initialized
    
    def get_init_error(self):
        """Returns initialization error if any"""
        return self.init_error if not self.initialized else None
    
    def close(self):
        """Closes the printer connection"""
        if self.initialized:
            self.printer.p.close()
            self.initialized = False
            print("Printer connection closed.")
        else:
            print("Printer was not initialized, nothing to close.")
   

        
    def print_receipt(self, receipt):
        """Prints receipt with timeout and error handling"""

        try:
            self.printer.print_receipt(receipt)
        except Exception as e:
            messagebox.showerror("Chyba", "Tiskárna není dostupná nebo nereaguje. Zkontrolujte, zda je tiskárna zapnutá a připojená.")
            print(f"Error: {e}")  # Error
                
