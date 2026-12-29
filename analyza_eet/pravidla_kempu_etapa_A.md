# Etapa A – pravidla kempu pro EET 2.0 (k vyplnění)

**Stav dokumentu:** uzavřeno · **Verze pravidel:** A-0 (návrh) · **Naposledy upraveno:** 2026-12-29

Tento dokument je výstupem etapy A z [implementačního plánu EET 2.0](./implementacni_plan_eet_2_0.md). Připravuje jej analytik: shromažďuje podklady od provozovatele, účetní a recepce, odborně je posoudí a zapisuje sem výsledná rozhodnutí o tom, **co je platba a jaká její část patří do EET**. Rozhodnutí jsou zadáním pro etapy D (platební model), F (práce recepce) a K (přejímací zkoušky). Programátor je nedoplňuje odhadem.

Podle harmonogramu FS začíná běžný provoz EET 2.0 **1. 1. 2027**.

## Jak dokument vyplňovat

- Místa k vyplnění jsou označena `_doplnit_`. Nevyplněná místa najdete vyhledáním tohoto slova.
- U voleb typu `ano / ne / nevím` ponechte platnou možnost a ostatní smažte.
- Pokud odpověď zatím neznáte, napište `nevím – zjistí <kdo> do <kdy>` a zapište ji i do [otevřených otázek](#otevřené-otázky). Prázdné pole ani „nevím“ se při vývoji **nesmí** vykládat jako „neodesílat“.
- Sloupec **Návrh z analýzy** obsahuje očekávaný výsledek podle [podrobné analýzy](./podrobna_analyza_eet_2_0.md). **Není to rozhodnutí.** Analytik jej převezme („souhlasí“), nebo zapíše jiný výsledek.
- Kroky označené **⚑ priorita** (A04, A06, A08) mají podle plánu největší dopad na návrh databáze a na výši odesílaných tržeb. Vyplňte je jako první.
- Stav kroku: `otevřeno` (bez odpovědi) → `rozpracováno` (odpověď zčásti, čeká se na podklady) → `uzavřeno` (rozhodnutí platí pro vývoj).
- Po uzavření kroku zaškrtněte odpovídající `- [ ] A0x` v [implementačním plánu](./implementacni_plan_eet_2_0.md) a zvyšte verzi pravidel v záhlaví (A-1, A-2 …).

**Do dokumentu nepatří:** skutečná jména, adresy ani čísla dokladů hostů, hesla, certifikáty a soukromé klíče. V příkladech používejte smyšlené částky.

## 0. Souhrnná rozhodovací tabulka

Výsledné rozhodnutí jednou větou. Podrobnosti a zdůvodnění jsou v oddílech A01–A12.

| ID | Otázka | Rozhodnutí (jednou větou) | Datum rozhodnutí | Stav |
|---|---|---|---|---|
| A01 | Kdo je evidující subjekt a které tržby podléhají EET | Provozovatel kempu, EET podléhají všechny tržby placené na recpci kempu, kromě ubytovacího poplatku obci | 2026-12-29 | uzavřeno |
| A02 | Kde všude host platí | na recepci kempu | 2026-12-29 | uzavřeno |
| A03 | Které způsoby plateb se skutečně používají | Hotovost, převod přes QR kód a zálohová faktura | 2026-12-29 | uzavřeno |
| A04 ⚑ | Který systém za kterou platbu odesílá do EET | Do EET posílá informace systém Účtenky | 2026-12-29 | uzavřeno |
| A05 | Co je okamžik platby u jednotlivých kanálů | U hotovosti předání peněz, u převodu přes QR kód je to čas vydání příkazu hostem v aplikaci banky | 2026-12-29 | uzavřeno |
| A06 ⚑ | Jak se započítá obecní poplatek | Obecní polatek se do EET nezapočítává | 2026-12-29 | uzavřeno |
| A07 | Co znamená pomocná položka | Libovolná služba, kterou je potřeba naúčtovat, například zapůjčení grilu | 2026-12-29 | uzavřeno |
| A08 ⚑ | Jak se přijímají, přiřazují a dokládají zálohy | Zálohy se vybírají pouze v podobě zálohových faktur hrazených předem. Tyto faktury jsou mimo řešený scope | 2026-12-29 | uzavřeno |
| A09 | Vybírá se vratná kauce a jak se s ní nakládá | Kauce se nevybírá | 2026-12-29 | uzavřeno |
| A10 | Jak se řeší opravy, vratky a storna | Opravným dokladem| 2026-12-29 | uzavřeno |
| A11 | Smíšené platby, haléře, zaokrouhlení, cizí měna | Nic z toho se nepoužívá | 2026-12-29 | uzavřeno |
| A12 | Příklady s čísly (zadání testů etapy K) | Doplněno níže | 2026-12-29 | uzavřeno |

---

## A01 – Evidující subjekt

**Podklady:** provozovatel, účetní. **Navazuje:** G01 (evidenční jednotka v DIS+), H04 (pověření).

1. Provozovatel kempu (název, právní forma, IČO): `Ing. Jana Měkotová`, `podnikající fyzická osoba`, `21097933`
2. Podléhá provozovatel EET 2.0? `ano`
3. Uplatňuje se zákonná výjimka? `ne`   
4. Komu plynou jednotlivé druhy tržeb? Řádky odpovídají položkám, které dnes nabízí formulář ([Receipt.py](../lib/Receipt.py#L67)).

| Druh tržby | Položky na dokladu | Komu plyne | Podléhá EET (ano/ne/nevím) | Eviduje ji jiný subjekt? Který? | Poznámka |
|---|---|---|---|---|---|
| Ubytování v chatkách | chatka na 1–2 noci, chatka na 3 a více nocí, příplatek za 5. osobu | provozovatel | ano | ne | |
| Ložní prádlo | jednorázový poplatek za osobu | provozovatel | ano | ne | |
| Stanování | osoby, stan, obytný vůz, obytný přívěs, elektrická přípojka, zvířata | provozovatel | ano | ne | |
| Parkování | osobní auto, motorka, autobus, obytné auto, přívěs | provozovatel | ano | ne | |
| Obecní poplatek | ubytovací poplatek obci | viz A06 | viz A06 | viz A06 | |
| Pomocná položka | volný text a částka | viz A07 | viz A07 | viz A07 | |
| Jiné tržby mimo Účtenky (pokud existují) | n/a | n/a | n/a | n/a | jiné tržby zatím nebudeme řešit, nevíme, zda existují |

5. Eviduje provozovatel některé tržby za jiného poplatníka na základě pověření? `ne`

**Zdůvodnění a poznámky:**

---

## A02 – Místa inkasa

**Podklady:** provozovatel, recepce. **Navazuje:** F01, rozhodnutí o infrastruktuře před E07.

| Místo, kde host může zaplatit | Používá se (ano/ne) | Kdo platbu vidí | Kdo ji zadává | Do jakého systému / zařízení | Poznámka |
|---|---|---|---|---|---|
| Recepce – hlavní pokladna (Účtenky) | ano | provozovatel | provozovatel | systém Účtenky | |
| Druhá pokladna nebo další recepce | ne | n/a | n/a | n/a | |
| Rezervační web / online rezervace | ne | n/a | n/a | n/a | |
| Rezervace e-mailem nebo telefonem s platbou předem |ano | provozovatel | provozovatel | evidence v papírovém kalendáři + účetnictví | |
| Jiné místo (doplňte) | ne | n/a | n/a | n/a | |

1. Na kolika počítačích současně běží Účtenky: 1
2. Může stejný pobyt inkasovat současně více míst nebo počítačů? `ne` 

**Poznámky:** 

---

## A03 – Používané způsoby plateb

**Podklady:** provozovatel, recepce. **Navazuje:** F02 (náhrada příznaku „QR platba“).

Formulář dnes rozlišuje jen zaškrtávací pole „QR platba“ (`account_transfer_flag`, [Receipt.py](../lib/Receipt.py#L63)). Nezaškrtnuté pole tedy neprokazuje hotovost. Do první verze se dostanou jen způsoby označené „ano“.

| Způsob úhrady | Používá se (ano/ne) | Kde (místo z A02) | Záloha / doplatek / obojí | Odhad četnosti (nepovinné) | Poznámka |
|---|---|---|---|---|---|
| Hotovost na recepci | ano |  Recepce – hlavní pokladna | doplatek | 1000 |  |
| Platební karta na terminálu na recepci | ne | n/a | n/a | n/a | |
| QR platba z telefonu hosta přímo na recepci | ano | Recepce – hlavní pokladna | doplatek | 500 | |
| Převod z domova (faktura, QR kód v e-mailu) | ne | n/a | n/a | n/a | |
| Online platební brána | ne | n/a | n/a | n/a | |
| Jiný způsob (doplňte, např. poukaz) | ne | n/a | n/a | n/a | |

**Poznámky:** Převod z domova je agenda existující mimo scope aktuálního projektu, realizovaná výhradně formou zálohové faktury, nebudeme ji řešit.

---

## A04 – Odpovědnost za odeslání do EET ⚑ priorita

**Podklady:** účetní, provozovatel, dodavatelé terminálu a rezervačního systému. **Navazuje:** D05 (fiskální klasifikace), L03 (náhradní postup).

Za jednu platbu smí do EET odesílat **právě jeden** systém. Potvrzení karetní transakce ani potvrzení platební brány **není** potvrzením EET (POK).

| Kanál (z A03) | Který systém platbu přijímá | Eviduje tento systém tržby v EET? (ano/ne/nevím) | Jak ověřeno (smlouva, dotaz u dodavatele, dokumentace) | Kdo odesílá do EET: Účtenky / jiný systém (který) / nikdo, není povinné | Poznámka |
|---|---|---|---|---|---|
| Hotovost na recepci | Účtenky | ano | dokumentace | Účtenky | |
| Karta na terminálu | nepoužívá se | n/a | n/a | n/a | |
| QR platba na recepci | Účtenky | ano | dokumentace | Účtenky | |
| Převod z domova | out of scope | n/a | n/a | n/a | |
| Online platební brána | nepoužívá se | n/a | n/a | n/a | |
| Jiný kanál (doplňte) | nepoužívá se | n/a | n/a | n/a | |

1. Eviduje dnes kemp některé tržby v EET jiným systémem (pokladnou, terminálem, rezervačním systémem)? `ne`
2. Kdo ověří u dodavatele terminálu a rezervačního systému, zda mají funkci EET zapnutou, a do kdy: n/a

**Zdůvodnění a poznámky:** 
Odesílání plateb do EET systémem Účtenky je požadovaná budoucí funkcionalita, kterou musíš implementovat, nikoliv současný stav.
Převod z domova je agenda existující mimo scope aktuálního projektu, realizovaná výhradně formou zálohové faktury, nebudeme ji řešit.

---

## A05 – Okamžik platby

**Podklady:** účetní, recepce. **Navazuje:** `dat_trzby` (H02), F03.

Okamžikem tržby je přijetí platby, případně vydání příkazu k jejímu provedení, pokud nastalo dříve (§ 16 zákona). Není to den pobytu, čas tisku ani čas uložení dokladu. Zobrazení QR kódu ani založení rezervace platbou není. Datum platby je dnes volný text, u kterého [validace](../lib/ReceiptValidator.py#L20) kontroluje jen to, že není prázdný.

| Kanál | Co je okamžik platby (návrh z plánu) | Potvrzení / jiný okamžik | Jak ho recepce zjistí | Kdo a kdy ho zapíše | Lze ho spolehlivě zjistit? Pokud ne, co dělat |
|---|---|---|---|---|---|
| Hotovost | převzetí peněz | Potvrzení | n/a | recepční | ano |
| Karta na terminálu | nepoužívá se | n/a | n/a | n/a | |
| QR platba na recepci | vydání příkazu hostem v aplikaci banky | Potvrzení | n/a | recepční | ano |
| Převod z domova | out of scope | n/a | n/a | n/a | |
| Online platební brána | nepoužívá se | n/a | n/a | n/a | |

1. Stačí, když aplikace zaznamená čas automaticky ve chvíli, kdy recepční potvrdí „Přijmout platbu“? `ano`
2. Jaký odstup mezi skutečnou platbou a jejím zápisem do Účtenek je v praxi běžný (např. host platí, recepční zapisuje až večer): `zápis do Účtenek je okamžitě, maximálně s odstupem jednotek minut v případě technických problémů (například nutný reboot Windows). Tento rozdíl nebudeme řešit, za okamžik platby budeme považovat čas, kdy se podaří operaci dokončit.`

**Poznámky:** Recepční lze považovat zároveň za provozovatele kempu - může sice jít o různé osoby, ale recepční má ve vztahu k účetnictví a EET delegované veškeré pravomoci.

---

## A06 – Obecní poplatek ⚑ priorita

**Podklady:** účetní. **Navazuje:** D03, J03, test K09. **Tento krok nedoplňuje programátor odhadem.**

**Dnešní stav aplikace:** položka „Ubytovací poplatek obci“ stojí 17 Kč za osobu starší 18 let a den ([Receipt.py](../lib/Receipt.py#L90)). Přičítá se do celkové ceny dokladu ([výpočet ceny](../lib/Receipt.py#L272)). Osoby bez povinnosti platit poplatek se zapisují zvlášť za 0 Kč. Z celkové částky dnes nelze poznat, která část je tržbou kempu a která byla jen vybrána pro obec.

1. V jakém postavení kemp poplatek vybírá a odvádí obci: Kemp je plátce poplatku.
2. Je vybraný poplatek rozhodným příjmem pro EET? `ne` – zdůvodnění: Do evidence spadá jen platba, která kromě formálních náležitostí zakládá i „rozhodný příjem“. Tím je u fyzických i právnických osob příjem z podnikání.Ubytovatel je u poplatku jen plátcem: vybere ho od hosta a odvede obci. Není to tedy jeho příjem z podnikání.
3. Výsledné pravidlo jednou větou: Ubytovací poplatek obci se do EET nevykazuje
4. Jak se poplatek rozpočítá mezi zálohu a doplatek? `celý v doplatku`
5. Jak se postupuje u částečné vratky, ve které je část poplatku: Do EET se vykazuje pouze část vratky snéžená o část poplatku

**Příklad z plánu:** host vydal 1 250 Kč, z toho 50 Kč připadá na poplatek z pobytu.

| Údaj | Částka | Zdůvodnění |
|---|---|---|
| Platba hosta (skutečně přijaté peníze) | 1 250 Kč | zadání |
| Z toho přijato pro obec | 50 | zadání |
| Rozhodný příjem kempu | 1200 | zadání |
| Částka odeslaná do EET | 1200 | zadání |

**Příklad podle dnešního ceníku:** chatka na 3 noci (850 Kč × 3 = 2 550 Kč), 2 dospělí, poplatek 17 Kč × 2 osoby × 3 dny = 102 Kč, celkem **2 652 Kč**. Všechny platby v tabulce proběhly na recepci, pokud není uvedeno jinak.

| Situace | Host zaplatil | Z toho poplatek obci | Částka do EET | Zdůvodnění |
|---|---|---|---|---|
| Celá cena najednou | 2 652 Kč | 102 Kč | 2550 Kč | zadání |
| Záloha na recepci | n/a | n/a | n/a | Zálohy se neplatí na recepci, používají se pouze pro velké skupiny formou zálohové faktury |
| Doplatek na recepci po této záloze |  n/a | n/a | n/a | Zálohy se neplatí na recepci, používají se pouze pro velké skupiny formou zálohové faktury |
| Záloha 1 000 Kč převodem z domova, doplatek na recepci | 1652 Kč | 102 Kč | 1550 Kč | Zálohy se neplatí na recepci, používají se pouze pro velké skupiny formou zálohové faktury |
| Odjezd o noc dříve, pokud kemp vrací peníze: 2 noci po 1 000 Kč + poplatek 68 Kč = 2 068 Kč, vrací se 584 Kč | −584 Kč (z toho rozdíl poplatku 34 Kč) | -34 Kč | -550 Kč | zadání |

---

## A07 – Pomocná položka

**Podklady:** provozovatel, účetní. **Navazuje:** D05, F02.

**Dnešní stav aplikace:** doklad má volný text pomocné položky (`auxItemText`) a její částku (`auxItemAmount`, [Receipt.py](../lib/Receipt.py#L58)). Částka se přičítá do celkové ceny. Volný text typu „ostatní“ nemá sám rozhodovat o evidované částce.

| Co se do pomocné položky v praxi zapisuje (příklady) | Typická částka | Služba kempu / přijato pro jiného (koho) / jiné | Do EET: celá / část / nic | Navržená pevná kategorie |
|---|---|---|---|---|
| libovolný text | 500 Kč | Služba kempu | celá | n/a |


1. Nahradit volný text výběrem z pevných kategorií? `ne`
2. Co má recepční udělat, když potřebuje zadat něco mimo kategorie: `n/a`

**Poznámky:** Položka je úmyslně ponechaná úplně volná. V každém případě je však vždy zahrnuta do EET.

---

## A08 – Zálohy na pobyt ⚑ priorita

**Podklady:** účetní, provozovatel, recepce. **Navazuje:** D06, D07, E11, F04, testy K04, K05, K10 a K11.

**Dnešní stav aplikace:** doklad má číslo zálohové faktury (`depositInvoiceNumber`) a výši zálohy (`depositAmount`). Doplatek se počítá jako max(0, cena − záloha) ([Receipt.py](../lib/Receipt.py#L231)). Záloha se zapisuje až na konečný doklad, samostatný záznam o jejím přijetí neexistuje. Číslo zálohové faktury nedokládá, že záloha byla zaplacena.

1. Přijímají se zálohy na pobyt? `ano`
2. Jakými způsoby (z A03) a kde (z A02): Pouze formou zálohové faktury
3. Kdo přijetí zálohy zaznamená, kdy a kam (dnes / nově): Účetní zanese přijatou částku do účetnictví při obdržení platby za zálohovou fakturu.
4. Může mít jeden pobyt více záloh? `ne`
5. Podle čeho se záloha přiřadí k pobytu, než vznikne účtenka (číslo rezervace, jméno a termín, číslo zálohové faktury …): `číslo zálohové faktury`
6. Čím se dokládá, že záloha byla skutečně zaplacena (výpis z účtu, potvrzení brány, příjmový doklad …): `výpis z účtu`
7. Přeplatek, tj. záloha je vyšší než cena pobytu: `vrátit / ponechat jako kredit / jiný postup`: `Tato situace nenastává`
8. Zrušený pobyt – co se stane se zálohou (vrací se celá, částečně, propadá jako storno poplatek): `propadá jako strono poplatek`
9. Otevřené zálohy při přechodu na novou verzi (E11, K10): kdo dodá seznam nevyčerpaných záloh, k jakému dni a z jakého podkladu: Neřešíme - zálohy v systému nebudeme evidovat

**Zdůvodnění a poznámky:** Zálohy na pobyt nejsou priorita aktuální fáze projektu.

---

## A09 – Vratná kauce

**Podklady:** provozovatel, účetní. **Navazuje:** test K08.

1. Vybírá kemp vratnou kauci (např. za klíč nebo čip)? `ne`
   **Pokud ne:** kauce jsou mimo první verzi; zbytek tohoto oddílu nevyplňujte. Kauce se nesmí nahrazovat polem „záloha na pobyt“.

| Za co | Výše | Jak a kde se skládá | Kdy a jak se vrací | Kdy se použije na škodu a kdo rozhodne | Jak se dnes eviduje |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

**Poznámky:** 

---

## A10 – Opravy, vratky a storna

**Podklady:** účetní, provozovatel. **Navazuje:** D09, F06, F07, testy K06 a K07.

U vratky se zohledňuje způsob původní úhrady i způsob vrácení podle příkladů FS (příklady 4 a 5 na str. 27 dokumentu *EET – popis položek datové zprávy*). Ne každá vratka se povinně odesílá.

| Situace | Jak se řeší dnes | Návrh z analýzy (nová tržba?) | Potvrzení / jiný postup | Kdo smí provést a kdo schválit |
|---|---|---|---|---|
| Oprava jména, adresy nebo čísla dokladu hosta | Nová verze dokladu | ne, jen nová verze dokladu | potvrzení | recepční |
| Překlep v částce před přijetím peněz | Nová verze dokladu | ne, platba ještě neexistuje |  potvrzení | recepční |
| Chybně evidováno 3 000 Kč místo 2 800 Kč (K07) | Nová verze dokladu | ano: −3 000 Kč a +2 800 Kč |  potvrzení | recepční |
| Částečné vrácení 200 Kč v hotovosti z evidované platby (K06) | Nová verze dokladu | ano: −200 Kč |  potvrzení | recepční |
| Úplné storno a vrácení celé evidované platby stejným způsobem | Nová verze dokladu s nulovou částkou | ano: záporná tržba v plné výši |  potvrzení | recepční |
| Vratka jiným způsobem, než host platil (např. platil kartou, vrací se převodem) | n/a - nepoužívá se| bez návrhu, rozhodnutí podle příkladů FS |  n/a | n/a |
| Vrácení přeplatku zálohy (A08) | n/a - nepoužívá se | bez návrhu, rozhodnutí podle A08 | n/a | n/a |

1. Musí recepční u vratky nebo opravy uvést důvod? `ne`
2. Smí recepční provést vratku sama, nebo ji musí někdo schválit (kdo): `recepční smí provést vratku sama`

**Poznámky:** 

---

## A11 – Peněžní okraje

**Podklady:** účetní, provozovatel. **Navazuje:** D04, H03.

1. Platí host jednu úhradu současně zčásti kartou a zčásti hotově? `ne`
2. Přijímají se částky s haléři? `ne` 
3. Zaokrouhlení při platbě v hotovosti (pravidlo, na kolik, kdo nese rozdíl): `ne`
4. Přijímá kemp cizí měnu? `ne`

**Poznámky:** Platby kartou nejsou podporovány

---

## A12 – Příklady s čísly (zadání testů etapy K)

**Podklady:** účetní. **Navazuje:** etapa K – každý uzavřený řádek se stane přejímací zkouškou.

Pro každý případ se vyplní: kolik host skutečně zaplatil, kolik bylo přijato pro někoho jiného, kolik tržeb se má odeslat, v jaké výši a kdy. Pokud se případ v kempu nevyskytuje (např. kauce), napište „nepoužívá se“. Částky jsou smyšlené.

| ID | Situace | Host zaplatil | Přijato pro jiného | Návrh z analýzy (počet tržeb: částky) | Rozhodnutí (počet tržeb: částky) | Kdy se tržba odesílá | Test |
|---|---|---|---|---|---|---|---|
| P01 | 2 000 Kč QR platbou z telefonu hosta na recepci | 2 000 Kč | 0 Kč | 1: 2 000 Kč | 1: 2 000 Kč | Okamžitě | K03 |
| P02 | 2 000 Kč QR kódem z e-mailu, z domova, bez osobního kontaktu | `nepoužívá se` |  |  |  |  | K03 |
| P03 | Pobyt 3 000 Kč: záloha 1 000 Kč převodem z domova, doplatek 2 000 Kč kartou na recepci | `nepoužívá se` |  |  |  |  | K04 |
| P04 | Pobyt 3 000 Kč: záloha 1 000 Kč i doplatek 2 000 Kč na recepci | `nepoužívá se` |  |  |  |  | K05 |
| P05 | Jedna úhrada 3 000 Kč: současně 1 500 Kč hotově a 1 500 Kč kartou | `nepoužívá se` |  |  |  |  | A11 |
| P06 | Evidovaná platba 3 000 Kč, později vratka 200 Kč v hotovosti | 3 000 Kč, vráceno 200 Kč | 0 Kč | 2: +3 000 Kč, −200 Kč | 2: +3 000 Kč, −200 Kč | Okamžitě | K06 |
| P07 | Chybně evidováno 3 000 Kč, správně mělo být 2 800 Kč (Skutečně zapalcená částka je 2 800 Kč) | 2800 Kč | 0 Kč | 3: +3 000 Kč, −3 000 Kč, +2 800 Kč | 3: +3 000 Kč, −3 000 Kč, +2 800 Kč | Okamžitě | K07 |
| P08 | Kauce 1 000 Kč složená na recepci, 300 Kč použito na škodu, 700 Kč vráceno |`nepoužívá se` |  |  |  | | K08 |
| P09 | Host vydal 1 250 Kč, z toho 50 Kč poplatek z pobytu | 1 250 Kč | 50 Kč | bez návrhu, rozhodnutí v A06 | 1: 1200 Kč | Okamžitě | K09 |
| P10 | Pobyt 2 652 Kč včetně poplatku 102 Kč: záloha 1 000 Kč a doplatek 1 652 Kč na recepci ( jde o již uhrazenou externí fakturu zohledněnou na dokladu, ne o příjem zálohy v Účtenkách (D06, F04, K04, K09)) | 2 652 Kč | 102 Kč | bez návrhu, rozhodnutí v A06 | 1: 1550 Kč | Okamžitě | K09 |
| P11 | Doložená záloha 300 Kč přijatá před nasazením, lednový pobyt 1 000 Kč, doplatek 700 Kč na recepci | `nepoužívá se` |  |  |  |  | K10 |
| P12 | Záloha 300 Kč na pobyt za 250 Kč, poté vrácení přeplatku 50 Kč | `nepoužívá se` |  |  |  |  | K11 |
| P13 | Evidovaná platba kartou 3 000 Kč, vratka 200 Kč převodem na účet | `nepoužívá se` |  |  |  |  | A10 |
| P14 | Pomocná položka (zapůjčení grilu) | 100 Kč | 0 Kč | bez návrhu (A07) | 1: 100 Kč | Okamžitě | A07 |

---

## Otevřené otázky

| # | Otázka | Kdo zjistí | Do kdy | Stav |
|---|---|---|---|---|
| 1 | _doplnit_ | _doplnit_ | _doplnit_ | otevřeno |

## Historie změn

| Datum | Kdo | Změna |
|---|---|---|
| 2026-12-19 | Copilot (návrh šablony) | Vytvořena šablona k vyplnění pro kroky A01–A12. |
| 2026-12-20 | Copilot | Odstraněna evidence, kdo rozhodnutí schválil, a dokladů o schválení. Dokument připravuje analytik, role jsou zdrojem podkladů. |
| 2026-12-29 | Analytik | Doplněny odpovědi |
