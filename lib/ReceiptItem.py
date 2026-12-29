from tkinter import IntVar


class ReceiptItem:
    """Položka účtenky"""
    label: str
    price_label: str
    receipt_label: str
    price: int
    template_code: str
    count: int
    day_count: int
    total_price: IntVar

    def __init__(self, label: str, price_label: str, price: int, template_code: str, receipt_label: str):
        """
        Inicializuje položku účtenky.
        """
        self.receipt_label = receipt_label
        self.label = label
        self.price_label = price_label
        self.price = price
        self.template_code = template_code
        self.count = 0
        self.day_count = 0
        self.receipt_count = 0
        self.total_price = IntVar()
        self.calculate_price()

    def __str__(self):
        return f"ReceiptItem(label={self.label}, " \
        "price_label={self.price_label}, receipt_label={self.receipt_label} " \
        ",price={self.price}, template_code={self.template_code}, " \
        " count={self.count}, day_count={self.day_count}, total_price={self.total_price})"

    def calculate_price(self):
        self.receipt_count = self.count * self.day_count
        self.total_price.set(self.price * self.receipt_count)
        #print(f"{self.label}  Price calculated: {self.total_price.get()}")

    def set_count(self, count: int):
        self.count = count

    def set_day_count(self, day_count: int):
        self.day_count = day_count

