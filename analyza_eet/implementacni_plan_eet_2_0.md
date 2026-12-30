# Účtenky → EET 2.0: implementační plán ke kontrole

**Etapa A je uzavřena k 29. 12. 2026 podle [pravidel kempu A-0](./pravidla_kempu_etapa_A.md).** Jedna recepce, jeden počítač, dvě možnosti úhrady na místě: hotovost a QR. Účtenky mají být jediným odesílatelem, dnes však EET neodesílají. Nejprve oddělit doklad, skutečný pohyb peněz, evidovanou tržbu a pokus o odeslání. Teprve potom připojit Finanční správu (FS).

Plán zachovává **12 etap A–L** a stálá ID kroků. Rozhodnutí A01–A12 jsou zadáním pro vývoj a přejímku. Uzavření pravidel neznamená, že už proběhly zkoušky etapy K.

**Způsob nasazení:** nová verze se nasadí před zahájením sezóny do nové, prázdné databáze. Předchozí sezóna je uzavřená a zůstane v samostatném archivu. Její doklady, platby ani zůstatky se nepřenášejí.

| Kontrolní bod | Co ověřit | Bez čeho nepokračovat |
|---|---|---|
| **1. Pravidla kempu** | Co je platba, jaká část patří do EET a kdy ji odeslat | **Splněno.** Rozhodovací tabulka A01–A12 je uzavřena. [Výsledky R1–R6](#rozpory-v-etapě-a) jsou promítnuty do přejímacích zkoušek. |
| **2. Databáze** | Čistá instalace, číslování a ochrana nových inkas | **Splněno na testovacích databázích.** Při založení jsou deníky i fronta prázdné. První doklad dostane nastavené číslo, restart nic nevynuluje a souběh ani dvojklik nevytvoří duplicitu. |
| **3. Recepce** | Že obsluha zvládne platbu, kopii a vratku | **Místní testy prošly, čeká se na samostatný nácvik F09.** Recepční rozezná „host zaplatil“ od „FS potvrdila“ a nemusí znovu vybírat peníze po chybě tisku. |
| **4. Technická přejímka** | Že klient dodrží pravidla EET i při poruše | Je doložen test v Playgroundu, ztracená odpověď, restart i obnova starší zálohy. |
| **5. Ostrý start** | Že je připraven konkrétní počítač, certifikát a odpovědná osoba | Je znám postup při výpadku a jeden konkrétní systém odpovídá za každou platbu. |

## A. Stanovit skutečná pravidla kempu

**Závislost:** žádná. **Odpovídá:** analytik, který shromažďuje a odborně posuzuje podklady za všechny role. **Stav:** všech 12 kroků v [rozhodovací tabulce](./pravidla_kempu_etapa_A.md#0-souhrnná-rozhodovací-tabulka) je uzavřeno.

- [x] **A01 – Evidující subjekt.** Provozovatel uvedený v A01 je podnikající fyzická osoba, podléhá EET bez výjimky a neeviduje za jiného poplatníka. Vlastní tržby: chatky, prádlo, stanování, parkování a služby podle A07. Jiné tržby mimo Účtenky nejsou předmětem projektu.
- [x] **A02 – Místo inkasa.** Jedna hlavní pokladna na jednom počítači, bez souběžného inkasa téhož pobytu z jiného místa. Rezervace telefonem či e-mailem s platbou předem zůstávají v papírovém kalendáři a účetnictví.
- [x] **A03 – Způsoby platby.** Na recepci se celá cena nebo doplatek hradí hotově či QR z telefonu hosta. Úhrada zálohové faktury převodem předem probíhá mimo Účtenky (A08). Karta ani online brána se nepoužívají.
- [x] **A04 – Odesílatel.** Hotovost i QR na místě mají evidovat výhradně Účtenky. Jiný systém je dnes do EET neposílá. Odpověď „ano“ u Účtenek je požadavek na budoucí funkci.
- [x] **A05 – Okamžik platby.** U hotovosti převzetí peněz, u QR vydání příkazu hostem v bankovní aplikaci, nikoli zobrazení kódu ani připsání na účet. Recepční má pravomoci provozovatele a ihned potvrdí „Přijmout platbu“. Čas se zaznamená automaticky. Pokud technická potíž zdrží první zápis o jednotky minut, použije se čas úspěšného dokončení operace v Účtenkách bez zpětné korekce.
- [x] **A06 – Obecní poplatek.** Kemp ho jako plátce odvádí obci, do EET ho nezahrnuje. Celý připadá na doplatek. U vratky vyloučit jen vrácenou část poplatku. Výpočty ověřit v K09–K09c.
- [x] **A07 – Pomocná položka.** Vždy vlastní služba kempu, celá částka do EET. Zachovat volný text bez výběru kategorie. Např. zapůjčení grilu za 100 Kč (P14).
- [x] **A08 – Zálohy mimo Účtenky.** U velkých skupin nejvýše jedna záloha na pobyt převodem na zálohovou fakturu. Účetní ji zaznamená podle výpisu z účtu, vazbou je číslo faktury. Při zrušení propadá jako storno poplatek mimo Účtenky. Přeplatky nenastávají. Bez příjmu, importu či správy záloh v aplikaci.
- [x] **A09 – Vratná kauce.** Nevybírá se. Nezavádět její evidenci ani náhradu polem pro zálohu.
- [x] **A10 – Opravy, vratky a storna.** Recepční vystaví opravný doklad sama bez povinného důvodu. Oprava údajů hosta či překlep před platbou nemá dopad na EET. Po evidenci rozlišit opravu chybné tržby od částečné vratky nebo úplného storna se skutečným vrácením peněz. Vrací se stejným způsobem jako původní úhrada.
- [x] **A11 – Peněžní pravidla.** Jeden způsob úhrady, pouze celé Kč. Bez smíšených plateb, haléřů, zaokrouhlování a cizích měn.
- [x] **A12 – Číselné příklady.** Používají se P01, P06, P07, P09, P10 a P14. U všech se tržba odesílá **okamžitě**, nezávisle na tisku. P02, P03, P04, P05, P08, P11, P12 a P13 jsou označeny „nepoužívá se“.

### Rozpory v etapě A

**R1–R6 vyřešeny k 29. 12. 2026.** Tabulka zachovává původní ID a propojuje výsledná rozhodnutí se zkouškami.

| ID | Výsledné pravidlo | Ověření |
|---|---|---|
| R1 | A05 a A12: první pokus ihned po úspěšném místním zápisu, i bez tisku. Při krátkém technickém zdržení před zápisem platí čas dokončení operace. Po uložení už další pokusy čas tržby nemění. | K01, K03, K14, K14a, K15 |
| R2 | A03, A08 a P10: zaplacená externí faktura snižuje doplatek. Účtenky evidují pouze inkaso na recepci, nikoli přijetí zálohy. | K09b, E11 |
| R3 | A03 a A11: pouze hotovost nebo QR na místě. P03 s doplatkem kartou se nepoužívá. | K04, K24 |
| R4 | A06 a P09: z inkasa 1 250 Kč připadá 50 Kč obci a **1 200 Kč** do EET. | K09, J03 |
| R5 | A06 a P10: po odečtení poplatku 102 Kč jde do EET při jednorázové úhradě **2 550 Kč**, při doplatku po externí záloze 1 000 Kč **1 550 Kč**. | K09a, K09b |
| R6 | A10 a P07: host zaplatil **2 800 Kč**. Chybně evidovaných 3 000 Kč se opraví dvěma tržbami −3 000 Kč a +2 800 Kč. Hostovi se nic nevrací; skutečnou vratku řeší P06. | K06, K07, J01 |

## B. Připravit bezpečnou vývojovou základnu

**Závislost:** žádná. **Odpovídá:** vývoj. Smyslem je před úpravami doložit dnešní chování bez použití zákaznických dat.

- [x] **B01 – Oddělit testovací cesty.** Testovací konfigurace musí mířit na dočasnou SQLite, dočasná PDF a exporty. Automatický test nesmí otevřít provozní databázi ani skutečnou tiskárnu. Na lokálním stroji nejsou produkční data.
- [x] **B02 – Založit syntetické doklady.** [Sada `synthetic_receipts`](../tests/conftest.py) obsahuje běžný pobyt (P01), zapůjčení grilu (P14), pobyt s obecním poplatkem (A06), doplatek po uhrazené zálohové faktuře (P10) a plně uhrazený pobyt s nulovým doplatkem. [Test uložení a načtení](../tests/test_synthetic_receipts.py) používá dočasnou SQLite a ověřuje i zachování čísla dokladu `007` a čísla průkazu `0012`.
  - Spuštění z kořene projektu s nainstalovaným pytest: `python -m pytest -q tests\test_synthetic_receipts.py`
- [x] **B03 – Zafixovat výpočet ceny.** [Regresní testy](../tests/test_receipt_totals.py) na dokladech z B02 ověřují [výpočet ceny dokladu](../lib/Receipt.py#L291): řádkové částky za noc i jednorázové prádlo, obecní poplatek, přičtení a odebrání pomocné položky, vyloučení obou bezplatných položek a nezáporný doplatek. U P10 zůstává cena 2 652 Kč, po záloze 1 000 Kč je doplatek 1 652 Kč. Při zavedení EET neměnit ceník ani výpočty ubytování.
  - Spuštění z kořene projektu: `python -m pytest -q tests\test_receipt_totals.py`
- [x] **B04 – Zafixovat historii.** [Test dvojího uložení](../tests/test_synthetic_receipts.py) ověřuje dvě verze téhož dokladu po přidání grilu. Původní cena 2 652 Kč a doplatek 1 652 Kč zůstávají v historii. Pouze druhá verze (2 752 Kč, doplatek 1 752 Kč) je aktuální a načte se podle čísla dokladu.
  - Spuštění samostatně: `python -m pytest -q tests\test_synthetic_receipts.py -k second_save`
- [x] **B05 – Zachytit původní poruchové cesty.** [Testy formuláře](../tests/test_receipt_failures.py) kontrolují stav dočasné SQLite druhým spojením. Níže je výchozí stav před etapou C pro obě tlačítka [formuláře](../form2.py).
  - **Selhání SQLite před C04:** žádná uložená verze, přesto se spustilo PDF. „Uložit a vytisknout“ pokračovalo na termotisk, „Pouze uložit“ zamklo formulář. Testy již ověřují opravené chování C04.
  - **Selhání PDF před etapou C:** jedna uložená verze, výjimka se předala volajícímu, termotisk se nespustil. **Selhání termotisku před C06:** jedna uložená verze, obsluha viděla chybu, tlačítko zůstalo aktivní. Testy již ověřují uzamčení dokladu a samostatné opakování tisku.
  - Spuštění: `python -m pytest -q tests\test_receipt_failures.py`
- [x] **B06 – Oddělit testy od uživatelského rozhraní.** [Sdílené testovací pomůcky](../tests/conftest.py) načítají Tkinter a model dokladu až na vyžádání, používají dočasné cesty a blokují navazování síťových spojení. [Testy formuláře](../tests/test_receipt_failures.py) používají skryté okno a náhrady dialogů, PDF a tiskárny. Při chybějícím průkazu ověřují hlášení bez zápisu a výstupů.
  - Sběr testů nevyžaduje Tkinter ani tiskové knihovny. Nové testy platebních pravidel mají pracovat s prostými hodnotami bez formuláře, `tk_root` a `synthetic_receipts`.
- [x] **B07 – Připravit řízené hodiny a dopravu zpráv.** [Testovací pomůcky](../tests/eet_fakes.py) poskytují pevný čas s pásmem (`ManualClock`), předem určené pořadí UUID (`uuid_sequence`) a místní náhradu přenosu (`ScriptedTransport`). Při `ConnectionError` server zprávu nedostane. Při `TimeoutError` se zpráva nejprve zaznamená jako přijatá a teprve pak se simuluje ztráta odpovědi.
  - [Testy B07](../tests/test_eet_fakes.py) ověřují také oba přechody času v ČR pomocí výslovných posunů UTC a opakování po ztrátě odpovědi. Spuštění bez Tkinteru a tiskových knihoven: `python -m pytest -q tests\test_eet_fakes.py`

**Výstup B:** všech 27 testů prošlo na syntetických datech bez skutečného tisku a odesílání tržeb. Spuštění celé sady z kořene projektu: `python -m pytest -q tests`. Testy přenosu ověřují místní simulaci, nikoli klienta FS nebo přejímku etapy K.

## C. Opravit tok dokladu ještě bez EET

**Závislost:** B. **Odpovídá:** vývoj. **Stav:** C01–C08 dokončeny a ověřeny na syntetických dokladech bez fiskálního napojení.

- [x] **C01 – Přečíst skutečný obsah formuláře.** [Kontrola řádků](../lib/ReceiptUIRenderer.py) se spouští při opuštění pole i před potvrzením. Obě tlačítka převezmou právě zadané počty a dny, přepočtou změněné řádky, cenu i doplatek. [Testy formuláře](../tests/test_receipt_failures.py) ověřují potvrzení bez opuštění pole a zastavení při neplatném vstupu.
- [x] **C02 – Oddělit validaci dokladu a platby.** [Validátor dokladu](../lib/ReceiptValidator.py#L6) nadále kontroluje jméno, průkaz, adresu a textové datum. Uložení dokladu není inkaso a může mít nulový doplatek. [Validátor nového inkasa](../lib/PaymentValidator.py) je pro samostatný úkon v etapě F: vyžaduje kladnou částku v celých Kč, hotovost nebo QR a čas s pásmem, nikoli údaje hosta. [Testy inkasa](../tests/test_payment_validation.py) běží bez Tkinteru.
- [x] **C03 – Sjednotit obě cesty uložení.** „Uložit doklad“ i „Uložit a vytisknout“ volají [společnou operaci](../form2.py#L378) se stejnou validací, jedním zápisem a jedním vytvořením PDF. Volba tisku určuje pouze termotisk.
- [x] **C04 – Přestat po selhání DB hlásit úspěch.** Obě tlačítka při neúspěšném zápisu zastaví zpracování bez PDF, tisku či zamčení formuláře. Hlášení doporučuje po odstranění chyby zopakovat uložení, nikoli výběr peněz. [Testy](../tests/test_receipt_failures.py) ověřují i to, že po opakování vznikne jediná verze.
- [x] **C05 – Oddělit nový doklad od editace.** Neúspěšné hledání vyčistí údaje hosta a zamkne formulář. Nový doklad nemá `version_id`, načtený nese ID řádku SQLite. [Úložiště](../lib/ReceiptDataManager.py) při zápisu odmítne obsazené číslo nového dokladu i editaci zastaralé verze. Předchozí verze zůstávají v historii.
- [x] **C06 – Opravit výsledek termotisku.** [Správce tiskárny](../lib/ReceiptPrinterManager.py) vrací úspěch, nedostupnost nebo chybu tisku a uzavírá spojení po každém pokusu. Doklad se zamkne ihned po úspěšném zápisu. Při poruše může obsluha zopakovat jen termotisk bez nového zápisu či PDF, nebo tisk zrušit.
- [x] **C07 – Zavést „Vytisknout kopii“.** Tlačítko je dostupné po uložení nebo načtení dokladu. Kopie čte podle čísla a ID verze, nikoli z rozepsaných polí nebo z novější verze. Použije uložené řádkové částky, cenu a doplatek; jednotkovou cenu zobrazí z uloženého mezisoučtu a počtu účtovaných jednotek. [Test pěti kopií](../tests/test_receipt_failures.py) ověřuje i změnu ceníku a absenci dalšího zápisu a PDF.
- [x] **C08 – Opravit popis způsobu úhrady ve výstupech.** [Termotisk](../lib/Printer.py#L40) a [PDF](../template/receiptTemplate.html#L167) vycházejí z téže uložené verze. [ODS](../lib/ReceiptDataManager.py#L324) a [měsíční archiv](../archiver.py#L142) čtou aktuální uložené verze včetně čísel s úvodními nulami. Všude se uvádí QR „ano/ne“ bez předpokladu hotovosti. Opakování vytvoření PDF neprovede další zápis.

**Převzetí C:** `python -m pytest -q tests` – prošlo 59 testů etap B a C. V samostatném scénáři P10 po simulované poruše tiskárny, pěti kopiích a vytvoření měsíčního archivu zůstala v dočasné SQLite jediná nezměněná verze: cena 2 652 Kč, záloha 1 000 Kč, doplatek 1 652 Kč. Výstupy nezaložily platbu ani neodeslaly tržbu. Ověřeny byly soubory PDF a ODS; fyzická tiskárna byla nahrazena simulací.

## D. Navrhnout platební model a identifikátory

**Závislost:** A. **Odpovídá:** vývoj. **Stav:** D01–D09 dokončeny. [Platební model](../lib/Payment.py) pracuje bez GUI, databáze a síťových volání. Trvalé uložení jeho vazeb a operací v SQLite je předmětem etapy E, potvrzování plateb ve formuláři etapy F.

| Záznam | Co má identifikovat | Co identifikovat nemá |
|---|---|---|
| `case_id` – případ/pobyt | Jedno vyúčtování napříč verzemi dokladu | Samostatnou evidenci rezervací či zálohových faktur |
| `receipt_version_id` | Konkrétní uloženou podobu dokladu | Přijetí peněz |
| `payment_id` | Jeden skutečný pohyb peněz | Jeden síťový požadavek |
| `operation_key` | Jeden potvrzovací úkon obsluhy, i když se opakuje kliknutí | Všechny platby stejné částky |
| `porad_cis` | Jednu logickou evidovanou tržbu | Číslo hostova OP ani každý nový pokus o spojení |
| `uuid_zpravy` | Jeden konkrétní pokus vůči FS | Trvalou identitu platby |
| `pok` | Potvrzení přijaté datové zprávy | Důkaz o tom, že odeslaná částka byla věcně správná |

- [x] **D01 – Svázat verze dokladu s vyúčtováním.** `ReceiptLink.from_saved` vyžaduje uloženou verzi a od E03 přebírá trvalé `case_id` z databáze. Při opravě se změní jen `receipt_version_id`. [Test opravy hosta](../tests/test_synthetic_receipts.py) ověřuje dohledání obou verzí dokladu `007` a odmítnutí cizího dokladu. Zálohová faktura sama případ nezakládá.
- [x] **D02 – Definovat obsah platby.** Neměnný záznam `Payment` nese vlastní `payment_id`, vazbu na vyúčtování a verzi, skutečný pohyb, část pro obec a EET, čas `paid_at` s pásmem (`dat_trzby`), způsob `cash`/`qr` a typ `collection`/`refund`. Vratka vyžaduje odkaz na původní platbu. Čas odeslání, UUID pokusu a POK nejsou součástí platby. [Testy modelu](../tests/test_payments.py) nepoužívají formulář.
- [x] **D03 – Vypočítat částku EET.** `calculate_eet_amount` počítá **EET = skutečný pohyb na recepci − část pohybu pro obec**. Podíl obce nesmí mít opačné znaménko ani překročit pohyb. P10: 1 652 − 102 = 1 550 Kč. Částečná vratka K09c: −584 − (−34) = −550 Kč.
- [x] **D04 – Peníze ukládat přesně.** [Kontrola částek](../lib/PaymentValidator.py) přijímá pouze celé Kč (`int`, měna `CZK`), ne haléře, cizí měny ani pravdivostní hodnoty. `format_eet_amount` připraví hodnotu pro H03 s tečkou a dvěma nulami (`1550.00`, `-550.00`) bez převodu přes `float`.
- [x] **D05 – Uplatnit pravidla položek.** `Settlement` ověřuje součet služeb, pomocné položky a obecního poplatku vůči ceně dokladu. Do EET patří služby a celá pomocná položka právě jednou bez ohledu na text a způsob inkasa. `Payment` nese verzi pravidel `A-0`. Neznámá položka, nejasný rozpad či nepodporovaný způsob vyvolají chybu, nikoli vynechání tržby.
- [x] **D06 – Oddělit fakturu od inkasa.** `depositInvoiceNumber` a `depositAmount` zůstávají na dokladu. Samotné číslo faktury nesnižuje doplatek. Kladná záloha vyžaduje číslo faktury a výslovné ověření úhrady podle výpisu (`deposit_verified`); bez něj model vyžádá kontrolu. P10: z ceny 2 652 Kč se 1 000 Kč odečte jen při návrhu doplatku. Nevzniká platba za zálohu ani inkaso při nulovém doplatku.
- [x] **D07 – Vymezit hranici vyúčtování.** `SettlementReviewRequired` zastaví zpracování při záloze nad cenu pobytu, inkasu nad doplatek nebo doplatku, který nepokrývá celý poplatek obci. Obsluha dostane důvod k prověření, nevznikne automatická vratka ani kredit. P12 zůstává mimo rozsah.
- [x] **D08 – Stanovit pravidlo proti dvojkliku.** V [modelu úkonů](../lib/PaymentOperations.py) má jedno potvrzení stálý `operation_key` (UUID). Shodný pokyn vrátí původní výsledek, změna částky, rozpisu, verze dokladu, způsobu či času vyvolá `OperationConflict`. [Test K12 na úrovni modelu](../tests/test_payment_operations.py) rozlišuje dvojklik od dvou hostů platících po 500 Kč. Ochrana mezi procesy a po restartu vyžaduje E04 a E08.
- [x] **D09 – Rozlišit vratku, opravu a opakování.** [Záznam pohybu](../lib/PaymentOperations.py#L157) ověří původní inkaso, způsob vrácení a nevrácený zůstatek služeb i obce. P06 znamená dva pohyby a dvě tržby (+3 000, −200 Kč). Při nulovém podílu kempu nevznikne nulová tržba.
  - **P07:** ke skutečně přijatým 2 800 Kč je doložena chybná tržba +3 000 Kč (`existing_sale`). [Oprava](../lib/PaymentOperations.py#L207) založí společně −3 000 Kč a +2 800 Kč s vlastními čísly a odkazem na originál. Nejde o vratku ani další inkaso. Opakovaný pokyn vrátí stejnou dvojici.
  - **Technické opakování:** [další pokus](../lib/PaymentOperations.py#L256) používá stejnou tržbu včetně `porad_cis`, částky a `dat_trzby`. Liší se `uuid_zpravy`, `dat_odesl` a příznak `prvni_zaslani`. Jde o místní záznam, ne o přenos ani potvrzení FS.

**Převzetí D:** `python -m pytest -q tests` – 103 úspěšných testů etap B–D. Samostatně prošlo 51 testů plateb s nedostupným Tkinterem, SQLite a tiskovými knihovnami. Vazbu na konkrétní verze ověřují navíc [syntetické doklady](../tests/test_synthetic_receipts.py) v dočasné SQLite. Model dostává čísla tržeb od volajícího; jejich trvalou rezervaci zajistí E07.

## E. Založit databázi nové sezóny a zajistit bezpečné zápisy

**Závislost:** B a D. **Stav:** E01–E12 dokončeny na testovacích datech. **Dotčená oblast:** [databáze sezóny](../lib/SeasonDatabase.py) a [úložiště dokladů](../lib/ReceiptDataManager.py). Jde o čistou instalaci bez migrace. Archiv se neupravuje. Historie verzí, provozní zálohování a obnova nové databáze zůstávají povinné (C05, J04–J06).

- [x] **E01 – Založit a označit nové schéma.** `create_database` zakládá výhradně nový soubor. Schéma, `PRAGMA user_version = 1` a oba čítače vzniknou v jedné transakci. Pokladna ani archiv při startu nevytvářejí soubor a nemění strukturu. Chybějící `mainDbFile`, neplatné schéma či čítač zastaví start s vysvětlením. [Testy založení a kontroly](../tests/test_season_database.py).
- [x] **E02 – Nastavit první číslo dokladu a dolní mez číslování.** Před sezónou v [config.json](../config.json) nastavit `mainDbFile` na **novou, neexistující cestu**. Do [receipt_nr_counter.cfg](../config/receipt_nr_counter.cfg) zadat na jediném řádku **příští číslo k vydání**, nikoli poslední použité číslo. Při založení databáze je to první číslo sezóny, při každém dalším startu Účtenek dolní mez podle E07.
  - Z adresáře s konfigurací jednorázově spustit `python -m lib.SeasonDatabase --create`. Vyžaduje SQLite 3.37+ (tabulky `STRICT`). Následně spouštět aplikaci obvyklým způsobem. Existující soubor nepřepisovat ani nemazat.
  - Soubor je povinný při založení databáze. **Pokud při běžném startu chybí, pokračuje se podle SQLite.** Existující soubor musí být čitelný a obsahovat kladné celé číslo o nejvýše 19 číslicích (max. `9223372036854775806`). Neplatný obsah zastaví založení nebo start pokladny s uvedením cesty, bez náhradní hodnoty `1`.
  - Aplikace soubor pouze čte. SQLite uchovává příští číslo i minimální šířku zápisu (`007` → `008`). Při zvýšení se šířka může rozšířit podle souboru, nikdy se nezkrátí. Číslo vydaného dokladu zůstává textové.
- [x] **E03 – Přidat vazbu na verze dokladů.** Při prvním zápisu se ve stejné transakci založí `receipt_cases` s UUID, číslem dokladu a ID první verze. Editace, načtení po restartu i kopie původní verze používají tentýž případ. [Test vazby](../tests/test_synthetic_receipts.py) ověřuje i reset při založení nového dokladu.
- [x] **E04 – Přidat deník plateb a vratek.** [Deník](../lib/PaymentStore.py) ukládá neměnné pohyby s vazbou na vyúčtování a verzi. SQLite hlídá cizí klíče, unikátní klíč pokynu, znaménka, rozpad částek a u vratky také původní inkaso, jeho způsob a oba zbývající podíly. [Testy deníku](../tests/test_payment_store.py) ověřují opětovné načtení i odmítnutí neplatných pohybů.
- [x] **E05 – Přidat frontu fiskálních tržeb.** [Fronta](../lib/FiscalStore.py) uchová neměnnou částku, čas, číslo, identitu pokladny, prostředí a vazbu na pohyb. Stav se mění odděleně. Pro každý pokyn lze uložit každou část (`payment`, `reversal`, `replacement`) nejvýše jednou.
- [x] **E06 – Přidat deník odesílacích pokusů.** `start_attempt` ukládá UUID, pořadí, čas a příznak prvního pokusu. `finish_attempt` uloží výsledek, případný POK, čas přijetí a diagnostiku spolu se stavem fronty. Dokončený pokus nelze přepsat. Jde o místní evidenci, nikoli ověření odpovědi FS (H09).
- [x] **E07 – Přidělovat čísla v SQLite.** Při každém startu [pokladny](../form2.py) po ověření databáze proběhne [číselné porovnání](../lib/SeasonDatabase.py#L352) hodnoty z E02 s `counters.next_value` pro `receipt` ve zvoleném prostředí. Pouze vyšší hodnota zvýší čítač v jedné transakci **přesně na číslo ze souboru**. Stejná nebo nižší hodnota nezmění číslo ani šířku. Archivace ani běžné načítání dokladů kontrolu nespouštějí.
  - Příklad: SQLite nabízí `168`, soubor obsahuje `200`. Po restartu dostane první nový doklad `200`, nikoli `201`. Až jeho úspěšné uložení posune čítač na `201`. Další start se souborem `200` ponechá `201`. Přeskočená čísla se nedoplňují, vydané doklady se nemění.
  - Rozepsaný doklad zobrazuje jen návrh. [Úložiště](../lib/ReceiptDataManager.py) při prvním uložení přidělí číslo a posune čítač ve stejné transakci. Zrušení návrhu, neúspěšný zápis, editace ani tisk kopie nespotřebují další číslo. Chyba čítače zápis zastaví bez náhradního `1`.
  - **Fiskální řadu `porad_cis` vést odděleně.** Nastavení E02 ji neovlivňuje. Inkaso, vratka a obě části opravy mají vlastní čísla; technické opakování používá původní číslo tržby.
- [x] **E08 – Zapsat úkon atomicky.** `save_with_payment` ukládá verzi dokladu, vazby, pohyb, čísla a případnou tržbu v jedné transakci. `correct_sale` zapisuje obě části P07 společně s opravnou verzí bez dalšího pohybu. Stejný pokyn vrátí původní výsledek i po restartu, změna obsahu vyvolá konflikt. Při chybě se vrátí i posun čítačů. **Transakce neobsahuje síťové volání.** Tlačítka v řádku Doklad neprovádějí inkaso.
- [x] **E09 – Chránit souběžnou editaci.** Společná transakce kontroluje očekávanou verzi, číslo dokladu i případ. Nezměněný uložený doklad nepotřebuje další verzi. Neaktuální editace skončí konfliktem bez nové verze, pohybu, posunu čítačů či změny fronty.
- [x] **E10 – Ověřit čistou instalaci.** [Test čisté instalace](../tests/test_season_database.py) zakládá databázi na nové cestě z testovací konfigurace. Ověřuje prázdné doklady, vyúčtování, úkony, platby, frontu i pokusy, obě počáteční čísla, integritu a cizí klíče. Archiv předchozí sezóny a ODS zůstávají nedotčené.
- [x] **E11 – Ověřit externí zálohu bez importu.** [Test P10](../tests/test_payment_store.py) po opětovném otevření ověřuje číslo faktury a uhrazených 1 000 Kč na dokladu. Samotné uložení ani neověřená záloha nezaloží pohyb či tržbu. Po ověření vznikne právě jedno inkaso 1 652 Kč a jedna položka fronty na 1 550 Kč; 102 Kč patří obci. Bez importu zůstatků a bez kreditu.
- [x] **E12 – Otestovat přerušení, restart a souběh.** [Přerušení před potvrzením](../tests/test_season_database.py) vrátilo schéma i čítače a běžný start neúplnou databázi odmítl. [Testy restartu a souběhu](../tests/test_payment_store.py) ověřily verze, částky, obě řady, stav fronty, historii pokusů, integritu a cizí klíče. Dva procesy se stejným návrhem získaly `166` a `167`. Ze dvou editací stejné verze uspěla jedna a společný pokyn vydal jediný doklad `168`.

**Převzetí E:** `python -m pytest -q tests` – 139 testů etap B–E prošlo. Zkoušky proběhly v dočasných souborech bez produkčních dat a bez odesílání na FS. Po přerušení založení nepoužívat neúplný soubor jako provozní databázi; pro nové založení zvolit jinou, neexistující cestu.

**Infrastruktura podle A02:** jedna místní databáze SQLite na jediném počítači recepce. Nezavádět synchronizaci pokladen. Ochrana proti dvojkliku a dvěma oknům téže aplikace zůstává potřebná.

## F. Upravit práci recepce

**Závislost:** C a E. **Odpovídá:** vývoj spolu s recepční. **Stav:** F01–F08 ověřeny místně, F09 připraveno pro recepční. Bez identity pokladny se běžným spuštěním nezpřístupní finanční úkony. Pro nácvik není nutné zakládat provozní databázi.

- [x] **F01 – Rozlišit akce na obrazovce.** Ve [formuláři](../form2.py) jsou oddělené řádky Doklad a Platba. „Uložit doklad“, „Uložit a vytisknout“ ani „Vytisknout kopii“ nezaloží platbu. „Přijmout platbu“ a „Přijmout a vytisknout“ používají stejný transakční zápis před výstupy. „Vrátit platbu“ a „Opravit tržbu“ mají samostatná tlačítka (F06–F07). [Testy recepce](../tests/test_reception.py).
- [x] **F02 – Nahradit jediný příznak QR.** Pro nové inkaso je nutné vybrat „Hotovost“ nebo „QR na recepci“. Uložený příznak QR je pouze údaj dokladu, nikoli předvolba pro novou platbu. Pomocná položka zůstává volným textem bez další volby pro EET.
- [x] **F03 – Ukázat rozpad platby.** Před potvrzením se zobrazí „Právě přijímám“, způsob a okamžik platby, cena pobytu, úhrada předem, podíl obce a EET. Čas s pásmem se zaznamená při potvrzení, ne z data na dokladu. [Testy K02 a K14a](../tests/test_reception.py) ověřují i dokončení v 10:03 po výpadku v 10:00. Při ztrátě výsledku se dohledá původní klíč; [transakce](../lib/PaymentStore.py) odmítne druhé inkaso za stejné vyúčtování i s jiným klíčem.
- [x] **F04 – Zohlednit externí úhradu na konečném dokladu.** U kladné zálohy se vyžaduje číslo faktury a ověření podle výpisu. Změna čísla nebo částky ověření zruší. P10: z 2 652 Kč po externí úhradě 1 000 Kč vznikne jen doplatek 1 652 Kč, z toho obec 102 Kč a EET 1 550 Kč. Bez příjmu zálohy, dalšího pohybu nebo kreditu.
- [x] **F05 – Rozpoznat nulový doplatek.** Plně uhrazený pobyt se uzavře přes „Uložit doklad“ nebo „Uložit a vytisknout“. Nevznikne pohyb, zpráva ani posun fiskálního čítače. Přeplatek nebo nepokrytý poplatek obci vyžaduje kontrolu, i když formulář zobrazuje nulu.
- [x] **F06 – Zavést vratku navázanou na původ.** Pro částečnou vratku upravit položky bez uložení, zvolit „Vrátit platbu“ a v [dialogu](../lib/ReceptionDialogs.py) vybrat inkaso, částku a podíl obce. Kontrolují se oba zůstatky i soulad s opraveným dokladem. „Vyplnit celý zůstatek“ při úplném stornu bez externí zálohy vynuluje položky po potvrzení. Vratka používá původní způsob, bez důvodu a dalšího souhlasu. Nová verze, záporný pohyb a případná záporná tržba vznikají společně. [Testy P06, K09c a storna](../tests/test_reception.py) ověřují i PDF a kopii.
- [x] **F07 – Oddělit opravu od vratky.** Překlep před inkasem a změna údajů hosta mění jen verzi. Po inkasu nelze změnit částky pouhým uložením. „Opravit tržbu“ je k dispozici jen pro dosud neopravenou, potvrzenou tržbu (i s varováním), která neodpovídá inkasu. V jedné transakci vzniknou opravný doklad a dvojice podle D09, bez výplaty, důvodu a přepsání originálu. [K07 a K25](../tests/test_reception.py) a [návrat celé transakce](../tests/test_payment_store.py) ověřeny místně.
- [x] **F08 – Zobrazit nezávislé výsledky.** [Pevné zápatí](../lib/ReceptionDialogs.py) odděluje doklad, platbu/vratku, EET, PDF a termotisk. Po načtení se stav pohybů a všech tržeb obnoví ze SQLite. Čekání, nejistá odpověď, odmítnutí, potvrzení a varování se nezaměňují. Výsledky PDF a tisku platí pro aktuální pokus. Chyba tisku neruší platbu; úspěšná kopie nezakryje selhání PDF.
- [ ] **F09 – Vyzkoušet obsluhu bez vývojáře.** [Spuštění nácviku](../nacvik_recepce.bat) a [postup pro recepci](./README.md#nácvik-recepce-f09) jsou připravené. Zbývá, aby recepční samostatně dokončila cvičnou QR platbu při poruše tiskárny, neopakovala inkaso a vysvětlila rozdíl mezi úhradou, obecním poplatkem a tržbou pro FS.

**Technické ověření F:** `py -B -m pytest -p no:cacheprovider -q tests` – 175 testů B–F prošlo. [Automatický scénář F09](../tests/test_reception.py#L636) běží v dočasné SQLite. Při samostatné zkoušce formuláře potvrdilo druhé spojení před prvním tiskem i pěti kopiemi jedinou platbu 2 652 Kč, obec 102 Kč a jedinou čekající tržbu 2 550 Kč. Bez komunikace s FS. Automatický test nenahrazuje samostatnou zkoušku recepční.

## G. Připravit identitu pokladny, certifikáty a instalaci

**Závislost:** A01–A02 a A04; lze dělat souběžně s C–F. **Odpovídá:** správce a vývoj. Vývoj na Playgroundu může začít bez produkční registrace kempu v DIS+.

**Dvě adresy, dva nezávislé módy zprávy.** „Produkční test“ není třetí server. Jde o ověření spojení na produkční adrese s produkční identitou a `Hlavicka.overeni="true"`. Playground je samostatné neprodukční prostředí pro vývojáře. Místní nácvik F09 (`--demo`) se nepřipojuje ani k jednomu serveru.

| Profil `eetEnvironment` | Adresa služby podle FS | Identita pro podpis požadavku |
|---|---|---|
| `playground` | `https://pg.trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4` | Testovací pokladní certifikát ze sady FS a jemu odpovídající testovací EIČ, testovací jednotka a pokladna. Výhradně smyšlené tržby. |
| `production` | `https://trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4` | Skutečné EIČ kempu, přidělená evidenční jednotka, označení pokladny a produkční pokladní certifikát. Platí i při pouhém ověření spojení. |

**Přepínače v [config.json](../config.json)** (výřezy bez údajů profilů, [příklad nastavení](./README.md#nastavení-profilu-eet-g02)). Správce mění konfiguraci při zavřené pokladně. Změna se uplatní po restartu, bez úpravy kódu. Samotné načtení nastavení není připojení k FS.

| Účel | Nastavení | Úspěšná odpověď FS |
|---|---|---|
| Ověření produkčního spojení | `{"eetEnvironment":"production","eetMode":"verification"}` | `Chyba kod="0"` bez POK. Tržba se neeviduje. |
| Ověření spojení s Playgroundem | `{"eetEnvironment":"playground","eetMode":"verification"}` | `Chyba kod="0"` s `test="true"`, bez POK. |
| Vývojový test včetně potvrzení | `{"eetEnvironment":"playground","eetMode":"normal"}` | `Potvrzeni test="true"` a testovací POK končící `-ff`. Není dokladem produkční evidence. |
| Skutečná evidence až po L04 | `{"eetEnvironment":"production","eetMode":"normal"}` | Pouze ověřené produkční potvrzení s POK podle H09, bez příznaku testu. |

**Podklady FS:** [popis rozhraní 1.2, kap. 2.2](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf#page=9), [aktualizace 1.2b ze 16. 12. 2026, tabulka 1](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2b.pdf#page=11), [popis položek, str. 6 a 16–17](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf#page=6). Adresy a certifikáty: [Playground, kap. 2–3](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_playgr-4.pdf#page=5) a [produkce, kap. 2–3](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf#page=5).

- [x] **G01 – Připravit identity samostatně pro vývoj.** [Identita pokladny](../lib/RegisterIdentity.py) kontroluje formáty podle XSD. Pro Playground ověřeno testovací EIČ `CZ8551015704` proti veřejnému certifikátu ve vzoru FS, jednotka `202`, pokladna `HORKA-PG-01`. [Podklady k oběma identitám](./README.md#identity-eet-g01).
  - [ ] **Produkční registrace (G01) před prvním spojením s produkcí:** oprávněná osoba v DIS+ ověří EIČ provozovatele z A01, ohlásí jednotku recepce, převezme její označení a získá pokladní certifikát. EIČ neodvozovat z IČO. Ověřit jedinečnost označení `HORKA-01`. Tento úkon není proveden ani vyžadován pro Playground.
- [x] **G02 – Rozšířit [konfiguraci](../lib/Config.py) o volbu profilu a módu.** `eetEnvironment` vybírá pevnou adresu z tabulky a profil `eetProfiles.playground` nebo `eetProfiles.production`, nikoli výchozí adresu z WSDL. Vyžaduje se jen aktivní profil: identita, odkazy na certifikát s klíčem a autority podle účelu, mezní doba od 2 000 ms. `eetMode` určuje `overeni`: pro `verification` hodnotu `true`, pro `normal` se atribut vynechá. [Testy](../tests/test_eet_config.py) zahrnují všechny čtyři kombinace a odmítnutí neúplného nastavení.
- [x] **G03 – Oddělit data i při přepnutí.** [Playground](./README.md#oddělená-data-playgroundu-g03) má vlastní SQLite s označením prostředí (`application_id`), čítače, frontu, zálohy a výstupy. [Zahájení pokusu](../lib/FiscalStore.py#L121) ověřuje identitu i při opakování. `verification` neotevírá pokladnu ani nevyřizuje frontu. [Zkouška přepnutí](../tests/test_eet_config.py) zachovala oba soubory a po návratu umožnila opakovat tutéž tržbu. Ostrá produkce zůstává blokovaná do L04.
- [ ] **G04 – Vyzkoušet podepisování na skutečné cílové platformě.** Na vývojových Windows prošla [samostatná zkouška](./README.md#samostatná-zkouška-na-čistých-windows-g04) s Pythonem 3.13.4, Windows PowerShell 5.1, .NET `SignedXml` a dvěma dočasnými klíči CNG. Prověřen podpis těla SOAP i ověření simulované odpovědi odlišným klíčem, nikoli připojení k FS. **Čeká na zopakování na čistých cílových Windows.** Spuštění bez balíčků Pythonu na vývojovém počítači nenahrazuje čistou instalaci systému. Do té doby nezačínat G05–G08.
- [ ] **G05 – Zvolit ochranu soukromého klíče.** Preferovat chráněné úložiště Windows, pokud s ním podpisová vrstva ověřeně pracuje. Jinak zvolit schválenou chráněnou variantu pro `.p12`. Heslo, klíč ani balíček certifikátu nesmějí skončit v běžném JSON, repozitáři, PDF, ODS či diagnostickém exportu.
- [ ] **G06 – Zkontrolovat aktivní profil při startu.** Trvale zobrazit prostředí i mód. Ověřit shodu EIČ a certifikátu, příslušnost certifikátu k prostředí, oddělení databází, dostupnost klíče pod účtem recepce, čas počítače a expiraci. Při chybějící, neznámé či neslučitelné volbě vysvětlit chybu a neodesílat; nikdy automaticky nepřejít na druhý server nebo do ostrého módu. Zachovat místní záznamy již přijatých plateb. Samotná změna prostředí nesmí aktivovat ostrou produkci bez L04.
- [ ] **G07 – Navrhnout obnovu a zneplatnění.** Produkční pokladní certifikát má podle provozní dokumentace platnost 366 dní. Pro první verzi stačí ruční obnova s konkrétním vlastníkem a např. upozorněním 30, 14 a 7 dní předem. Vyzkoušet výměnu s čekající položkou ve frontě.
- [ ] **G08 – Ověřit distribuci.** Doplnit potřebné závislosti a schéma do [instalačního postupu](../install_libraries.bat) a případně [balení aplikace](../form2.spec). Ověřit přesně tu variantu spuštění, kterou používá recepce. Klíče ani ostrou konfiguraci nepřibalovat.

**Převzetí G:** Bez produkčních údajů spustit profil Playground. S místní náhradou služby vyzkoušet přepnutí `playground → production → playground` po restartu s čekající položkou. Ověřit cílovou adresu, identitu, mód, označení v okně a zachování původní fronty. Záměna certifikátů, společná databáze nebo neznámá hodnota musí přenos zablokovat. Skutečné odpovědi ověřit po implementaci klienta v K17.

## H. Implementovat samotný klient EET

**Závislost:** B, D a G; pro vývoj na Playgroundu stačí připravený testovací profil G. **Výstup:** modul nezávislý na Tkinteru, tiskárně a údajích hosta. Technický popis má verzi **1.2b**, zatímco zveřejněné WSDL a XSD mají verzi **4.1**; nejde o stejná čísla verzí.

- [ ] **H01 – Převzít oficiální kontrakt.** Připnout ověřenou verzi [WSDL](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETServiceSOAP.wsdl) a [XSD](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETXMLSchema.xsd). Nenačítat schéma z internetu při každé platbě. Připravit postup vědomého přechodu na novou verzi.
- [ ] **H02 – Sestavit pouze povolená data.** Pro vlastní tržbu mapovat `eic_popl`, `id_jednotky`, `id_pokl`, `porad_cis`, `dat_trzby` podle A05 a `celk_trzba` podle D03 a D09. Neposílat jméno, průkaz, adresu hosta, položky pobytu, sazby DPH ani lokální označení způsobu úhrady.
- [ ] **H03 – Ověřit formáty před odesláním.** Celé Kč z A11 zapsat v XML s tečkou a právě dvěma desetinnými místy (`2000.00`, `-550.00`). Čas na sekundy s pásmem. Číslo pokladny a pořadové číslo validovat podle XSD, ne podle pravidel pro číslo zákaznického dokladu.
- [ ] **H04 – Vynechat nepoužitá pole.** Podle A01 nejde o pověření za jiného poplatníka. Neposílat `eic_poverujiciho` ani `povereni_vice_popl`. Externí zálohová faktura není kredit; nepoužít `urceno_cerp_zuct` ani `cerp_zuct`.
- [ ] **H05 – Vytvářet hlavičku pro konkrétní pokus.** Vygenerovat `uuid_zpravy`, `dat_odesl`, `prvni_zaslani` a podle zvoleného módu `overeni`. `dat_odesl` není původní čas platby; při opakování se může lišit i datem.
- [ ] **H06 – Podepsat správnou část zprávy.** SOAP 1.1, WS-Security 1.1, podpis pouze `soap:Body`, Exclusive C14N, SHA-256, RSA-SHA256 a X.509 v `BinarySecurityToken`. Výsledek porovnat s [oficiálním vzorem zprávy](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/CZ00000019.eet.v4.req.xml); kontrolovat i limit celé obálky 12 kB.
- [ ] **H07 – Implementovat přenos.** `OdeslaniTrzby`, HTTP/1.1 přes HTTPS, TLS 1.2 nebo vyšší, `SOAPAction` dle WSDL. Ověřovat server a jméno domény; nepoužívat pevnou IP. Pokladní certifikát slouží k podpisu zprávy, nejde o náhradu kontroly TLS.
- [ ] **H08 – Oddělit cílové prostředí od módu zprávy.** Playground a produkce jsou dvě adresy. Ostrý a ověřovací mód jsou dvě nastavení zprávy. Platný technický test není platná produkční evidence.
- [ ] **H09 – Ověřit potvrzení.** Před uzavřením tržby ověřit podpis FS pro správné prostředí, shodu UUID s pokusem a přítomnost POK. Samotné HTTP 200 nestačí. POK s varováním uložit jako přijetí s varováním, nikoli jako důvod odeslat tržbu znovu.
- [ ] **H10 – Rozlišit chyby.** Např. `-1` je dočasná technická chyba, `3` neplatné XML, `4` neplatný podpis. `Chyba kod="0"` při ověření znamená úspěch zkoušky **bez POK**. Vadný podpis odpovědi či cizí UUID nejsou důkazem přijetí ani důvodem založit novou platbu.
- [ ] **H11 – Vrátit aplikaci jednoznačný výsledek.** Přijetí, přijetí s varováním, dočasná nedostupnost, odmítnutí, nejistý výsledek nebo ověřovací test. K diagnostice uložit kód, čas a případné `X-Global-Transaction-Id`; do běžného logu nevypisovat celé zákaznické záznamy či tajemství.

## I. Zajistit okamžité odeslání, opakování a lhůty

**Závislost:** E a H. Základní pravidlo: **fronta je pojistka proti ztrátě platby, nikoli možnost odesílat tržby až při uzávěrce.**

- [ ] **I01 – Vyvolat první pokus přímo z platební operace.** Podle A05 a A12 zahájit přenos okamžitě po úspěšném místním zápisu inkasa, vratky nebo opravy. U QR nečekat na připsání na účet. Novou tržbu nenechat čekat za dávkou starých výpadků. Tisk ani tvorba PDF nesmějí první pokus spouštět, zdržovat či opakovat.
- [ ] **I02 – Zabránit souběžnému odeslání stejné položky.** Jeden odesílatel si položku v krátké transakci převezme a zapíše zahájený pokus. Druhá instance tutéž práci nezíská. Poté uvolnit databázi a teprve volat síť.
- [ ] **I03 – Dodržet mezní dobu odezvy.** Podle § 19 nejméně **2 sekundy** a s ohledem na podmínky pokladny. Uživatelské rozhraní při čekání nesmí působit tak, že recepční má inkaso potvrdit podruhé.
- [ ] **I04 – Potvrzení uložit atomicky.** Ověřený POK, čas přijetí, varování a stav operace zapsat společně. Po úspěšném zápisu se tržba běžným opakováním ani restartem znovu neposílá.
- [ ] **I05 – Rozlišit „nepokusili jsme se“ a „nepřišla odpověď“.** Jestli po uložení platby žádný pokus nezačal, jde o první pokus. Jestli byl pokus zahájen a chybí důvěryhodná odpověď, výsledek je nejistý. To není další inkaso ani důkaz, že FS tržbu nedostala.
- [ ] **I06 – Opakovat podle metodiky FS.** Při chybějícím potvrzení zopakovat **tatáž `Data`**: zejména původní částku, čas tržby, pořadové číslo a identitu pokladny. Nové jsou UUID pokusu, čas odeslání a podpis; `prvni_zaslani=false`. Není nutné čekat na prokázání nepřijetí nedoručené odpovědi. Neslibovat „právě jednou v síti“; zaručit jednu místní platbu a dohledatelné pokusy.
- [ ] **I07 – Zamezit nekonečnému opakování vadného požadavku.** Síťový výpadek nebo dočasnou chybu opakovat s omezeným odstupem. Vadný podpis či formát přepnout do stavu pro opravu a upozornit správce. Nezakládat automaticky zápornou opravu k tržbě, o níž není známo, zda ji FS přijala.
- [ ] **I08 – Hlásit zákonnou lhůtu.** Po pominutí příčiny odeslat bezodkladně; mezní lhůta je **48 hodin od uskutečnění tržby**, ne od restartu ani od posledního pokusu. Před vypršením upozornit odpovědnou osobu. Po lhůtě nic nemazat – povinnost nezanikla.
- [ ] **I09 – Ošetřit zavření aplikace a smíchání směn.** Při startu obnovit neuzavřené pokusy; při konci směny ukázat nejstarší čekající položku a kdo ji převzal. Pokud recepční počítač zůstává vypnutý přes noc nebo celé dny, schválit jiný konkrétní způsob včasného odeslání. Samotné „zkusíme to při příštím spuštění“ nestačí.

## J. Připravit uzávěrku, dohled a obnovu po havárii

**Závislost:** I. **Odpovídá:** správce a účetní. Běžný restart a obnova staré databáze musí mít odlišné chování.

- [ ] **J01 – Zobrazit denní přehled.** Oddělit skutečná inkasa a výdeje, částky pro obec a fiskální tržby včetně oprav. Zobrazit počty a částky potvrzených, čekajících a odmítnutých tržeb. Sčítat podle čísel tržeb, nikoli UUID pokusů. Opravná dvojice P07 není nový výběr a výdej hotovosti.
- [ ] **J02 – Umožnit dohledání problému.** Z čísla dokladu najít jeho platby a z platby všechny pokusy, časy a výsledky. Pro podporu stačí fiskální identifikátory; běžný diagnostický export nepotřebuje osobní údaje hosta.
- [ ] **J03 – Nastavit denní odsouhlasení.** Recepce porovná hotovost a QR zvlášť s deníkem plateb a vratek. Vykázat zvlášť část pro obec včetně vráceného poplatku. Účetní porovná vlastní příjem s tržbami podle stavu, dohledá opravy a případné časové rozdíly. U P09 rozdělit inkaso 1 250 Kč na 50 Kč pro obec a 1 200 Kč pro EET. U P10 je denní inkaso recepce 1 652 Kč, nikoli celých 2 652 Kč.
- [ ] **J04 – Zálohovat provozní databázi i pohyby mezi snímky.** Místo [kopírování otevřeného souboru](../lib/ReceiptDataManager.py#L298) pořizovat konzistentní snímky přes SQLite backup API včetně čítačů a ověřit jejich čitelnost. Stanovit frekvenci záloh a nezávisle uchovat podklady o následných platbách, vydaných číslech a potvrzeních. Určit odpovědnost, přístup a dobu uchování s účetní.
- [ ] **J05 – Ověřit obnovu bez sítě.** Starou zálohu otevřít v režimu obnovy, kde je odesílač vypnut **nezávisle na tom, co je uloženo v obnovené DB**. Prostý návrat souboru nevrací zpět tržby u FS.
- [ ] **J06 – Před uvolněním obnovené pokladny sesouhlasit rozdíly.** Dohledat platby po čase snímku, již vydaná čísla a potvrzené tržby. Ověřit návaznost obou číselných řad; dolní mez dokladů z E02 nenahrazuje kontrolu vydaných čísel ani obnovu řady EET. Nejasný případ rekonstruovat z dostupných podkladů; nepouštět hromadně všechny položky, které ve staré kopii vypadají jako čekající. Ověřené čekající platby pak pokračují podle I.
- [ ] **J07 – Sepsat krátké provozní postupy.** Samostatný návod pro: výpadek internetu, odmítnutý certifikát, chybějící POK, plný disk, poruchu tiskárny, obnovu DB a náhradní pokladnu. U každého uvést, co obsluha smí zopakovat a co **nesmí** zadat jako novou platbu.

## K. Přejímací zkoušky před nasazením

**Závislost:** F a J. Část případů má být automatizovaná s místní náhradou služby, část se ověří na čistých Windows a syntetických datech v Playgroundu. Následující tabulka je **návrh testů, ne tvrzení, že již proběhly**. „Počet tržeb“ znamená logické fiskální operace, ne počet síťových pokusů.

Označení P01–P14 odkazují na [příklady A12](./pravidla_kempu_etapa_A.md). U každé evidované operace ověřit **okamžitý první pokus po úspěšném zápisu**, bez čekání na tisk. Původní ID nepoužívaných případů zůstávají pro dohledání; nevyžadují implementaci příslušného způsobu úhrady.

| ID | Zkouška | Očekávaný výsledek |
|---|---|---|
| **K01** | Přijmout hotovost bez tisku; potom pětkrát vytisknout kopii a provést ODS/PDF archiv. | Jedna platba, jedna tržba. Čas převzetí při potvrzení, první pokus ihned i bez tisku. Kopie ani archiv nic neodesílají. |
| **K02** | Napsat počet nocí, neopustit pole a ihned potvrdit. | Uložená cena, zobrazený doplatek, poplatek pro obec a částka EET vycházejí ze stejného aktuálního vstupu. |
| **K03** | P01: QR na recepci za 2 000 Kč. Zobrazit kód, teprve potom host vydá příkaz. P02: QR z domova se nepoužívá. | Zobrazení kódu bez tržby. Při příkazu **1 tržba, 2 000 Kč**, nikoli až při připsání. Nenabízet vzdálené QR jako další kanál. |
| **K04** | P03: doplatek kartou po záloze převodem z domova. | **Mimo rozsah** podle A03 a A11. Karta se nepoužívá. Doplatek na recepci po externí záloze ověřuje K09b. |
| **K05** | P04: záloha a doplatek na recepci. | **Mimo rozsah** podle A08. Nevyžadovat příjem zálohy na místě. |
| **K06** | P06: hotovostní platba 3 000 Kč, později vráceno 200 Kč hotově za služby. | **2 tržby: +3 000 a −200 Kč; čistě 2 800 Kč.** Recepční provede sama, bez povinného důvodu. |
| **K07** | P07: host zaplatil 2 800 Kč, chybně evidováno 3 000 Kč. Vystavit opravný doklad a zopakovat pokyn dvojklikem. | **3 tržby: +3 000, −3 000, +2 800 Kč.** Jedna opravná dvojice, originál zachován. Skutečné inkaso i čistá tržba jsou 2 800 Kč. Žádná vratka 200 Kč ani další inkaso. |
| **K08** | P08: vratná kauce a její použití. | **Mimo rozsah** podle A09. Nezaměňovat se zálohou na pobyt. |
| **K09** | P09: úhrada 1 250 Kč včetně 50 Kč pro obec. | **1 tržba, 1 200 Kč** (`1200.00`). V uzávěrce vykázat 50 Kč pro obec odděleně. |
| **K09a** | A06: chatka 2 550 Kč a poplatek 102 Kč uhrazeny najednou. | **1 tržba, 2 550 Kč** (`2550.00`): 2 652 − 102 = 2 550 Kč. |
| **K09b** | P10: pobyt 2 652 Kč, z toho 1 000 Kč již uhrazeno na externí zálohovou fakturu. Doplatek na recepci 1 652 Kč zahrnuje celý poplatek 102 Kč. | **1 tržba, 1 550 Kč** (`1550.00`): 1 652 − 102 = 1 550 Kč. Za zálohu nevznikne další platba ani zpráva v Účtenkách. |
| **K09c** | A06: dřívější odjezd, vráceno 584 Kč včetně 34 Kč z obecního poplatku. | Jedna nová tržba **−550 Kč** (`-550.00`). Výdej −584 Kč, změna částky pro obec −34 Kč. |
| **K10** | P11: přenos nevyčerpané zálohy při nasazení. | **Mimo rozsah** podle A08. Sezóna začíná bez importu zůstatků. Doloženou externí úhradu na novém dokladu ověřují E11 a K09b. |
| **K11** | P12: přeplatek zálohy a jeho vrácení. | **Mimo rozsah** podle A08. Bez vypořádání přeplatků v Účtenkách. |
| **K12** | Dvojklik na úhradu 500 Kč; jiný host následně platí také 500 Kč. | První platba ani tržba se nezdvojí. Dvě skutečná inkasa různých hostů dají dvě různé tržby. |
| **K13** | Dvě okna současně ukládají první nové doklady při nastavení `166` a poté editují tutéž verzi. | Doklady dostanou `166` a `167`. Při konfliktu editace jedna změna uspěje, druhá dostane upozornění. Další nový doklad dostane `168`. |
| **K13a** | Založit testovací databázi s `007`, změnit soubor na `1`, restartovat před prvním uložením. Uložit doklad, vytisknout kopii a znovu restartovat. | První doklad má číslo `007`, druhý `008`. Úvodní nuly zůstanou i ve výstupech. Změna nastavení neovlivní řadu EET. |
| **K13b** | Vyzkoušet chybějící soubor, prázdný soubor, `0`, `-1` a `abc` při založení i běžném startu. Simulovat také chybějící databázi nebo vadný čítač. | Chybějící soubor z E02 nevadí pouze při běžném startu s platnou databází. Ostatní chyby se ohlásí bez vydání čísla, náhradního startu od `1` či přepsání dat. |
| **K13c** | Při příštím čísle `168` změnit soubor za běhu na `200`. Spustit archiv, poté restartovat Účtenky, uložit doklad a znovu restartovat. | Do restartu pokladny zůstane `168`, po něm se vydá `200`. Další návrh zůstane `201` i po restartu. Soubor, starší doklady a fiskální čítač se nezmění. |
| **K14** | Selže zápis do DB po přidělení čísla; v jiném běhu selže teprve PDF nebo tisk. | Při chybě DB se vrátí i posun čítačů, žádné odeslání ani hlášení úspěchu. Chyba výstupu nezablokuje první pokus. Opakování výstupu nepřidá doklad, platbu ani tržbu. |
| **K14a** | A05: v 10:00 dojde k technické poruše před uložením platby. Po restartu se přijetí podaří dokončit v 10:03. | Jedna platba, automaticky `dat_trzby` v 10:03, žádné zpětné nastavení na 10:00. První pokus ihned po zápisu, bez opětovného výběru peněz. |
| **K15** | Server přijme zprávu, odpověď se ztratí, pokladna se restartuje. | Jedna místní platba; při opakování totožná `Data` včetně původního `dat_trzby`, nové UUID, aktuální `dat_odesl` a `prvni_zaslani=false`. Operace se uzavře po ověřeném potvrzení. |
| **K16** | POK s varováním; neplatné XML; dočasná chyba; odpověď s cizím UUID. | Čtyři správně rozlišené výsledky. Žádné automatické opakování již potvrzené tržby kvůli varování. |
| **K17** | Podle G02 vyzkoušet oba módy Playgroundu a s produkční identitou pouze ověření spojení v produkci. | `overeni=true`: kód `0` bez POK v obou prostředích. Pouze Playground vrací `test="true"` a v běžném módu POK s koncovkou `-ff`. Žádná z těchto zkoušek nepotvrdí produkční tržbu. Nesoulad odpovědi s profilem hlásit jako chybu. |
| **K18** | Vyprší certifikát, vymění se certifikát, přejde se mezi letním a zimním časem. | Viditelná diagnostika; čekající platba po výměně nezmění původní čas, částku ani identitu. Časové pásmo je jednoznačné. |
| **K19** | Simulovat blížící se 48hodinovou lhůtu, její překročení a obnovu spojení. | Upozornění ve správný čas, nic se nesmaže a při obnovení proběhne příslušné odeslání. |
| **K20** | Obnovit snímek, ve kterém už později potvrzená tržba ještě vypadá jako čekající. | Režim obnovy nic sám neodešle. Po sesouhlasení se potvrzená tržba znovu nehlásí. |
| **K21** | Instalace na čisté cílové Windows pod účtem recepce. | Funguje podpis, ověření odpovědi, PDF i termotisk. Nejsou potřeba vývojářské nástroje ani kopírování hesla do konfigurace. |
| **K22** | Zkontrolovat skutečně sestavenou odchozí testovací zprávu a diagnostický export. | Ve zprávě není jméno hosta, adresa, číslo průkazu ani položky pobytu; v exportu není soukromý klíč ani heslo. |
| **K23** | P14: zapůjčení grilu 100 Kč jako volná pomocná položka, samostatně a pak v jiném dokladu se službou za 500 Kč. | Samostatně **1 tržba, 100 Kč**, v druhém případě **1 tržba, 600 Kč**. Bez kategorie a bez dvojího přičtení. |
| **K24** | A11, P05, P13: zkontrolovat nabídku způsobů, zadání haléřů a cizí měny, pokus o jiný způsob vratky. | Jen hotovost nebo QR na místě, vratka stejným způsobem. Bez karty a kombinací. Neplatnou částku odmítnout před zápisem, nezaokrouhlit. |
| **K25** | A10: opravit překlep před platbou, po inkasu změnit údaje hosta, potom plně stornovat a vrátit 1 034 Kč stejným způsobem (34 Kč pro obec). | Oprava překlepu ani změna údajů hosta nevytvoří tržbu. Za inkaso a storno jsou v EET jen **+1 000 a −1 000 Kč**. Recepční nepotřebuje další souhlas ani povinný důvod. |

## L. Přechod do ostrého provozu

**Závislost:** dokončená K. Podle [harmonogramu FS](https://eet.gov.cz/cs/o-eet/jaky-je-harmonogram-eet-2-0) běžný provoz začíná **1. 1. 2027**; lednový pilot již představuje standardní evidenci. Termín nenahrazuje přejímku.

- [ ] **L01 – Nacvičit čistou instalaci před sezónou.** V odděleném testovacím prostředí použít stejný instalátor jako pro ostrou pokladnu. Založit prázdnou databázi, ověřit první číslo, prázdné deníky a frontu, poté na syntetických dokladech ověřit pokračování řady po restartu. Nepoužívat kopii uzavřené sezóny.
- [ ] **L02 – Připravit ostrou sezónu.** Archiv ponechat odděleně. Zkontrolovat novou cestu databáze, zvolit první číslo dokladu podle E02 a ověřit samostatnou řadu tržeb. Po založení zkontrolovat čítače a prázdnou frontu bez vystavení zkušebního dokladu v produkci. Případné platby nové sezóny přijaté náhradním postupem podle L03 samostatně sesouhlasit, aby nevznikly duplicity.
- [ ] **L03 – Schválit náhradní postup.** Pokud systém nebude připraven nebo počítač selže, provozovatel určí právně a provozně vhodné náhradní řešení a způsob předání evidence. Přechod nesmí způsobit, že stejnou platbu dodatečně odešlou oba systémy.
- [ ] **L04 – Přepnutí povolit správci, nikoli běžné obsluze.** Ověřit skutečnou jednotku, označení pokladny, produkční certifikát, hodiny, síť a nulový počet testovacích zpráv v produkční frontě. V produkčním běžném módu neposílat smyšlený prodej „na zkoušku“.
- [ ] **L05 – Provést první skutečnou platbu pod dohledem.** Porovnat peníze přijaté od hosta, lokální záznam, odeslanou částku a ověřený produkční POK. Poté vytisknout kopii a ověřit, že nevznikla další operace.
- [ ] **L06 – Provést první denní uzávěrku.** Recepce a účetní podepíší výsledek porovnání podle J03. Každá čekající nebo odmítnutá položka má vlastníka a nejzazší čas další kontroly.
- [ ] **L07 – Stanovit mez návratu na starou verzi.** Před prvním ostrým pokusem lze návrat připustit pouze bez ztráty mezitím přijatých plateb či vydaných čísel. **Po prvním možném ostrém odeslání už samotné vrácení staré databáze není bezpečný rollback.** Zastavit odesílatele, zachovat deníky a postupovat podle J05–J06.
- [ ] **L08 – Předat odpovědnost.** Určit, kdo denně kontroluje frontu, kdo zastupuje při nepřítomnosti a kdo obnovuje certifikát. Recepční předvést samostatnou opravu a vratku podle A10. Termín další zkušební obnovy zapsat při předání, ne až po první havárii.

## Doporučený další krok

**Zopakovat [zkoušku G04 na čistých Windows](./README.md#samostatná-zkouška-na-čistých-windows-g04).** Vývojová sada zatím prošla 205 testy. Samostatně zbývá [nácvik recepční F09](./README.md#nácvik-recepce-f09) a před produkčním připojením registrace v DIS+ podle G01. Pokladna ještě nekomunikuje s FS.

**Podklady pro schválení:** [zákon č. 180/2026 Sb., zejména §§ 4–8 a 14–20](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/Uplne_zneni_Zakon_o_EET.pdf) · [oficiální rozcestník EET 2.0](https://eet.gov.cz/cs/o-eet/dokumenty-k-eet-2-0) · [příklady FS: zálohy, kauce, opravy a opakování, zejména str. 10–12, 25–30 a 33](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf) · [technická specifikace rozhraní v1.2](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf) · [provozní podmínky produkce](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf) a [Playgroundu](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_playgr-4.pdf).
