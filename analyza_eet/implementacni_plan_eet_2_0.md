# Účtenky → EET 2.0: implementační plán ke kontrole

**Etapa A je uzavřena k 29. 12. 2026 podle [pravidel kempu A-0](./pravidla_kempu_etapa_A.md).** Jedna recepce, jeden počítač, dvě možnosti úhrady na místě: hotovost a QR. Účtenky mají být jediným odesílatelem, dnes však EET neodesílají. Nejprve oddělit doklad, skutečný pohyb peněz, evidovanou tržbu a pokus o odeslání. Teprve potom připojit Finanční správu (FS).

Plán zachovává **12 etap A–L** a stálá ID kroků. Rozhodnutí A01–A12 jsou zadáním pro vývoj a přejímku. Uzavření pravidel neznamená, že už proběhly zkoušky etapy K.

| Kontrolní bod | Co ověřit | Bez čeho nepokračovat |
|---|---|---|
| **1. Pravidla kempu** | Co je platba, jaká část patří do EET a kdy ji odeslat | **Splněno.** Rozhodovací tabulka A01–A12 je uzavřena. [Výsledky R1–R6](#rozpory-v-etapě-a) jsou promítnuty do přejímacích zkoušek. |
| **2. Databáze** | Že nová evidence nezmění historii a ochrání nová inkasa | Zkušební migrace nevytvořila žádnou historickou tržbu; dvojklik ani souběh nevytvořil další platbu. |
| **3. Recepce** | Že obsluha zvládne platbu, kopii a vratku | Recepční rozezná „host zaplatil“ od „FS potvrdila“ a nemusí znovu vybírat peníze po chybě tisku. |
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
- [x] **B03 – Zafixovat výpočet ceny.** [Regresní testy](../tests/test_receipt_totals.py) na dokladech z B02 ověřují [výpočet ceny dokladu](../lib/Receipt.py#L274): řádkové částky za noc i jednorázové prádlo, obecní poplatek, přičtení a odebrání pomocné položky, vyloučení obou bezplatných položek a nezáporný doplatek. U P10 zůstává cena 2 652 Kč, po záloze 1 000 Kč je doplatek 1 652 Kč. Při zavedení EET neměnit ceník ani výpočty ubytování.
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
- [x] **C03 – Sjednotit obě cesty uložení.** „Pouze uložit“ i „Uložit a vytisknout“ volají [společnou operaci](../form2.py#L191) se stejnou validací, jedním zápisem a jedním vytvořením PDF. Volba tisku určuje pouze termotisk.
- [x] **C04 – Přestat po selhání DB hlásit úspěch.** Obě tlačítka při neúspěšném zápisu zastaví zpracování bez PDF, tisku či zamčení formuláře. Hlášení doporučuje po odstranění chyby zopakovat uložení, nikoli výběr peněz. [Testy](../tests/test_receipt_failures.py) ověřují i to, že po opakování vznikne jediná verze.
- [x] **C05 – Oddělit nový doklad od editace.** Neúspěšné hledání vyčistí údaje hosta a zamkne formulář. Nový doklad nemá `version_id`, načtený nese ID řádku SQLite. [Úložiště](../lib/ReceiptDataManager.py) při zápisu odmítne obsazené číslo nového dokladu i editaci zastaralé verze. Předchozí verze zůstávají v historii.
- [x] **C06 – Opravit výsledek termotisku.** [Správce tiskárny](../lib/ReceiptPrinterManager.py) vrací úspěch, nedostupnost nebo chybu tisku a uzavírá spojení po každém pokusu. Doklad se zamkne ihned po úspěšném zápisu. Při poruše může obsluha zopakovat jen termotisk bez nového zápisu či PDF, nebo tisk zrušit.
- [x] **C07 – Zavést „Vytisknout kopii“.** Tlačítko je dostupné po uložení nebo načtení dokladu. Kopie čte podle čísla a ID verze, nikoli z rozepsaných polí nebo z novější verze. Použije uložené řádkové částky, cenu a doplatek; jednotkovou cenu zobrazí z uloženého mezisoučtu a počtu účtovaných jednotek. [Test pěti kopií](../tests/test_receipt_failures.py) ověřuje i změnu ceníku a absenci dalšího zápisu a PDF.
- [x] **C08 – Opravit popis způsobu úhrady ve výstupech.** [Termotisk](../lib/Printer.py#L40) a [PDF](../template/receiptTemplate.html#L164) vycházejí z téže uložené verze. [ODS](../lib/ReceiptDataManager.py#L383) a [měsíční archiv](../archiver.py#L133) čtou aktuální uložené verze včetně čísel s úvodními nulami. Všude se uvádí QR „ano/ne“ bez předpokladu hotovosti. Opakování vytvoření PDF neprovede další zápis.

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

- [x] **D01 – Svázat verze dokladu s vyúčtováním.** `ReceiptLink.from_saved` vyžaduje uloženou verzi. Při první vazbě vzniká `case_id` (UUID), při opravě se předá původní vazba a změní se jen `receipt_version_id`. [Test opravy hosta](../tests/test_synthetic_receipts.py) ověřuje dohledání obou verzí dokladu `007` a odmítnutí cizího dokladu. Zálohová faktura sama případ nezakládá.
- [x] **D02 – Definovat obsah platby.** Neměnný záznam `Payment` nese vlastní `payment_id`, vazbu na vyúčtování a verzi, skutečný pohyb, část pro obec a EET, čas `paid_at` s pásmem (`dat_trzby`), způsob `cash`/`qr` a typ `collection`/`refund`. Vratka vyžaduje odkaz na původní platbu. Čas odeslání, UUID pokusu a POK nejsou součástí platby. [Testy modelu](../tests/test_payments.py) nepoužívají formulář.
- [x] **D03 – Vypočítat částku EET.** `calculate_eet_amount` počítá **EET = skutečný pohyb na recepci − část pohybu pro obec**. Podíl obce nesmí mít opačné znaménko ani překročit pohyb. P10: 1 652 − 102 = 1 550 Kč. Částečná vratka K09c: −584 − (−34) = −550 Kč.
- [x] **D04 – Peníze ukládat přesně.** [Kontrola částek](../lib/PaymentValidator.py) přijímá pouze celé Kč (`int`, měna `CZK`), ne haléře, cizí měny ani pravdivostní hodnoty. `format_eet_amount` připraví hodnotu pro H03 s tečkou a dvěma nulami (`1550.00`, `-550.00`) bez převodu přes `float`.
- [x] **D05 – Uplatnit pravidla položek.** `Settlement` ověřuje součet služeb, pomocné položky a obecního poplatku vůči ceně dokladu. Do EET patří služby a celá pomocná položka právě jednou bez ohledu na text a způsob inkasa. `Payment` nese verzi pravidel `A-0`. Neznámá položka, nejasný rozpad či nepodporovaný způsob vyvolají chybu, nikoli vynechání tržby.
- [x] **D06 – Oddělit fakturu od inkasa.** `depositInvoiceNumber` a `depositAmount` zůstávají na dokladu. Samotné číslo faktury nesnižuje doplatek. Kladná záloha vyžaduje číslo faktury a výslovné ověření úhrady podle výpisu (`deposit_verified`); bez něj model vyžádá kontrolu. P10: z ceny 2 652 Kč se 1 000 Kč odečte jen při návrhu doplatku. Nevzniká platba za zálohu ani inkaso při nulovém doplatku.
- [x] **D07 – Vymezit hranici vyúčtování.** `SettlementReviewRequired` zastaví zpracování při záloze nad cenu pobytu, inkasu nad doplatek nebo doplatku, který nepokrývá celý poplatek obci. Obsluha dostane důvod k prověření, nevznikne automatická vratka ani kredit. P12 zůstává mimo rozsah.
- [x] **D08 – Stanovit pravidlo proti dvojkliku.** V [modelu úkonů](../lib/PaymentOperations.py) má jedno potvrzení stálý `operation_key` (UUID). Shodný pokyn vrátí původní výsledek, změna částky, rozpisu, verze dokladu, způsobu či času vyvolá `OperationConflict`. [Test K12 na úrovni modelu](../tests/test_payment_operations.py) rozlišuje dvojklik od dvou hostů platících po 500 Kč. Ochrana mezi procesy a po restartu vyžaduje E04 a E08.
- [x] **D09 – Rozlišit vratku, opravu a opakování.** [Záznam pohybu](../lib/PaymentOperations.py#L110) ověří původní inkaso, způsob vrácení a nevrácený zůstatek služeb i obce. P06 znamená dva pohyby a dvě tržby (+3 000, −200 Kč). Při nulovém podílu kempu nevznikne nulová tržba.
  - **P07:** ke skutečně přijatým 2 800 Kč je doložena chybná tržba +3 000 Kč (`existing_sale`). [Oprava](../lib/PaymentOperations.py#L160) založí společně −3 000 Kč a +2 800 Kč s vlastními čísly a odkazem na originál. Nejde o vratku ani další inkaso. Opakovaný pokyn vrátí stejnou dvojici.
  - **Technické opakování:** [další pokus](../lib/PaymentOperations.py#L209) používá stejnou tržbu včetně `porad_cis`, částky a `dat_trzby`. Liší se `uuid_zpravy`, `dat_odesl` a příznak `prvni_zaslani`. Jde o místní záznam, ne o přenos ani potvrzení FS.

**Převzetí D:** `python -m pytest -q tests` – 103 úspěšných testů etap B–D. Samostatně prošlo 51 testů plateb s nedostupným Tkinterem, SQLite a tiskovými knihovnami. Vazbu na konkrétní verze ověřují navíc [syntetické doklady](../tests/test_synthetic_receipts.py) v dočasné SQLite. Model dostává čísla tržeb od volajícího; jejich trvalou rezervaci zajistí E07.

## E. Zavést migrace, transakce a ochranu historie

**Závislost:** B a D. **Dotčená oblast:** [SQLite úložiště](../lib/ReceiptDataManager.py#L80). Migrace nesmí založit tržby ze starých dokladů. Obnovu databázové zálohy po ostrém odeslání řeší J04–J06.

- [ ] **E01 – Zavést verzi schématu.** Migrace má mít známou vstupní a cílovou verzi. Nepodporovaná či neúplná verze musí zastavit nové finanční zápisy s vysvětlením, nikoli pokračovat s chybějícími sloupci.
- [ ] **E02 – Pořídit zálohu před změnou schématu.** Použít konzistentní snímek přes SQLite backup API. Dnešní [kopírování databázového souboru](../lib/ReceiptDataManager.py#L353) není vhodný základ pro obnovu při souběžných zápisech. Ověřit, že snímek lze skutečně otevřít.
- [ ] **E03 – Přidat vazbu na verze dokladů.** Spojit platbu s příslušným vyúčtováním a konkrétní verzí. U starých dokladů vazby na platby nedomýšlet.
- [ ] **E04 – Přidat deník plateb a vratek.** Vynutit vazby na vyúčtování a původní platbu u vratky, unikátní klíč pokynu a kontrolu rozpadu částek. Každé spojení do SQLite má zapnutou kontrolu cizích klíčů.
- [ ] **E05 – Přidat frontu fiskálních tržeb.** Jeden řádek na logickou tržbu: neměnná data, prostředí, stav a vazba na platbu. U opravy P07 rozlišit zápornou a kladnou část téhož pokynu. Dvojklik nesmí zopakovat ani jednu.
- [ ] **E06 – Přidat deník odesílacích pokusů.** Pro každý pokus uložit vlastní UUID, pořadí, čas, první/opakovaný pokus, výsledek, případný POK a diagnostiku. Starý pokus se novým nepřepisuje.
- [ ] **E07 – Opravit číslování.** Současný [návrh čísla dokladu](../lib/ReceiptDataManager.py#L191) přes maximum nestačí pro souběh. Nové číslo rezervovat uvnitř zápisové transakce. Logickou řadu fiskálních tržeb vést samostatně; inkaso a vratka mají různá čísla. Chyba čtení čítače nesmí vrátit číslo `1` jako náhradní řešení.
- [ ] **E08 – Zapsat úkon atomicky.** V jedné transakci uložit pohyb nebo opravu, vazbu na doklad, potřebná fiskální čísla a položky fronty. U P07 zapsat obě části opravy společně, nebo žádnou. **Síťové volání nepatří dovnitř databázové transakce.**
- [ ] **E09 – Chránit souběžnou editaci.** Při rozšíření zápisu o platby zachovat kontrolu verze z C05 i ve společné transakci E08. Při konfliktu nezneplatnit mezitím uloženou změnu ani nevytvořit platbu či položku fronty.
- [ ] **E10 – Nemigrovat historii jako nová inkasa.** Starý příznak QR, datum vytvoření verze, zálohová faktura ani řádek ODS nestačí k určení platby. Výchozí migrace vytvoří **nula** nových fiskálních tržeb. Zachovat textová čísla dokladů a průkazů, počty verzí, současné částky i historii.
- [ ] **E11 – Ověřit zachování údajů o zálohových fakturách.** Podle A08 neimportovat otevřené zálohy z účetnictví. U stávajících dokladů zachovat číslo faktury a částku beze změny, bez vzniku platby, kreditu či položky fronty.
- [ ] **E12 – Otestovat migraci dvakrát a s přerušením.** Porovnat před/po počty a obsah verzí, součty, čitelnost exportu a prázdnou fiskální frontu. Provést kontrolu integrity a cizích klíčů. Ověřit dvě současná přidělení čísla na souborové testovací SQLite, nikoli jen v paměti.

**Infrastruktura podle A02:** jedna místní databáze SQLite na jediném počítači recepce. Nezavádět synchronizaci pokladen. Ochrana proti dvojkliku a dvěma oknům téže aplikace zůstává potřebná.

## F. Upravit práci recepce

**Závislost:** C a E. **Odpovídá:** vývoj spolu s recepční. Tuto etapu lze celou předvést s místní náhradou EET.

- [ ] **F01 – Rozlišit akce na obrazovce.** Samostatně nabídnout „Uložit doklad“, „Přijmout platbu“, „Vrátit platbu“, „Opravit tržbu“ a „Vytisknout kopii“. Rychlá volba „Přijmout a vytisknout“ provede stejnou platební operaci; platba ani odeslání nesmějí záviset na výsledku tisku.
- [ ] **F02 – Nahradit jediný příznak QR.** Pro novou platbu nabídnout právě „Hotovost“ a „QR na recepci“. Historické nezaškrtnuté políčko neprezentovat jako důkaz hotovosti. Zachovat volný text pomocné položky bez další volby pro EET.
- [ ] **F03 – Ukázat rozpad platby.** Zobrazit cenu pobytu, již uhrazenou část dle dokladu, **právě přijímám**, z toho pro obec a pro EET. Při potvrzení automaticky zachytit čas podle A05. Po krátkém výpadku před uložením použít čas dokončení úkonu bez ručního zadávání dřívějšího času. Pokud už byla platba uložena, obnovit její stav, nikoli ji přijmout znovu.
- [ ] **F04 – Zohlednit externí úhradu na konečném dokladu.** Ponechat údaj o faktuře a zaplacené částce. Předvyplnit pouze doplatek, obecní poplatek vyčlenit z něj. Nenabízet „Přijmout zálohu“, seznam otevřených záloh ani převod kreditu.
- [ ] **F05 – Rozpoznat nulový doplatek.** Je-li pobyt plně zaplacen, umožnit uzavření dokladu bez nové platby. Samotné vystavení účtenky nesmí vytvořit zprávu na nulu ani na celou cenu.
- [ ] **F06 – Zavést vratku navázanou na původ.** Recepční vybere platbu, vracenou částku a její podíl pro obec a vystaví opravný doklad. Zachovat původní způsob úhrady, zkontrolovat dosud nevrácené částky. Při úplném stornu vrátit celou úhradu a obrátit jen evidovanou část. Bez povinného důvodu a dalšího souhlasu.
- [ ] **F07 – Oddělit opravu od vratky.** Jméno, adresa či číslo průkazu mění jen verzi dokladu. Před inkasem opravit překlep bez tržby. Již evidovanou částku opraví recepční samostatně opravným dokladem podle D09, bez povinného důvodu a bez přepsání originálu. Oprava P07 nevyvolá výplatu peněz.
- [ ] **F08 – Zobrazit nezávislé výsledky.** Rozlišit „platba uložena“, „EET čeká“, „EET potvrzeno“, „vyžaduje zásah“ a „tisk se nezdařil“. Úspěch jednoho kroku nesmí zakrýt chybu jiného.
- [ ] **F09 – Vyzkoušet obsluhu bez vývojáře.** Recepční přijme QR platbu s obecním poplatkem při nefunkční tiskárně. Musí ji dokončit bez nového účtování hostovi a vysvětlit rozdíl mezi úhradou a částkou pro FS.

## G. Připravit identitu pokladny, certifikáty a instalaci

**Závislost:** A01–A02 a A04; lze dělat souběžně s C–F. **Odpovídá:** správce a vývoj. Registraci v DIS+ provede oprávněná osoba, ne aplikace za uživatele.

- [ ] **G01 – Připravit evidenční jednotku.** V DIS+ ověřit EIČ provozovatele z A01, ohlásit jednotku pro recepci a převzít její přidělené označení. EIČ neodvozovat z IČO. Jediné pokladně zvolit unikátní označení v rámci jednotky.
- [ ] **G02 – Rozšířit [konfiguraci](../lib/Config.py).** Přidat prostředí, EIČ, jednotku, pokladnu, mezní dobu odezvy a odkaz na klíč. Neplatnou kombinaci vysvětlit; nepřepínat automaticky z produkce do testu ani opačně.
- [ ] **G03 – Fyzicky oddělit test od produkce.** Jiné certifikáty, důvěryhodné autority podle účelu, databáze/fronty a jasný nápis na obrazovce. Přepnutí adresy nesmí odeslat testovací frontu do produkce.
- [ ] **G04 – Vyzkoušet podepisování na skutečné cílové platformě.** Na čistých Windows prověřit kombinaci Pythonu, XML podpisové knihovny a úložiště klíče. Nevybrat knihovnu pouze podle toho, že vytvoří XML; musí umět požadovaný podpis i ověření odpovědi.
- [ ] **G05 – Zvolit ochranu soukromého klíče.** Preferovat chráněné úložiště Windows, pokud s ním podpisová vrstva ověřeně pracuje. Jinak zvolit schválenou chráněnou variantu pro `.p12`. Heslo, klíč ani balíček certifikátu nesmějí skončit v běžném JSON, repozitáři, PDF, ODS či diagnostickém exportu.
- [ ] **G06 – Kontrolovat identitu a platnost před otevřením směny.** Ověřit prostředí, očekávaný certifikát, dostupnost klíče pod běžným účtem recepce, čas počítače a datum expirace. Chyba certifikátu není důvod přestat evidovat lokální stav již přijatých plateb.
- [ ] **G07 – Navrhnout obnovu a zneplatnění.** Produkční pokladní certifikát má podle provozní dokumentace platnost 366 dní. Pro první verzi stačí ruční obnova s konkrétním vlastníkem a např. upozorněním 30, 14 a 7 dní předem. Vyzkoušet výměnu s čekající položkou ve frontě.
- [ ] **G08 – Ověřit distribuci.** Doplnit potřebné závislosti a schéma do [instalačního postupu](../install_libraries.bat) a případně [balení aplikace](../form2.spec). Ověřit přesně tu variantu spuštění, kterou používá recepce. Klíče ani ostrou konfiguraci nepřibalovat.

## H. Implementovat samotný klient EET

**Závislost:** B, D a G. **Výstup:** modul nezávislý na Tkinteru, tiskárně a údajích hosta. Technický popis má verzi **1.2**, zatímco zveřejněné WSDL a XSD mají verzi **4.1**; nejde o stejná čísla verzí.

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
- [ ] **J04 – Zálohovat i pohyby mezi snímky.** Stanovit frekvenci konzistentních záloh a nezávisle uchovat dostatečné doklady o následných platbách, vydaných číslech a potvrzeních. Bez nich nelze po ztrátě disku poznat, co FS už dostala. Určit odpovědnost, přístup a dobu uchování s účetní.
- [ ] **J05 – Ověřit obnovu bez sítě.** Starou zálohu otevřít v režimu obnovy, kde je odesílač vypnut **nezávisle na tom, co je uloženo v obnovené DB**. Prostý návrat souboru nevrací zpět tržby u FS.
- [ ] **J06 – Před uvolněním obnovené pokladny sesouhlasit rozdíly.** Dohledat platby po čase snímku, již vydaná čísla a potvrzené tržby. Nejasný případ rekonstruovat z dostupných podkladů; nepouštět hromadně všechny položky, které ve staré kopii vypadají jako čekající. Ověřené čekající platby pak pokračují podle I.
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
| **K10** | P11: přenos nevyčerpané zálohy při nasazení. | **Mimo rozsah** podle A08. E10–E11 ověří zachování údajů dokladu bez vzniku platby nebo kreditu. |
| **K11** | P12: přeplatek zálohy a jeho vrácení. | **Mimo rozsah** podle A08. Bez vypořádání přeplatků v Účtenkách. |
| **K12** | Dvojklik na úhradu 500 Kč; jiný host následně platí také 500 Kč. | První platba ani tržba se nezdvojí. Dvě skutečná inkasa různých hostů dají dvě různé tržby. |
| **K13** | Dvě okna současně vydávají doklady a následně editují tutéž verzi. | Dvě různá nová čísla. U konfliktu editace jedna změna uspěje, druhá dostane upozornění. |
| **K14** | Selže zápis do DB; v jiném běhu selže teprve PDF nebo tisk. | Při chybě DB žádné odeslání ani hlášení úspěchu. Chyba výstupu nezablokuje první pokus. Opakování výstupu nepřidá platbu ani tržbu. |
| **K14a** | A05: v 10:00 dojde k technické poruše před uložením platby. Po restartu se přijetí podaří dokončit v 10:03. | Jedna platba, automaticky `dat_trzby` v 10:03, žádné zpětné nastavení na 10:00. První pokus ihned po zápisu, bez opětovného výběru peněz. |
| **K15** | Server přijme zprávu, odpověď se ztratí, pokladna se restartuje. | Jedna místní platba; při opakování totožná `Data` včetně původního `dat_trzby`, nové UUID, aktuální `dat_odesl` a `prvni_zaslani=false`. Operace se uzavře po ověřeném potvrzení. |
| **K16** | POK s varováním; neplatné XML; dočasná chyba; odpověď s cizím UUID. | Čtyři správně rozlišené výsledky. Žádné automatické opakování již potvrzené tržby kvůli varování. |
| **K17** | Ověřovací mód a běžný mód v Playgroundu. | `overeni=true`: úspěšná zkouška vrací kód `0` bez POK. Běžný mód Playgroundu: testovací POK s koncovkou `-ff` a příznakem testu. Ani jeden výsledek nesmí vypadat jako produkční tržba. |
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

- [ ] **L01 – Nacvičit celý přechod na kopii.** Stejný instalátor a stejný postup jako pro ostrý počítač: záloha SQLite, migrace, kontrolní součty a kontrola nulové historické fronty. Bez importu záloh na pobyt. Zaznamenat čas a slabá místa.
- [ ] **L02 – Udělat inventuru před přepnutím.** Recepce a účetní zkontrolují poslední použitá čísla a platby na recepci, nikoli seznam zálohových faktur. Pokud k nasazení dojde až po začátku povinnosti, mezidobí se **samostatně sesouhlasí** včetně případné náhradní evidence podle L03. Nevytvářet automaticky tržby ze starých dokladů.
- [ ] **L03 – Schválit náhradní postup.** Pokud systém nebude připraven nebo počítač selže, provozovatel určí právně a provozně vhodné náhradní řešení a způsob předání evidence. Přechod nesmí způsobit, že stejnou platbu dodatečně odešlou oba systémy.
- [ ] **L04 – Přepnutí povolit správci, nikoli běžné obsluze.** Ověřit skutečnou jednotku, označení pokladny, produkční certifikát, hodiny, síť a nulový počet testovacích zpráv v produkční frontě. V produkčním běžném módu neposílat smyšlený prodej „na zkoušku“.
- [ ] **L05 – Provést první skutečnou platbu pod dohledem.** Porovnat peníze přijaté od hosta, lokální záznam, odeslanou částku a ověřený produkční POK. Poté vytisknout kopii a ověřit, že nevznikla další operace.
- [ ] **L06 – Provést první denní uzávěrku.** Recepce a účetní podepíší výsledek porovnání podle J03. Každá čekající nebo odmítnutá položka má vlastníka a nejzazší čas další kontroly.
- [ ] **L07 – Stanovit mez návratu na starou verzi.** Před prvním ostrým pokusem lze návrat připustit pouze bez ztráty mezitím přijatých plateb či vydaných čísel. **Po prvním možném ostrém odeslání už samotné vrácení staré databáze není bezpečný rollback.** Zastavit odesílatele, zachovat deníky a postupovat podle J05–J06.
- [ ] **L08 – Předat odpovědnost.** Určit, kdo denně kontroluje frontu, kdo zastupuje při nepřítomnosti a kdo obnovuje certifikát. Recepční předvést samostatnou opravu a vratku podle A10. Termín další zkušební obnovy zapsat při předání, ne až po první havárii.

## Doporučený další krok

**Pokračovat krokem E01 – zavést verzi schématu.** Etapa D neprovedla migraci ani nezaložila žádné platby z historie dokladů.

**Podklady pro schválení:** [zákon č. 180/2026 Sb., zejména §§ 4–8 a 14–20](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/Uplne_zneni_Zakon_o_EET.pdf) · [oficiální rozcestník EET 2.0](https://eet.gov.cz/cs/o-eet/dokumenty-k-eet-2-0) · [příklady FS: zálohy, kauce, opravy a opakování, zejména str. 10–12, 25–30 a 33](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf) · [technická specifikace rozhraní v1.2](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf) · [provozní podmínky produkce](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf) a [Playgroundu](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_playgr-4.pdf).
