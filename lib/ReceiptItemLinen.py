from .ReceiptItem import ReceiptItem

class ReceiptItemLinen(ReceiptItem):

    def calculate_price(self):
        self.receipt_count = self.count 
        self.total_price.set(self.price * self.receipt_count)
        #print(f"{self.label}  Linen price calculated: {self.total_price.get()}")
