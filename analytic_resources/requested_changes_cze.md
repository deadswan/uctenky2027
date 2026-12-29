# Popis požadovaných změn

Tento dokument obsahuje analytický popis požadovaných změn do fungování systému.
Je určen pro zpracování agentem na návrh architektury a implementace.

## Strategie

Při implementaci změn je potřeba dbát na to, aby zásahy do stávajícího kódu byly co nejmenší, kvůli minimalizaci rizika vzniku nových chyb.
Všechny změny kódu musí být navázané na konkrétní požadavek na změnu funčnosti.
Návrh implementace bude rozdělen na dílčí kroky, odpovídající struktuře členění následující kapitoly "Požadované změny".
Předpokládá se implementace v tom pořadí, jak jsou uvedeny v kapitole "Požadované změny".
Pokud navržené pořadí není optimální, upozorni na to a navrhni jiné pořadí, včetně odůvodnění, proč tuto úpravu pořadí navrhuješ.

## Požadované změny

### Změna datového úložiště na SQLlite

Změní se způsob uložení primární evidence dat - už nebude v LibreOffice *.ods spreadsheetu, ale v databází SQLlite

#### Struktura SQLlite databáze

Struktura bude vygenerovaná na základě stávající struktury v objektech Receipt a ReceiptDataManager 

Předpokládá se uložení všech do jediné tabulky. 
Kromě sloupců pro uložení dat jako takových bude tabulka obsahovat i pomocné technické a auditní sloupce:

- surrogate primární klíč plněný sekvenčním číslem
- příznak current_flag nabývající hodnot 0 nebo 1, který obsahuje informaci, zda se jedná o aktuální verzi záznamu
- datum a čas vytvoření řádku v tabulkce

Výstupem bude skript pro založení tabulky v databázi SQLlite.

Součástí skriptu bude i vygenerování všech potřebných indexů

#### Otevřená otázka - co mapováním dat na DB sloupce?

Stávající implementace objektu ReceiptItem obsahuje v jednom objektu vše:

- samotné hodnoty proměnných
- konstanty pro výpočet ceny 
- popisky pro prezentaci na frontendu
- popisky pro tisk na účtenku
- kódy pro uložení a načítání z *.ods spreadsheetu a tisk *.pdf výstupů

Zachování stávající architektury znamená přidat do tohoto objektu i základ názvu databázových sloupců. Což není architektonicky nejčistší, 
bylo by lepší mít dedikovanou DAO vrstvu. Na druhou stranu nedává moc smysl řešit databázový přístup jinak, než zbytek use cases a nechceme dělat úplný přepis aplikace

#### Exportu do LibreOffice *.ods spreadsheetu

Export LibreOffice *.ods spreadsheetu se v původní verzi provádí pouhým zkopírováním souboru primárního úložiště do jiného adresáře, kde je přístupný uživateli.
Nově bude nutné exportní soubor vytvořit vždy nový, na základě šablony v souboru ./template/uctenkyTemplate.ods

#### Ukládání a načítání dat

Je potřeba vytvořit novou verzi třídy ReceiptDataManager, která bude obsluhovat všechny use cases stávající třídy.

Záznamy v DB budou historizované, při aktualizaci se u existujícího záznamu pouze změní current_flag na 0 a aktuální stav se založí jako nový řádek.

### Přidání nových atributů

Je požadováno přidání následujících položek. Tyto položky budou přidány 

- do databázového úložiště
- na frontend aplikace
- do .*ods exportu
- na tištěnou účtenku (pokud budou vyplněné)
- do obou pdf exportů (pokud budou vyplněné)

Pro některé exporty bude potřeba rozšířit šablony ( ./template/uctenkyTemplate.ods a ./template/receiptTemplate3.odt)
Pro tato rozšíření pouze vygeneruj názvy kódů polí, které budou plněny skutečnými hodnotami.

#### Dodatečná (auxiliary) položka

Jde o nepovinnou položku účenky, která obsahuje dva atributy:

- libovolný text zadaný uživatelem
- celkovou konečnou částku za tuto položku (nebude se pracovat s počtem osob ani s počtem dní a nocí)

#### Zaplacená záloha

Jde o nepovinnou položku účtenky, která obsahuje dva atributy:

- číslo zálohové faktury (nepovinné)
- částka zaplacené zálohy

Částka zaplacené zálohy bude odečítána od částky k úhradě

#### Doplatek

Pokud bude zadána částka zaplacené zálohy, je nutné rozlišit celkovou částku k úhradě (Receipt.total_price) a doplatek.
Doplatek je vypočítán jako rozdíl celkové částky k úhradě a zaplacené zálohy

