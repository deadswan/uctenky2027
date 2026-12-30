# EET 2.0: co změnit v aplikaci Účtenky

**Kemp Horka · Revize k 29. 12. 2026.** Provozní zadání vychází z [odpovědí analytika v etapě A](./pravidla_kempu_etapa_A.md) (A-0, uzavřeno). Technické a právní podklady k 30. 11. 2026 jsou uvedeny na konci.

**Závěr:** Účtenky mají evidovat vlastní příjem z platby na recepci, nikoli celou cenu dokladu. Formulář odděluje uložení dokladu od zápisu pohybu a tržby do SQLite. [Nácvik F09](./README.md#nácvik-recepce-f09) pracuje s dočasnými daty bez fyzické tiskárny. Při běžném spuštění bez identity pokladny nejsou finanční úkony aktivní. Odesílání dosud není zapojeno. Zálohové faktury se dál zpracovávají mimo aplikaci.

Podle [harmonogramu FS](https://eet.gov.cz/cs/o-eet/jaky-je-harmonogram-eet-2-0) je vývojářský Playground dostupný od **1. 7. 2026**, registrace jednotek a získání certifikátu v DIS+ od **1. 11. 2026**. Běžný provoz začíná **1. 1. 2027**. Lednový pilot je podle FS již standardní evidence, ne vývojářský test ani odklad povinnosti.

## 1. Co se na recepci eviduje

### Provoz a hranice první verze

- **A01–A02:** Provozovatel je podnikající fyzická osoba uvedená v A01. Podle zadání podléhá EET bez výjimky a neeviduje za jiné poplatníky. Má jednu recepci, jednu pokladnu a jeden počítač. Recepční má pro účetnictví a EET stejné pravomoci jako provozovatel; nejde o pověření k evidenci za jiného poplatníka.
- **A03–A05:** Účtenky budou jediným odesílatelem. Hotovost se eviduje při převzetí peněz, QR na recepci při vydání příkazu hostem v bankovní aplikaci. Zobrazení kódu ani pozdější připsání na účet nejsou tímto okamžikem. Odhady četnosti z A03 jsou 1 000 hotovostních a 500 QR plateb, bez určení období.
- **A02, A06, A08:** U velkých skupin se rezervace e-mailem či telefonem eviduje v papírovém kalendáři. Nejvýše jednu zálohu na pobyt přijímá kemp převodem na zálohovou fakturu. Účetní ji při přijetí zaznamená podle výpisu z účtu, k pobytu se páruje číslem faktury. Při zrušení propadá jako storno poplatek v této externí agendě. Účtenky nepřijímají zálohy na recepci, neimportují počáteční zůstatky a nespravují kredit ani přeplatky. Na dokladu lze zohlednit už uhrazenou částku, nikoli ji znovu evidovat jako platbu.
- **A03, A09–A11:** Nenabízet kartu, online bránu, platbu na dálku, kombinaci způsobů, kauci ani vratku jiným způsobem. Jen celé Kč bez haléřů, zaokrouhlování a přepočtu měn. Jiné případné tržby mimo Účtenky nejsou předmětem návrhu.

Jde o rozsah **tohoto kempu**, nikoli obecnou výjimku pro nepoužívané způsoby úhrady. Právní podklady: [§§ 4–8 a 16 zákona][zakon], [výklad kontaktních plateb od FS][kontakt] a [příklady FS, str. 10–12 a 25–30][polozky].

### Výpočet pro konkrétní inkaso nebo vratku

Do vlastní tržby patří chatky, prádlo, stanování, parkování i **celá pomocná položka** (A01, A07). Její text zůstává volný, bez kategorií. Částka je už v ceně dokladu, nepřičítá se podruhé. Poplatek z pobytu kemp jako plátce vybírá a odvádí obci. Podle A06 do EET **nepatří** a při předchozí fakturované záloze připadá celý na doplatek.

**Částka EET = skutečný pohyb na recepci − část tohoto pohybu pro obec.** U vratky mají obě částky záporné znaménko. Od skutečného doplatku se již neodečítá záloha. Při částečné vratce odečíst pouze vracenou část poplatku, ne celý poplatek z původního dokladu.

| Příklad | Pohyb na recepci | Z toho obec | Výsledek pro EET |
|---|---:|---:|---|
| P01 – QR za služby | 2 000 Kč | 0 Kč | 1× 2 000 Kč |
| P09 – cena včetně poplatku | 1 250 Kč | 50 Kč | 1× 1 200 Kč |
| A06 – chatka 3 × 850 Kč, poplatek 2 × 3 × 17 Kč | 2 652 Kč | 102 Kč | 1× 2 550 Kč |
| P10 – stejný pobyt po doložené úhradě 1 000 Kč mimo recepci | 1 652 Kč | 102 Kč | 1× 1 550 Kč |
| A06 – dřívější odjezd, přepočet ceny na 2 × 1 000 Kč a poplatek 68 Kč | −584 Kč | −34 Kč | 1× −550 Kč |
| P14 – samostatné zapůjčení grilu | 100 Kč | 0 Kč | 1× 100 Kč |

**A10:** Recepční může provést vratku nebo opravu sama, bez povinného důvodu. Vratka 200 Kč v hotovosti z hotovostní tržby 3 000 Kč znamená **+3 000, −200 Kč** (P06). Úplné storno s vrácením peněz stejným způsobem obrací celou původní evidovanou část. Oprava chyby v evidenci z 3 000 na 2 800 Kč znamená **+3 000, −3 000, +2 800 Kč** včetně originálu (P07), nikoli dva další fyzické pohyby peněz. Pouhá změna jména, adresy či čísla průkazu a překlep opravený před inkasem další tržbu nezakládají.

**Stav zadání:** [Body R1–R6 jsou vyřešeny](./implementacni_plan_eet_2_0.md#rozpory-v-etapě-a). P03 s kartou se nepoužívá. A05 určuje okamžik tržby (`dat_trzby`); při krátké technické prodlevě před zápisem se použije čas dokončení operace. První pokus má následovat ihned po zápisu, nezávisle na tisku. Další pokus dostane vlastní čas (`dat_odesl`) a UUID, nikoli nové číslo tržby.

**Model a trvalé uložení (D–E):** [Vyúčtování a platba](../lib/Payment.py) nepřebírají údaje hosta. Vazba na vyúčtování zůstává i po změně verze dokladu. Potvrzení úhrady zálohy podle výpisu je samostatný vstup, nikoli důsledek vyplněného čísla faktury. [Deník](../lib/PaymentStore.py) a [fronta s pokusy](../lib/FiscalStore.py) uchovávají výsledky po restartu. Při zápisu se ověřuje verze dokladu a opakování pokynu podle jeho klíče a obsahu.

## 2. Rozdíl oproti dnešní aplikaci

| Místo v aplikaci | Současný stav a potřebná změna |
|---|---|
| [Formulář: uložení s tiskem i bez něj](../form2.py#L378) | Obě akce používají stejnou kontrolu a jeden zápis dokladu včetně rozepsaných počtů a dní. Při chybě DB zůstává doklad otevřený, bez PDF a termotisku. [Přijmout platbu](../form2.py#L472) a „Přijmout a vytisknout“ mají společné potvrzení inkasa. Tisk následuje až po zápisu. |
| [Model dokladu a výpočet ceny](../lib/Receipt.py#L291) | `receiptTtlP` zahrnuje služby, pomocnou položku i obecní poplatek. Kladná externí záloha vyžaduje číslo faktury a výslovné ověření podle výpisu. [Doplatek](../lib/Receipt.py#L252) `balanceDue` je návrh, nikoli potvrzení úhrady. Nulu nelze inkasovat. Přeplatek nebo chybějící krytí poplatku obci vyžaduje kontrolu. |
| [Volba úhrady](../form2.py#L990), [validace dokladu](../lib/ReceiptValidator.py#L6) a [validace inkasa](../lib/PaymentValidator.py) | Historický `account_transfer_flag` neprokazuje hotovost a `payment_date` je jen neprázdný text. Nové inkaso vyžaduje výslovný způsob, kladnou částku v celých Kč a čas s pásmem podle A05. Po opětovném načtení se stav zjišťuje z deníku všech verzí vyúčtování. |
| [SQLite: návrh čísla](../lib/ReceiptDataManager.py#L96) a [uložení dokladu](../lib/ReceiptDataManager.py#L263) | Dvě okna mohou vidět stejný návrh, ale číslo se přidělí až v transakci nového dokladu. Editace zachová jeho číslo a vytvoří verzi se stejným `case_id`. Soubor [receipt_nr_counter.cfg](../config/receipt_nr_counter.cfg) určuje první číslo sezóny a při každém startu provozní pokladny může [zvýšit příští číslo dokladu](./README.md#zvýšení-čísla-dokladu-během-sezóny). Nižší ani stejná hodnota čítač nezmění. Číselná řada tržeb je nezávislá. |
| [Vratka](../form2.py#L530) a [oprava tržby](../lib/PaymentStore.py#L337) | Po inkasu nelze částky měnit pouhým uložením. Pro částečnou vratku musí opravené položky odpovídat zůstatku služeb i poplatku po vrácení. Při úplném stornu bez externí zálohy vznikne nulová verze. P07 lze opravit pouze u potvrzené chybné tržby, i s varováním. Obě opravné tržby se uloží spolu s novou verzí dokladu, původní pohyb se nezmění. |
| [Tiskárna](../lib/ReceiptPrinterManager.py#L54), [termotisk](../lib/Printer.py#L40), [PDF šablona](../template/receiptTemplate.html#L167), [archiv](../archiver.py#L142) a [ODS export](../lib/ReceiptDataManager.py#L324) | Opakování výstupu ani kopie doklad znovu nezapisují. Termotisk a PDF používají vybranou uloženou verzi, ODS a archiv aktuální verze. Uložené QR „ne“ není označeno jako hotovost. [Výsledky](../lib/ReceptionDialogs.py#L19) odlišují platbu, stav EET i chyby jednotlivých výstupů. **EET 2.0 tisk nevyžaduje**. Tím nejsou dotčeny povinnosti z jiných předpisů. |
| [Oddělení profilů G01–G03](./README.md#oddělená-data-playgroundu-g03) | Playground má vlastní databázi, čítače i výstupy. V režimu `verification` nelze zahájit inkaso ani pokus z běžné fronty. Režim `normal` v produkci zatím není uvolněn. |

## 3. Jaká data odesílat

Technický popis má **verzi 1.2**, zatímco [WSDL][wsdl] a [XSD][xsd] mají **verzi 4.1**, jmenný prostor `http://fs.gov.cz/eet/schema/v4`. Nejde o REST/JSON ani o původní EET s FIK, BKP a PKP. Novým potvrzením je **POK**. Pro běžnou vlastní tržbu kempu stačí toto mapování:

| XML pole | Zdroj a pravidlo pro Účtenky |
|---|---|
| `Data.eic_popl`, `id_jednotky`, `id_pokl` | EIČ provozovatele (`CZ` + 8–10 číslic) ověřené v DIS+, přidělené číslo evidenční jednotky a označení pokladny zvolené provozovatelem (1–20 povolených znaků). EIČ neodvozovat z IČO v A01 ani z hlavičky tiskárny. |
| `Data.porad_cis` | Logická řada evidovaných **tržeb**, 1–25 povolených znaků. Jednomu dokladu může odpovídat více čísel tržeb. Zachovat jako text; při opakovaném odeslání neměnit. |
| `Data.dat_trzby` | Okamžik přijetí platby, případně vydání příkazu k jejímu provedení, nastal-li dříve (§ 16). Datum a čas na sekundy s pásmem, např. `2027-07-12T14:35:10+02:00`. Není to den pobytu, čas vytvoření PDF ani zápisu poslední verze dokladu. |
| `Data.celk_trzba` | Evidovaná část podle A06–A07 v celých Kč. V XML vždy dvě místa s tečkou (`1200.00`, `-550.00`). Nepoužívat `float`; zlomky Kč odmítnout, nikoli zaokrouhlit. |
| `Hlavicka.uuid_zpravy`, `dat_odesl`, `prvni_zaslani` | Údaje o **pokusu o odeslání**, nikoli o platbě. Nové UUID (doporučeno v4) a aktuální čas s pásmem pro každý pokus. Poprvé `true`, při opakování téže tržby `false`. Nepovinné `overeni=true` slouží jen ke zkoušce. |
| Podmíněné údaje | Podle A01 a A08 vynechat `eic_poverujiciho`, `povereni_vice_popl`, `urceno_cerp_zuct` i `cerp_zuct`. Pravomoci recepční nejsou pověřením za jiného poplatníka a zálohová faktura není kredit. |

Zprávu sestavovat z výslovně povolených polí, nikoli serializací celého dokladu. **Neodesílat** jméno hosta, jeho adresu, `documentId` (číslo OP/pasu), údaje o pobytu, řádky služeb, rozpis sazeb DPH ani způsob platby. Způsob a okolnost úhrady potřebuje místní aplikace k rozhodnutí, zda zprávu vytvořit; XSD pro ně nemá pole.

## 4. Návrh toku: potvrzení platby, odeslání a výpadek

1. **Obsluha potvrdí konkrétní úhradu** („Přijmout platbu“), vratku nebo opravu. Vidí cenu, uhrazenou část dle dokladu, skutečný pohyb, podíl obce a částku EET. Nulový doplatek bez inkasa, uložení rozpracovaného dokladu a kopie nejsou platbou. Neznámý způsob ani nejasný rozpad částky nepřevádět automaticky na hotovost či výjimku.
2. **Jeden zápis v SQLite:** uložit doklad či vazbu na něj, pohyb v `payments` (stálé ID, vazba na originál, skutečná částka, obec, EET, čas, způsob) a odpovídající položky `eet_outbox` (jeden řádek na logickou tržbu, neměnná `Data`, stav). Oprava P07 vytvoří společně dvě opravné položky s vlastními čísly navázané na originál, nikoli dvě nová inkasa. Unikátní klíč úkonu chrání před dvojklikem. `eet_attempts` uchovává jednotlivé pokusy, UUID, časy, výsledek a POK. Odkaz na původní platbu je místní, nepatří do XML.
3. **První pokus hned při platbě**, jako součást obsluhy jejího přijetí či dřívějšího příkazu – ne až při tisku, uzávěrce nebo periodickém vyprazdňování fronty. Bez držení DB transakce přes síť. Samostatný komunikační modul mimo Tkinter: `OdeslaniTrzby`, SOAP 1.1 přes HTTPS (TLS 1.2+, HTTP/1.1), XML v UTF‑8, `SOAPAction` podle WSDL. Podle [specifikace, kap. 2 a 5][rozhrani] podepsat právě `soap:Body` pomocí WS-Security 1.1 / XML Signature, Exclusive C14N, SHA‑256 a RSA‑SHA256; X.509 certifikát přiložit jako `BinarySecurityToken`. Limit celé zprávy je 12 kB. Ověřit TLS certifikát a název serveru; nejde o klientský certifikát při TLS spojení.
4. **Vyhodnotit odpověď, ne jen HTTP 200.** U potvrzení ověřit podpis FS pro správné prostředí a shodu UUID s pokusem. Uložit `pok`, `dat_prij` a případná `Varovani`. POK s varováním je přijatá zpráva, nikoli důvod ji poslat znovu. `Chyba` není potvrzení: např. `-1` je dočasná technická chyba, `3` neplatné XML a `4` neplatný podpis vyžadují zásah. Uchovat diagnostický kód, popř. `X-Global-Transaction-Id`; soukromý klíč a heslo nikdy nelogovat.
5. **Výpadek nesmí ztratit platbu.** [§§ 19–20][zakon] vyžadují mezní dobu odezvy nastavenou podle podmínek pokladny, **nejméně 2 sekundy**. Po překročení odeslat bezodkladně po pominutí příčiny, **nejpozději do 48 hodin od tržby**. Po lhůtě povinnost nezaniká: upozornit odpovědnou osobu a pokračovat, záznam nesmazat. V UI jasně odlišit „Uloženo – čeká na EET“, „Potvrzeno“, „Potvrzeno s varováním“ a „Vyžaduje zásah“. Obnovit čekající pokusy i po restartu; dvě spuštěné instance nesmí obsluhovat stejnou položku souběžně.
6. **Když FS mohla tržbu přijmout, ale odpověď nedošla**, opakovat tutéž platbu: beze změny celé `Data` včetně původních `porad_cis`, `dat_trzby` a částky. Nové jsou `uuid_zpravy`, `dat_odesl` a podpis, `prvni_zaslani=false` ([příklad FS, str. 33][polozky]). Interní ID platby zůstává stejné. Výsledek každého pokusu uchovat zvlášť. Naopak po ověřeném potvrzení už výpadek tiskárny ani požadavek na kopii nesmějí vést k odeslání.

## 5. Nasazení a podmínky převzetí

| Pořadí | Kdo a co má zajistit | Výsledek |
|---|---|---|
| 1. Uzavřít pravidla | Analytik uzavřel rozhodovací tabulku a příklady A12. | Částky a časy pro zkoušky K jsou stanoveny. |
| 2. Připravit aplikaci | Před sezónou založit novou SQLite s verzí schématu a nastavenou číselnou řadou dokladů. Archiv uzavřené sezóny ponechat odděleně, bez přenosu dat. | Deníky i fronta jsou při založení prázdné. Restart zachová data i čítače. Provozní databázi zálohovat; po obnově nejdřív sladit vydaná čísla a potvrzené/čekající platby, teprve potom uvolnit odesílání. ODS k obnově deníku nestačí. |
| 3. Ověřit komunikaci | Vývoj použije výhradně zkušební EIČ, certifikáty a smyšlené platby na **Playgroundu**: `https://pg.trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4`. V ostrém módu Playgroundu čekat `test=true` a POK končící `-ff`; při `overeni=true` úspěch znamená `Chyba kod="0"` **bez POK**. | Oddělená testovací konfigurace, fronta a důvěryhodné certifikáty; ani jeden výsledek není splněním produkční povinnosti. Ověřit i instalaci na čistých Windows: samotné `lxml` z [instalačního skriptu](../install_libraries.bat) nezajišťuje podpis; vybranou podpisovou knihovnu, její závislosti a XSD zahrnout do [balení aplikace](../form2.spec). |
| 4. Připravit ostrou pokladnu | Provozovatel v [DIS+][registrace] ohlásí evidenční jednotky, získá EIČ/označení jednotky a pokladní certifikát `.p12` (PKCS#12). Správce v [konfiguraci](../lib/Config.py) nastaví prostředí, identitu pokladny, mezní dobu a odkaz na chráněný klíč. Heslo ani `.p12` nepatří do sdíleného JSON, repozitáře, PDF ani exportu. Vhodné je úložiště klíčů Windows s omezením přístupu. | Produkční adresa je `https://trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4`; zveřejněné WSDL naopak odkazuje na Playground. Přepnutí výslovně správcem, bez přenosu testovací fronty. Pokladní certifikát má podle [provozních informací][prod] platnost 366 dní; pro první verzi stačí upozornění a ruční obnova, automatická obnova je samostatné rozšíření. |
| 5. Předat do provozu | Na recepci zpřístupnit přehled nedoručených a odmítnutých tržeb, stáří nejstarší položky, denní součet potvrzených plateb a vratek, platnost certifikátu a postup pro zavřenou/vypnutou pokladnu. | Určený správce řeší výpadky před lhůtou a kontroluje uzávěrku. Test, ověřovací mód a produkci nelze v přehledu zaměnit. |

**Minimální akceptační zkoušky před nasazením** (návrh, nebyly provedeny):

- Ověřit oba způsoby na recepci, pomocnou položku, poplatek, doplatek po externí úhradě, částečnou vratku, úplné storno a opravu podle [etapy K](./implementacni_plan_eet_2_0.md#k-přejímací-zkoušky-před-nasazením). Nezavádět příjem záloh ani import z účetnictví kvůli testům.
- Na stejném inkasu vyzkoušet dvojklik, obě cesty uložení, opravu jména, nový tisk po poruše tiskárny a export. Výsledek: jedna platba, nikoli nová tržba při každém výstupu. Chyba zápisu do SQLite nesmí vést k odeslání ani k hlášení úspěchu.
- Simulovat ztracenou odpověď po přijetí, restart pokladny a obnovu internetu. Musí existovat tatáž platba se stejnými `Data`, dvě různá UUID pokusů a viditelný stav až do potvrzení. Ověřit upozornění před 48 hodinami i to, že po lhůtě záznam nezmizí.
- Ověřit odmítnutí haléřů a cizí měny před zápisem. Na zkušební instalaci ověřit XML včetně záporné částky s `.00`, zprávu s varováním, odmítnutý podpis, neplatný certifikát a odpověď s cizím UUID. Pouze platné potvrzení ze správného prostředí smí uzavřít příslušný pokus. Zkontrolovat, že odchozí XML neobsahuje údaje hosta.

### Primární zdroje

- [Rozcestník „Dokumenty a návody“](https://eet.gov.cz/cs/o-eet/dokumenty-k-eet-2-0) a [harmonogram EET 2.0](https://eet.gov.cz/cs/o-eet/jaky-je-harmonogram-eet-2-0).
- [Zákon č. 180/2026 Sb.][zakon], zejména §§ 4–8, 14–20; k rozsahu také [Kdo musí evidovat tržby?][kontakt].
- [Popis datového rozhraní v1.2, 25. 8. 2026][rozhrani], kap. 2, 3 a 5; strojová definice: [EETServiceSOAP.wsdl][wsdl] a [EETXMLSchema.xsd][xsd].
- [Popis položek datové zprávy s příklady, v1.0, 5. 10. 2026][polozky]: str. 5–6 (pokusy), 10–13 (částky), 25–30 (storna, kauce, zálohy) a 33 (výpadek).
- [Provozní informace – produkce][prod] a [Playground][pg], kap. 2–3; [registrace v DIS+][registrace] a [postupy získání a obnovy certifikátu][cert].

[zakon]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/Uplne_zneni_Zakon_o_EET.pdf
[kontakt]: https://eet.gov.cz/cs/koho-se-eet-tyka/kdo-musi-evidovat-trzby
[polozky]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf
[rozhrani]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf
[wsdl]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETServiceSOAP.wsdl
[xsd]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETXMLSchema.xsd
[prod]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf
[pg]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_playgr-4.pdf
[registrace]: https://eet.gov.cz/cs/zacinam-s-eet/jak-zacit-evidovat
[cert]: https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/CAEET_postupy_zadost_certifikat_v2.pdf
