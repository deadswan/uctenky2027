from tkinter import IntVar


class ScalarInt:
    """Skalární celé číslo"""
    value: int
    template_code: str

    def __init__(self, template_code: str):
        self.template_code = template_code   
        self.value = 0 

    def set_value(self, value: int):
        self.value = value  

    def get_value(self):
        return self.value     
    
        