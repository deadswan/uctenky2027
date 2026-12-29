class ScalarString:
    """Skalární řetězec"""
    value: str
    template_code: str

    def __init__(self, template_code: str):
        self.template_code = template_code   
        self.value = ""

    def set_value(self, in_value: str):
        self.value = in_value

    def get_value(self):
        return self.value
    
    def __str__(self):
        return self.value