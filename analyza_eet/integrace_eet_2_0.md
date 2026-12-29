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
| Pobyt za 3 000 Kč bez poplatku, z toho 1 000 Kč uhrazeno předem na zálohovou fakturu (A08, P03). | Při doplatku hotově nebo QR evidovat **jen 2 000 Kč**. Jde o pracovní variantu P03 bez karty. Samotná faktura není důkazem úhrady. |
| Vratka stejným způsobem jako platba (A06, A10, P06). | Z hotovostní tržby vráceno 200 Kč za službu → **−200 Kč**. Při vrácení 584 Kč včetně 34 Kč pro obec → **−550 Kč**. Úplné storno obrací celou evidovanou část. |
| Chybně evidováno 3 000 Kč místo 2 800 Kč (A10, P07). | Po původních **+3 000 Kč** následují **−3 000 a +2 800 Kč**. Oprava údajů hosta, překlep před inkasem ani kopie tržbu nevytvářejí. |

**Mimo první verzi:** karty, online brána, vzdálené platby, příjem a import záloh, přeplatky, kauce, smíšené úhrady a vratky jiným způsobem. Zálohové faktury řeší účetnictví; doplatek na konečném dokladu snižuje pouze skutečně uhrazená záloha. Přijímají se jen celé Kč bez zaokrouhlení. Vratku i opravu provádí recepční samostatně, bez povinného zdůvodnění.

**K dořešení:** A12 uvádí „Po vytištění dokladu“, zatímco A05 váže okamžik tržby na platbu. Návrh proto zatím zahajuje přenos při potvrzení platby i bez tisku. Také u částek 2 652 Kč a 1 652 Kč se výpočet po odečtení poplatku liší od zadání o 50 Kč. Viz [rozpory v etapě A](./implementacni_plan_eet_2_0.md#rozpory-v-etapě-a).

Zdroj: [FS – které platby evidovat](https://eet.gov.cz/cs/koho-se-eet-tyka/kdo-musi-evidovat-trzby) a [Popis položek datové zprávy s příklady](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_polozek_datove_zpravy.pdf), zejména str. 10–12 a 25–30.

## 2. Co konkrétně upravit v Účtenkách

| Oblast | Potřebná změna |
|---|---|
| **Formulář a model platby** | V [platební části formuláře](../form2.py#L495) místo samotného příznaku QR nabídnout „Hotovost“ a „QR na recepci“. Akce **Přijmout platbu** ukáže [cenu a doplatek](../lib/Receipt.py#L274), právě přijímanou částku, podíl obce a částku EET. Při potvrzení zachytit čas automaticky podle A05. Oddělit vratku a opravu evidované částky od tisku kopie. |
| **SQLite a ochrana před duplicitou** | [Uložení dokladu](../lib/ReceiptDataManager.py#L279) zneplatní minulou verzi a vloží novou. Proto nepřidávat jen sloupec „odesláno“ k dokladu. Zavést **deník plateb**, **frontu k odeslání** a **historii pokusů**. Platbu a položku fronty uložit v jedné transakci. Číslo tržby přidělit v této transakci; interní ID jedné platby musí přežít dvojklik, restart i opravu dokladu. Staré účtenky migrací neodesílat. |
| **Uložení, tisk a PDF** | [Formulář](../form2.py#L191) má pro obě tlačítka společné uložení dokladu. Při chybě DB nespustí výstupy. Po zápisu lze opakovat selhaný výstup nebo [vytisknout kopii](../form2.py#L185) uložené verze bez dalšího zápisu. Papír, PDF, ODS a archiv uvádějí uložený příznak QR „ano/ne“. Samotné uložení není přijetím platby. EET 2.0 tisk účtenky nevyžaduje a žádný výstup nesmí spouštět odesílání. |
| **Komunikace s FS** | Přidat samostatný modul mimo Tkinter. Aktuální [rozhraní](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_popis_rozhrani_v1.2.pdf) používá **SOAP 1.1 přes HTTPS**, službu `OdeslaniTrzby` a [XML schéma v4.1](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EETXMLSchema.xsd). Tělo SOAP se podepisuje pokladním certifikátem pomocí WS-Security a RSA-SHA256. Za úspěch považovat až ověřené potvrzení FS s odpovídajícím UUID a kódem **POK**, nikoli samotné HTTP 200. POK s varováním znamená přijetí, ne pokyn k opakování. |
| **Konfigurace a provoz** | V [konfiguraci aplikace](../lib/Config.py) oddělit Playground a produkci. Nastavit EIČ provozovatele, ID evidenční jednotky z DIS+, označení pokladny, mezní dobu odezvy a odkaz na chráněný klíč. Soukromý klíč ani heslo neukládat do běžného konfiguračního souboru, repozitáře či exportu. Pokladní certifikát má podle [produkčních podmínek](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/EET_pristupove_provozni_informace_Produk-4.pdf) platnost 366 dní; aplikace má na obnovu upozornit předem. |

**Odesílané údaje:** pro vlastní tržbu kempu jde o `eic_popl`, `id_jednotky`, `id_pokl`, `porad_cis`, `dat_trzby` a `celk_trzba`; hlavička nese UUID, čas odeslání a příznak prvního pokusu. Celé Kč se v XML zapisují se dvěma místy (`1200.00`), čas včetně pásma. **Neodesílat jméno hosta, adresu, číslo OP/pasu, položky pobytu ani rozpis DPH.** Pole pro pověření a kredit se nepoužijí.

## 3. Jak se zachovat při výpadku

První pokus musí proběhnout **při přijetí platby, nebo již při vydání příkazu k jejímu provedení, nastane-li dříve**. Fronta chrání před ztrátou dat; není určena k běžnému odesílání až při večerní uzávěrce.

- Mezní doba odezvy je podle § 19 **nejméně 2 sekundy**. Po výpadku odeslat bezodkladně po obnovení spojení, nejpozději **do 48 hodin od tržby**. Ani překročením lhůty povinnost nezaniká.
- Pokud odpověď nedorazí, zachovat **stejná data tržby**, zejména číslo, částku a původní čas. Nový pokus má naopak **nové UUID zprávy**, nový čas odeslání a `prvni_zaslani=false`. To platí i tehdy, když FS mohla původní zprávu přijmout a ztratila se jen odpověď.
- Recepce musí vidět rozdíl mezi **„Uloženo – čeká na EET“**, **„Potvrzeno“** a **„Vyžaduje zásah“**. Správce potřebuje přehled čekajících plateb a upozornění před vypršením lhůty.

## 4. Doporučené pořadí

1. **Analytik:** sladit příklady A12 s odpověďmi A03–A11, zejména čas odeslání, scénáře s fakturovanou zálohou a rozpis částek pro obec.
2. **Vývoj:** nejdříve oddělit platbu od dokladu a tisku a zavést deník v SQLite. Teprve na něj připojit podepisování a odesílání.
3. **Před nasazením:** podle [zkoušek etapy K](./implementacni_plan_eet_2_0.md#k-přejímací-zkoušky-před-nasazením) ověřit hotovost, QR na místě, obecní poplatek, pomocnou položku, vratku, opravu, dvojklik, chybu tisku, ztracenou odpověď, restart a neplatný certifikát. Testovací POK z Playgroundu ani úspěšný ověřovací mód (`overeni=true`, odpověď s kódem `0` bez POK) nepotvrzují produkční tržbu.
