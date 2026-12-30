from collections.abc import Iterator
from uuid import UUID

from .ScalarString import ScalarString
from .ScalarInt import ScalarInt
from .ReceiptItem import ReceiptItem
from .ReceiptItemLinen import ReceiptItemLinen
from datetime import datetime

class Receipt:
    """Účtenka"""

    receipt_nr: ScalarString
    customer_name: ScalarString
    customer_address: ScalarString
    document_id: ScalarString
    payment_date: ScalarString
    note: ScalarString
    aux_item_text: ScalarString
    aux_item_amount: ScalarInt
    deposit_invoice_number: ScalarString
    deposit_amount: ScalarInt
    balance_due: ScalarInt
    account_transfer_flag: ScalarInt

    challet_3plus_nights: ReceiptItem
    challet_1_2_nights: ReceiptItem
    bed_linen: ReceiptItem
    extra_person_15plus: ReceiptItem
    extra_person_6_14: ReceiptItem

    camping_person_15plus: ReceiptItem
    camping_person_6_14: ReceiptItem
    camping_tent: ReceiptItem
    camping_caravan: ReceiptItem
    camping_trailer: ReceiptItem
    camping_electric_hookup: ReceiptItem
    camping_dog: ReceiptItem

    parking_car_parking_lot: ReceiptItem
    parking_car_camping: ReceiptItem
    parking_bike_camping: ReceiptItem
    parking_bike_parking_lot: ReceiptItem
    parking_bus: ReceiptItem
    parking_caravan: ReceiptItem
    parking_trailer: ReceiptItem

    municipal_fee: ReceiptItem
    fee_free_persons: ReceiptItem

    def init_scalar_template_codes(self):
        """Inicializace šablonových kódů skalárních hodnot"""
        self.receipt_nr = ScalarString("receiptNr")
        self.customer_name = ScalarString("customerName")
        self.customer_address = ScalarString("customerAddress")
        self.document_id = ScalarString("documentId")
        self.payment_date = ScalarString("paymentDate")
        self.total_price = ScalarInt("totalPrice")
        self.note = ScalarString("note")
        self.aux_item_text = ScalarString("auxItemText")
        self.aux_item_amount = ScalarInt("auxItemAmount")
        self.deposit_invoice_number = ScalarString("depositInvoiceNumber")
        self.deposit_amount = ScalarInt("depositAmount")
        self.balance_due = ScalarInt("balanceDue")
        self.account_transfer_flag = ScalarInt("account_transfer_flag")

    def init_receipt_item_template_codes(self):
        """Inicializace šablonových kódů položek účtenky"""
        self.challet_3plus_nights     = ReceiptItem("Chatička pro 4 osoby na 3 a více nocí", "850,-", 850, "ch3n", "Chatka pro 4 osoby 3 a více nocí")
        self.challet_1_2_nights       = ReceiptItem("Chatička pro 4 osoby na 1 - 2 noci", "1000,-", 1000, "ch2n", "Chatka pro 4 osoby 1 - 2 noci")
        self.bed_linen                = ReceiptItemLinen("Ložní prádlo (jednorázový poplatek)", "100,-/os", 100, "linn", "Ložní prádlo")   
        self.extra_person_15plus      = ReceiptItem("Příplatek za 5. os v chatičce - nad 15 let", "150,-", 150, "eP15", "5. os v chatce - nad 15 let")
        self.extra_person_6_14        = ReceiptItem("Příplatek za 5. os v chatičce - 6 - 14 let", "100,-", 100, "eP6", "5. os v chatce - 6 - 14 let")
        
        self.camping_person_15plus    = ReceiptItem("Osoba starší 15 let", "100,-", 100, "cP15", "Stanování - osoba starší 15 let")
        self.camping_person_6_14      = ReceiptItem("Dítě 6 - 14 let", "70,-", 70, "cP6", "Stanování - dítě 6 - 14 let")
        self.camping_person_5         = ReceiptItem("Dítě do 5 let", "zdarma", 0, "cP5", "Stanování - dítě do 5 let")
        self.camping_tent             = ReceiptItem("Stan", "90,-", 90, "tent", "Polatek za stan")
        self.camping_caravan          = ReceiptItem("Obytný vůz, karavan", "200,-", 200, "cpr", "Kempování - Obytný vůz, karavan")
        self.camping_trailer          = ReceiptItem("Obytný přívěs", "100,-", 100, "cvn", "Kempování - Obytný přívěs")
        self.camping_electric_hookup  = ReceiptItem("Elektrická přípojka", "150,-", 150, "eO", "Elektrická přípojka")
        self.camping_dog              = ReceiptItem("Nekonfliktní psi a jiná dom. zvířata", "80,-", 80, "dog", "Psi a jiná zvířata")   
        
        self.parking_car_parking_lot  = ReceiptItem("Osobní auto (u chatičky, na parkovišti)", "50,-", 50, "carPk", "Parkování - osobní auto")
        self.parking_car_camping      = ReceiptItem("Osobní auto (v prostoru stanování)", "100,-", 100, "carCp", "Parkování - osobní auto u stanu")
        self.parking_bike_camping     = ReceiptItem("Motorka (v prostoru stanování)", "70,-", 70, "bikeCp", "Parkování - motorka u stanu")
        self.parking_bike_parking_lot = ReceiptItem("Motorka (na parkovišti)", "20,-", 20, "bikePk", "Parkování - motorka")
        self.parking_bus              = ReceiptItem("Autobus (na parkovišti)", "150,-", 150, "busPk", "Parkování - autobus")
        self.parking_caravan          = ReceiptItem("Obytné auto, dodávka (na parkovišti)", "100,-", 100, "cprPk", "Parkování - obytné auto, dodávka")
        self.parking_trailer          = ReceiptItem("Přívěs, obytný přívěs (na parkovišti)", "100,-", 100, "trail", "Parkování - přívěs, obytný přívěs")  
        
        self.municipal_fee            = ReceiptItem("Za osobu starší 18 let a každý den pobytu", "17,-", 17, "mFee", "Ubytovací poplatek obci")
        self.fee_free_persons         = ReceiptItem("Další osoby bez povinnosti platit poplatek obci", "zdarma", 0, "feeFreePersons", "Další osoby bez poplatku obci")

    def __init__(self):
        """Inicializace účtenky"""
        self.version_id: int | None = None
        self.case_id: UUID | None = None
        self.adjustment_text = ""
        self.init_scalar_template_codes()
        self.init_receipt_item_template_codes()
        self.calculate_items_price()
        
        self.customer_name.value = ""
        self.customer_address.value = ""
        self.document_id.value = ""
        self.note.value = ""
        self.aux_item_text.value = ""
        self.deposit_invoice_number.value = ""
        self.aux_item_amount.set_value(0)
        self.deposit_amount.set_value(0)
        self.balance_due.set_value(0)
        self.account_transfer_flag.set_value(0)

    def erase(self):
        """Inicializace účtenky"""
        self.version_id = None
        self.case_id = None
        self.adjustment_text = ""
        self.customer_name.value = ""
        self.backup_customer_name = ""
        self.customer_address.value = ""
        self.note.value = ""
        self.document_id.value = ""
        self.aux_item_text.value = ""
        self.deposit_invoice_number.value = ""
        self.payment_date.value = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        self.receipt_nr.value = "0"
        self.total_price.set_value(0)
        self.aux_item_amount.set_value(0)
        self.deposit_amount.set_value(0)
        self.balance_due.set_value(0)
        self.account_transfer_flag.set_value(0)
        self.challet_3plus_nights.count = 0
        self.challet_1_2_nights.count = 0
        self.bed_linen.count = 0
        self.extra_person_15plus.count = 0
        self.extra_person_6_14.count = 0
        self.camping_person_15plus.count = 0
        self.camping_person_6_14.count = 0
        self.camping_person_5.count = 0
        
        self.camping_tent.count = 0
        self.camping_caravan.count = 0
        self.camping_trailer.count = 0
        self.camping_electric_hookup.count = 0
        self.camping_dog.count = 0
        self.parking_car_parking_lot.count = 0
        self.parking_car_camping.count = 0
        self.parking_bike_camping.count = 0
        self.parking_bike_parking_lot.count = 0
        self.parking_bus.count = 0
        self.parking_caravan.count = 0
        self.parking_trailer.count = 0
        self.municipal_fee.count = 0
        self.fee_free_persons.count = 0
        self.challet_3plus_nights.day_count = 0
        self.challet_1_2_nights.day_count = 0
        self.extra_person_15plus.day_count = 0
        self.extra_person_6_14.day_count = 0        
        self.camping_person_15plus.day_count = 0
        self.camping_person_6_14.day_count = 0
        self.camping_person_5.day_count = 0
        self.camping_tent.day_count = 0
        self.camping_caravan.day_count = 0
        self.camping_trailer.day_count = 0
        self.camping_electric_hookup.day_count = 0
        self.camping_dog.day_count = 0
        self.parking_car_parking_lot.day_count = 0
        self.parking_car_camping.day_count = 0
        self.parking_bike_camping.day_count = 0
        self.parking_bike_parking_lot.day_count = 0
        self.parking_bus.day_count = 0
        self.parking_caravan.day_count = 0
        self.parking_trailer.day_count = 0
        self.municipal_fee.day_count = 0
        self.fee_free_persons.day_count = 0
        self.calculate_items_price()
        self.calculate_total_price()
        self.total_price.set_value(0)
        self.balance_due.set_value(0)
        


    def all_items(self) -> Iterator[ReceiptItem]:
        """Položky pro úložiště a šablonu včetně neúčtovaného řádku cP5."""
        return (item for item in vars(self).values() if isinstance(item, ReceiptItem))

    def cancel_charges(self) -> None:
        """Vynuluje položky opravné verze, nikoli číslo dokladu nebo hosta."""
        if self.deposit_amount.get_value():
            raise ValueError("Externí zálohu nelze stornovat na recepci.")
        for item in self.all_items():
            item.set_count(0)
            item.set_day_count(0)
            item.calculate_price()
        self.aux_item_text.set_value("")
        self.aux_item_amount.set_value(0)
        self.calculate_total_price()

    def get_data_dict(self):
        """Vrátí slovník s hodnotami datových proměnných"""
        data = {
            "receiptNr": self.receipt_nr.value,
            "customerName": self.customer_name.value,
            "customerAddress": self.customer_address.value,
            "note": self.note.value,
            "documentId": self.document_id.value,
            "paymentDate": self.payment_date.value,
            "receiptTtlP": self.total_price.get_value(),
            "auxItemText": self.aux_item_text.value,
            "auxItemAmount": self.aux_item_amount.get_value(),
            "depositInvoiceNumber": self.deposit_invoice_number.value,
            "depositAmount": self.deposit_amount.get_value(),
            "balanceDue": self.balance_due.get_value(),
            "account_transfer_flag": self.account_transfer_flag.get_value(),
        }

        for item in self.all_items():
            data[item.template_code + "_cnt"] = item.count
            data[item.template_code + "_dCnt"] = item.day_count
            data[item.template_code + "_ttlP"] = item.total_price.get()

        return data
        
    def __getitem__(self, key):
        """Umožňuje přístup k datům účtenky pomocí hranatých závorek"""
        data_dict = self.get_data_dict()
        if key in data_dict:
            return data_dict[key]
        raise KeyError(f"Klíč '{key}' nebyl nalezen v datech účtenky")
        
    def __str__(self):
        """Vrátí řetězec s hodnotami datových proměnných"""
        data_dict = self.get_data_dict()
        return str(data_dict)        
    
    def set_field_value(self, field_name: str, value: int):
        """Nastaví hodnotu pole účtenky"""
        for key in self.__dict__:
            propertyObj = getattr(self, key)

            if isinstance(propertyObj, ReceiptItem):
                
               if field_name == propertyObj.template_code + "_cnt":
                   propertyObj.count = value
               if field_name == propertyObj.template_code + "_dCnt":
                   propertyObj.day_count = value
               if field_name == propertyObj.template_code + "_ttlP":
                   propertyObj.total_price.set(value)

    def calculate_balance_due(self):
        """Vypocita zbyvajici castku k uhrade po odecteni zalohy."""
        total = self.total_price.get_value()
        deposit = self.deposit_amount.get_value()
        if deposit is None:
            deposit = 0
        self.balance_due.set_value(max(0, int(total) - int(deposit)))

    def calculate_items_price(self):
        """Výpočet ceny položek"""
        self.challet_3plus_nights.calculate_price()
        self.challet_1_2_nights.calculate_price()
        self.bed_linen.calculate_price()
        self.extra_person_15plus.calculate_price()
        self.extra_person_6_14.calculate_price()
        
        self.camping_person_15plus.calculate_price()
        self.camping_person_6_14.calculate_price()
        self.camping_tent.calculate_price()
        self.camping_caravan.calculate_price()
        self.camping_trailer.calculate_price()
        self.camping_electric_hookup.calculate_price()
        self.camping_dog.calculate_price()
        
        self.parking_car_parking_lot.calculate_price()
        self.parking_car_camping.calculate_price()
        self.parking_bike_camping.calculate_price()
        self.parking_bike_parking_lot.calculate_price()
        self.parking_bus.calculate_price()
        self.parking_caravan.calculate_price()
        self.parking_trailer.calculate_price()
        
        self.municipal_fee.calculate_price()

    def refresh_receipt_counts(self):
        """Recompute per-line receipt_count while preserving persisted line totals."""
        for item in self:
            item.refresh_receipt_count()

    def calculate_total_price(self):
        """Výpočet celkové ceny"""
        self.total_price.set_value(
            self.challet_3plus_nights.total_price.get() +
            self.challet_1_2_nights.total_price.get() +
            self.bed_linen.total_price.get() +
            self.extra_person_15plus.total_price.get() +
            self.extra_person_6_14.total_price.get() +
            
            self.camping_person_15plus.total_price.get() +
            self.camping_person_6_14.total_price.get() +
            self.camping_tent.total_price.get() +
            self.camping_caravan.total_price.get() +
            self.camping_trailer.total_price.get() +
            self.camping_electric_hookup.total_price.get() +
            self.camping_dog.total_price.get() +
            
            self.parking_car_parking_lot.total_price.get() +
            self.parking_car_camping.total_price.get() +
            self.parking_bike_camping.total_price.get() +
            self.parking_bike_parking_lot.total_price.get() +
            self.parking_bus.total_price.get() +
            self.parking_caravan.total_price.get() +
            self.parking_trailer.total_price.get() +
            
            self.municipal_fee.total_price.get() +
            self.aux_item_amount.get_value()
        )
        self.calculate_balance_due()
        #print(f" {self.challet_3plus_nights.label}  Celková cena: {self.challet_3plus_nights.total_price.get()}")
        #print(f" {self.challet_1_2_nights.label}  Celková cena: {self.challet_1_2_nights.total_price.get()}")
        #print(f" {self.bed_linen.label}  Celková cena: {self.bed_linen.total_price.get()}")
        #print(f" {self.extra_person_15plus.label}  Celková cena: {self.extra_person_15plus.total_price.get()}")
        #print(f" {self.extra_person_6_14.label}  Celková cena: {self.extra_person_6_14.total_price.get()}")
        #print(f" {self.camping_person_15plus.label}  Celková cena: {self.camping_person_15plus.total_price.get()}")
        #print(f" {self.camping_person_6_14.label}  Celková cena: {self.camping_person_6_14.total_price.get()}")
        #print(f" {self.camping_tent.label}  Celková cena: {self.camping_tent.total_price.get()}")
        #print(f" {self.camping_caravan.label}  Celková cena: {self.camping_caravan.total_price.get()}")
        #print(f" {self.camping_trailer.label}  Celková cena: {self.camping_trailer.total_price.get()}")
        #print(f" {self.camping_electric_hookup.label}  Celková cena: {self.camping_electric_hookup.total_price.get()}")
        #print(f" {self.camping_dog.label}  Celková cena: {self.camping_dog.total_price.get()}")
        #print(f" {self.parking_car_parking_lot.label}  Celková cena: {self.parking_car_parking_lot.total_price.get()}")
        #print(f" {self.parking_car_camping.label}  Celková cena: {self.parking_car_camping.total_price.get()}")
        #print(f" {self.parking_bike_camping.label}  Celková cena: {self.parking_bike_camping.total_price.get()}")
        #print(f" {self.parking_bike_parking_lot.label}  Celková cena: {self.parking_bike_parking_lot.total_price.get()}")
        #print(f" {self.parking_bus.label}  Celková cena: {self.parking_bus.total_price.get()}")
        #print(f" {self.parking_caravan.label}  Celková cena: {self.parking_caravan.total_price.get()}")
        #print(f" {self.parking_trailer.label}  Celková cena: {self.parking_trailer.total_price.get()}")
        #print(f" {self.municipal_fee.label}  Celková cena: {self.municipal_fee.total_price.get()}")
        #print("-----------------------------------------------------")
        #print(f"Celková cena účtenky: {self.total_price.get_value()}")
        
    def get_total_price(self):
        """Získání celkové ceny"""
        return self.total_price.get_value()    

    def __iter__(self):
        """Iterace přes položky účtenky"""
        return iter([
            self.challet_3plus_nights,
            self.challet_1_2_nights,
            self.bed_linen,
            self.extra_person_15plus,
            self.extra_person_6_14,
            self.camping_person_15plus,
            self.camping_person_6_14,
            self.camping_tent,
            self.camping_caravan,
            self.camping_trailer,
            self.camping_electric_hookup,
            self.camping_dog,
            self.parking_car_parking_lot,
            self.parking_car_camping,
            self.parking_bike_camping,
            self.parking_bike_parking_lot,
            self.parking_bus,
            self.parking_caravan,
            self.parking_trailer,
            self.municipal_fee,
            self.fee_free_persons
        ])

    def get_archive_receipt_header(self):
        """Vrátí hlavičku účtenky"""

        header = "--------------------------------------------------------------------------------\n"

        header += "DOKLAD O ÚHRADĚ".center(80) + "\n"
        header += "Číslo dokladu: " + self.receipt_nr.get_value().rjust(10) + "       Datum a čas vydání dokladu: " + self.payment_date.get_value() + "\n"
        header += "\n"

        header += "Provozovna: Kemp Horka, Buda 22, 28522 Horka II  \n"
        header += "Provozovatel: Ing. Jana Měkotová, Chabeřice 79, 285 22 Chabeřice  \n"
        header += "              IČO: 210 97 933  \n"
        header += "              Podnikatel zapsaný v živnostenském rejstříku  \n"
        header += "--------------------------------------------------------------------------------\n"
        return header


    def get_archive_text(self):
        """Vytiskne účtenku"""
       
        archive_text = self.get_archive_receipt_header()
        if self.adjustment_text:
            archive_text += self.adjustment_text + "\n"

        
        archive_text += "Účtovaná položka                            Počet  Počet nocí   Cena    Částka \n"
        archive_text += "--------------------------------------------------------------------------------\n"

        for item in self:
            if item.receipt_count == 0:
                continue
            archive_text += item.receipt_label.ljust(41)
            archive_text += f"{item.count}".rjust(8) + \
                            f"{'-' if item.day_count == 0 else item.day_count}".rjust(12) + \
                            item.unit_price_text().rjust(9) + \
                            f"{item.total_price.get()}".rjust(8)+",-" + "\n"



        archive_text += "--------------------------------------------------------------------------------" + "\n"
        archive_text += ("Celkem po opravě:" if self.adjustment_text else "Celkem k úhradě:").ljust(67)
        archive_text += f"{self.total_price.get_value()}".rjust(8)+ ",- Kč \n"

        if self.aux_item_text.get_value() or self.aux_item_amount.get_value() > 0:
            aux_text = self.aux_item_text.get_value() if self.aux_item_text.get_value() else "Pomocna polozka"
            archive_text += f"{aux_text}: ".ljust(68)
            archive_text += f"{self.aux_item_amount.get_value()}".rjust(8) + ",- Kč \n"

        if self.deposit_amount.get_value() > 0:
            if self.deposit_invoice_number.get_value():
                archive_text += "Zálohová faktura č.: "
                archive_text += f"{self.deposit_invoice_number.get_value()}" + "\n"
            archive_text += "Uhrazena zaloha: ".ljust(68)
            archive_text += f"{self.deposit_amount.get_value()}".rjust(8) + ",- Kč \n"
            archive_text += "Doplatek k uhrade: ".ljust(68)
            archive_text += f"{self.balance_due.get_value()}".rjust(8) + ",- Kč \n"

        archive_text += "QR platba: ".ljust(68)
        archive_text += f"{self.get_account_transfer_text()}".rjust(8) + "\n"

        archive_text += "Nejsme plátci DPH".center(80) + "\n"
        archive_text += "--------------------------------------------------------------------------------" + "\n"

        return archive_text

    @staticmethod
    def format_account_transfer_flag(value: int) -> str:
        """Záporná odpověď znamená jen nezaškrtnuté QR, nikoli důkaz hotovosti."""
        return "ano" if value == 1 else "ne"

    def get_account_transfer_text(self) -> str:
        return self.format_account_transfer_flag(self.account_transfer_flag.get_value())
    
        
    