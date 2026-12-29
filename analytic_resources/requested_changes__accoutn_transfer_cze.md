# Popis požadovaných změn

Tento dokument obsahuje analytický popis požadovaných změn do fungování systému.
Je určen pro zpracování agentem na návrh architektury a implementace.

## Strategie

Při implementaci změn je potřeba dbát na to, aby zásahy do stávajícího kódu byly co nejmenší, kvůli minimalizaci rizika vzniku nových chyb.
Všechny změny kódu musí být navázané na konkrétní požadavek na změnu funčnosti.
Návrh implementace bude rozdělen na dílčí kroky, odpovídající struktuře členění následující kapitoly "Požadované změny".
Předpokládá se implementace v tom pořadí, jak jsou uvedeny v kapitole "Požadované změny".
Pokud navržené pořadí není optimální, upozorni na to a navrhni jiné pořadí, včetně odůvodnění, proč tuto úpravu pořadí navrhuješ.

## Požadovaná změna

### Přidání příznaku, že platba byla uhrazena převodem z účtu (platba pčes QR kód)

Přibyde příznak, že platba byla uhrazena převodem z účtu. Tento příznak bude nabývat hodnot 0 (ne) a 1 (ano).
Pokud je hodnota nevyplněná, má stejný význam jako hodnota 0.
Příznak bude doplněn do následujících funkčních oblastí:

#### SQLlite databáze

Struktura databázového úložiště bude doplněna o sloupec account_transfer_flag typu number(1)

Výstupem bude skript pro rozšíření tabulky v databázi SQLlite.

#### Exportu do LibreOffice *.ods spreadsheetu

Export LibreOffice *.ods spreadsheetu bude doplněn o plnění sloupce s příznakem platby převodem. Sloupec je v metadatech hlavičky na prvním řádku spreadsheetu identifivkován řetězcem "account_transfer_flag".
Pokud bude hodnota přízanku 1, uloží se do spreadsheetu jako "ano", jinak bude uložen řetězec "ne".

#### Ukládání a načítání dat

Je potřeba rozšířit třídu ReceiptDataManager o atribut account_transfer_flag.

#### Frontend aplikace

Na frontendu aplikace bude příznak zobrazený a editovatelný jako checkbox s popiskem "QR platba".
Popisek i chcekbox budou umístěny v objektu self.total_price_row nalevo od textu "Celkem Kč".

#### Do obou pdf exportů

V PDF exportech bude hodnota příznaku překládána jako "ano" (pro hodnotu 1) nebo "ne" (pro všechny ostatní hodnoty).
V šabloně bude pole pro přeloženou hodnotu příznaku určeno polem ${account_transfer_flag}
