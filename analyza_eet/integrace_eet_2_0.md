# Analýza integrace EET 2.0 do aplikace Účtenky

**Revize podle [pravidel kempu A-0](./pravidla_kempu_etapa_A.md) z 29. 12. 2026.** Na jediné recepci běží Účtenky na jednom počítači. Mají být jediným odesílatelem za hotovost a QR platby na místě. **Dnes EET neodesílají** a podle A04 tyto platby neeviduje ani jiný systém.

Porovnal jsem aktuální kód s [dokumentací EET 2.0](https://eet.gov.cz/cs/o-eet/dokumenty-k-eet-2-0) a se [zákonem č. 180/2026 Sb.](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/Uplne_zneni_Zakon_o_EET.pdf). **Stav k 30. 11. 2026:** vývojářský Playground je dostupný, v DIS+ již lze založit evidenční jednotku a získat certifikát. Běžný provoz začíná **1. 1. 2027**; lednový pilot je podle [harmonogramu Finanční správy](https://eet.gov.cz/cs/o-eet/jaky-je-harmonogram-eet-2-0) již standardní evidencí.

## 1. Co má kemp odesílat

Podle A01 provozovatel podléhá EET bez výjimky a neeviduje za jiného poplatníka. Jeho tržbami jsou ubytování v chatkách, prádlo, stanování, parkování a další služby včetně pomocné položky. Recepční má pro účetnictví a EET pravomoci provozovatele.

| Situace na recepci | Výsledek pro EET |
|---|---|
| Hotovost nebo QR z telefonu hosta na recepci (A03–A05, P01). | Evidovat při převzetí hotovosti, u QR při vydání příkazu hostem, nikoli při zobrazení kódu. Za služby za 2 000 Kč bez poplatku jedna tržba **2 000 Kč**. |
| Host vydá 1 250 Kč včetně 50 Kč pro obec (A06, P09). | Kemp je plátcem poplatku, nikoli příjemcem této části. Do EET **1 200 Kč**. Při doplatku připadá celý poplatek na doplatek. |
| Pomocná položka „zapůjčení grilu“ za 100 Kč (A07, P14). | Ponechat volný text bez kategorií. Celých **100 Kč** patří do tržby, v rámci společné platby jen jednou. |
| Pobyt 2 652 Kč včetně 102 Kč pro obec, předem doložena úhrada faktury 1 000 Kč (A08, P10). | Na recepci host doplatí 1 652 Kč, do EET patří **1 550 Kč**. Zálohu neodečítat podruhé. Samotné číslo faktury úhradu nedokládá. |
| Vratka stejným způsobem jako platba (A06, A10, P06). | Z hotovostní tržby vráceno 200 Kč za službu → **−200 Kč**. Při vrácení 584 Kč včetně 34 Kč pro obec → **−550 Kč**. Úplné storno obrací celou evidovanou část. |
| Chybně evidováno 3 000 Kč místo 2 800 Kč (A10, P07). | Po původních **+3 000 Kč** následují **−3 000 a +2 800 Kč**. Oprava údajů hosta, překlep před inkasem ani kopie tržbu nevytvářejí. |

**Mimo první verzi:** karty, online brána, vzdálené platby, příjem a import záloh, přeplatky, kauce, smíšené úhrady a vratky jiným způsobem. Zálohové faktury řeší účetnictví; doplatek na konečném dokladu snižuje pouze skutečně uhrazená záloha. Přijímají se jen celé Kč bez zaokrouhlení. Vratku i opravu provádí recepční samostatně, bez povinného zdůvodnění.

**Výsledek etapy D:** [Model vyúčtování](../lib/Payment.py) a [platebních úkonů](../lib/PaymentOperations.py) rozlišuje skutečný pohyb, vykázanou částku a pokus o doručení podle [vyřešených bodů R1–R6](./implementacni_plan_eet_2_0.md#rozpory-v-etapě-a). První pokus má následovat ihned po úspěšném zápisu, nezávisle na tisku. Model sám nic neodesílá.

Zdroj: [FS – které platby evidovat](https://eet.gov.cz/cs/koho-se-eet-tyka/kdo-musi-evidovat-trzby) a [Popis položek datové zprávy s příklady](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf), zejména str. 10–12 a 25–30.

## 2. Co je v Účtenkách připraveno a co zbývá

**Etapa F:** Platební úkony lze zkoušet přes [izolovaný nácvik F09](./README.md#nácvik-recepce-f09). Při běžném spuštění bez identity pokladny zůstávají dostupné doklady a výstupy, nikoli inkaso, vratka nebo oprava tržby. Nácvik nekomunikuje s FS ani s Playgroundem.

| Oblast | Stav a potřebná změna |
|---|---|
| **Formulář a model platby** | [Přijetí platby](../form2.py#L472) vyžaduje volbu „Hotovost“ nebo „QR na recepci“. Zobrazí [cenu a doplatek](../lib/Receipt.py#L291), ověřenou úhradu předem, právě přijímanou částku, podíl obce a částku EET. Čas se zachytí při potvrzení podle A05. [Vratka](../form2.py#L530) vrací skutečné peníze, [oprava tržby](../form2.py#L595) nikoli. |
| **SQLite a ochrana před duplicitou** | Před sezónou založit [prázdnou databázi](./README.md#první-spuštění-nové-sezóny) bez přenosu historie. [Úložiště](../lib/ReceiptDataManager.py#L226) zapisuje pohyb, vazbu na verzi dokladu, číslo tržby i frontu v jedné transakci. Číslování dokladů je oddělené. Stejný pokyn po restartu vrátí původní výsledek. Druhé inkaso stejného doplatku se nepovolí ani z jiného okna. |
| **Uložení, tisk a PDF** | [Uložení dokladu](../form2.py#L378) neznamená přijetí peněz. Při chybě zápisu se nespustí výstupy. Po zápisu lze opakovat selhaný výstup nebo [vytisknout kopii](../form2.py#L370) uložené verze bez dalšího zápisu. [Stavový řádek](../lib/ReceptionDialogs.py#L19) odděluje doklad, platbu, PDF, tisk a tržby. Papír, PDF, ODS a archiv uvádějí uložený příznak QR „ano/ne“. EET 2.0 tisk účtenky nevyžaduje a žádný výstup nesmí spouštět odesílání. |
| **Komunikace s FS** | Přidat samostatný modul mimo Tkinter. Aktuální [rozhraní](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf) používá **SOAP 1.1 přes HTTPS**, službu `OdeslaniTrzby` a [XML schéma v4.1](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETXMLSchema.xsd). Tělo SOAP se podepisuje pokladním certifikátem pomocí WS-Security a RSA-SHA256. Za úspěch považovat až ověřené potvrzení FS s odpovídajícím UUID a kódem **POK**, nikoli samotné HTTP 200. POK s varováním znamená přijetí, ne pokyn k opakování. |
| **Konfigurace a provoz** | [Volba prostředí a módu](./README.md#nastavení-profilu-eet-g02) odděluje Playground od produkce. Testovací profil má vlastní identitu, databázi, frontu a výstupy. `verification` není režim pro platby. Soukromý klíč ani heslo neukládat do běžného konfiguračního souboru, repozitáře či exportu. Pokladní certifikát má podle [produkčních podmínek](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf) platnost 366 dní; aplikace má na obnovu upozornit předem. |

**Odesílané údaje:** pro vlastní tržbu kempu jde o `eic_popl`, `id_jednotky`, `id_pokl`, `porad_cis`, `dat_trzby` a `celk_trzba`; hlavička nese UUID, čas odeslání a příznak prvního pokusu. Celé Kč se v XML zapisují se dvěma místy (`1200.00`), čas včetně pásma. **Neodesílat jméno hosta, adresu, číslo OP/pasu, položky pobytu ani rozpis DPH.** Pole pro pověření a kredit se nepoužijí.

## 3. Jak se zachovat při výpadku

První pokus musí proběhnout **při přijetí platby, nebo již při vydání příkazu k jejímu provedení, nastane-li dříve**. Fronta chrání před ztrátou dat; není určena k běžnému odesílání až při večerní uzávěrce.

- Mezní doba odezvy je podle § 19 **nejméně 2 sekundy**. Po výpadku odeslat bezodkladně po obnovení spojení, nejpozději **do 48 hodin od tržby**. Ani překročením lhůty povinnost nezaniká.
- Pokud odpověď nedorazí, zachovat **stejná data tržby**, zejména číslo, částku a původní čas. Nový pokus má naopak **nové UUID zprávy**, nový čas odeslání a `prvni_zaslani=false`. To platí i tehdy, když FS mohla původní zprávu přijmout a ztratila se jen odpověď.
- Recepce musí vidět rozdíl mezi **„Uloženo – čeká na EET“**, **„Potvrzeno“** a **„Vyžaduje zásah“**. Správce potřebuje přehled čekajících plateb a upozornění před vypršením lhůty.

## 4. Doporučené pořadí

1. **Hotovo:** pravidla A01–A12 jsou uzavřena a příklady jsou ověřeny na úrovni platebního modelu.
2. **Recepce:** formulář je napojen na deník SQLite, samostatnou zkoušku recepční F09 ještě provést. Identita pokladny, podepisování a odesílání jsou další samostatné etapy.
3. **Před nasazením:** podle [zkoušek etapy K](./implementacni_plan_eet_2_0.md#k-přejímací-zkoušky-před-nasazením) ověřit hotovost, QR na místě, obecní poplatek, pomocnou položku, vratku, opravu, dvojklik, chybu tisku, ztracenou odpověď, restart a neplatný certifikát. Testovací POK z Playgroundu ani úspěšný ověřovací mód (`overeni=true`, odpověď s kódem `0` bez POK) nepotvrzují produkční tržbu.
