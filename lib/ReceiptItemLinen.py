from .ReceiptItem import ReceiptItem

class ReceiptItemLinen(ReceiptItem):

    def refresh_receipt_count(self) -> None:
        self.receipt_count = self.count
