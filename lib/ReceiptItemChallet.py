from .ReceiptItem import ReceiptItem

class ReceiptItemChallet(ReceiptItem):

    def calculate_price(self):
        self.total_price.set(self.price * self.day_count)
