# Účtenky a EET 2.0 – podklady k integraci

**Pravidla A-0 z 29. 12. 2026, stav po zavedení místní obsluhy plateb.** Právní a technické zdroje vycházejí z analýzy k 30. 11. 2026. Odesílání do EET zatím není zapojeno.

- [Pravidla kempu – etapa A](./pravidla_kempu_etapa_A.md) – uzavřená pravidla A-0 a příklady P01–P14.
- [Analýza integrace](./integrace_eet_2_0.md) – co bude recepce evidovat a kdy.
- [Podrobná analýza](./podrobna_analyza_eet_2_0.md) – výpočet částek, změny aplikace, komunikace a provoz.
- [Implementační plán](./implementacni_plan_eet_2_0.md) – etapy A–L včetně přejímacích zkoušek K.

**První verze:** jedna pokladna, hotovost a QR na recepci. Účtenky mají evidovat vlastní příjem kempu včetně celé pomocné položky, nikoli poplatek vybíraný pro obec. Fakturované zálohy zůstávají v účetnictví.

[Platební model etapy D](./implementacni_plan_eet_2_0.md#d-navrhnout-platební-model-a-identifikátory) vychází z [vyřešených bodů R1–R6](./implementacni_plan_eet_2_0.md#rozpory-v-etapě-a). [Etapa E](./implementacni_plan_eet_2_0.md#e-založit-databázi-nové-sezóny-a-zajistit-bezpečné-zápisy) doplnila trvalý deník plateb, frontu a historii pokusů v SQLite. [Etapa F](./implementacni_plan_eet_2_0.md#f-upravit-práci-recepce) oddělila práci s dokladem od peněz. Při běžném spuštění bez identity pokladny zůstává inkaso, vratka a oprava tržby vypnutá. Ukládání dokladů, tisk a kopie fungují dál.

## Nácvik recepce F09

1. Ve Windows spusťte dvojklikem [nacvik_recepce.bat](../nacvik_recepce.bat) nebo v kořeni projektu `py form2.py --demo`. Ověřte nápis **NÁCVIK**. Nepoužívejte skutečná data hostů ani bankovní aplikaci. Tiskárnu neodpojujte, porucha je simulovaná.
2. Je připravený návrh `007`: jedna chatka na tři noci, dva dospělí. Zkontrolujte celkovou částku a vyberte **QR na recepci**. Samotná volba není platba.
3. Zvolte **Přijmout a vytisknout**. Zkontrolujte rozpis. V nácviku si představte, že host právě vydal příkaz ve své bankovní aplikaci, a potvrďte jednou.
4. Při hlášení o tiskárně zvolte **Zrušit**. Rušíte jen další pokus o tisk. V zápatí mají být současně **Platba uložena**, **EET čeká na odeslání** a **Tisk se nezdařil**. Hostovi nic znovu neúčtujte. Papír lze později získat přes **Vytisknout kopii**; v nácviku tiskárna zůstává nedostupná.
5. Do pole u **Upravit doklad** zadejte `007` a načtěte ho. Ověřte, že nelze přijmout další platbu. Vysvětlete, kolik zaplatil host, jaká část patří obci, co patří do EET a zda už FS tržbu potvrdila.

**Kontrola výsledku:** Host zaplatil **2 652 Kč**. Obci náleží **102 Kč** (2 × 3 × 17 Kč), takže příjem kempu pro EET je **2 550 Kč**. Čekající záznam není potvrzení FS. Porucha tiskárny nemění žádnou částku.

Nácvik nečte provozní konfiguraci ani čítač, neotevře skutečnou tiskárnu a nic neposílá ani na Playground. Export je vypnutý. Po zavření okna se dočasná databáze, záloha a cvičné PDF odstraní. Další spuštění začne stejným příkladem.

## Další úkony recepce

- **Doklad bez inkasa:** „Uložit doklad“ nebo „Uložit a vytisknout“. U externí zálohy vyplňte číslo faktury a uhrazenou částku a ověřte ji podle výpisu. Při nulovém doplatku nic nevybírejte.
- **Skutečná vratka:** načtěte doklad. U částečné vratky upravte položky na novou cenu, **neukládejte je samostatně**. Zvolte „Vrátit platbu“, vyberte inkaso a zkontrolujte vracenou částku i podíl obce. Zadávejte kladné celé Kč. Pro úplné storno bez externí zálohy stačí „Vyplnit celý zůstatek“. Potvrďte pouze při skutečném vrácení peněz původním způsobem.
- **Chybná tržba bez pohybu peněz:** „Opravit tržbu“ použijte jen při rozdílu mezi potvrzenou tržbou a evidovanou platbou. Vznikne opravný doklad, nikoli vratka. Při opravě jména, adresy či průkazu stačí „Uložit doklad“.

## Identity EET (G01)

- **Playground pro vývoj:** [veřejný vzor FS pro fyzickou osobu](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/CZ8551015704.eet.v4.req.xml) obsahuje testovací EIČ `CZ8551015704` shodné s CN vloženého certifikátu a jednotku `202`. Pro Účtenky používat testovací označení pokladny `HORKA-PG-01`. V [sadě FS](https://eet.gov.cz/assets/cs/cmsmedia/pro-vyvojare/CAEET_Playground_2026_v1.zip) mu odpovídá `CA_EET-Playground-CZ8551015704.p12`. Nejde o identitu kempu. Soubor s klíčem nepatří do projektu.
- **Produkce včetně ověření spojení:** oprávněná osoba se přihlásí do [DIS+](https://adisspr.mfcr.cz/pmd/home/prihlaseni-do-dis), ověří EIČ provozovatele, ohlásí evidenční jednotku recepce a získá její označení a produkční pokladní certifikát. EIČ neodvozovat z IČO. Pro jedinou pokladnu použít `HORKA-01` po kontrole jedinečnosti v této jednotce. Heslo ani soukromý klíč nikomu neposílat. Registrace a vydání certifikátu nejsou součástí vývojářské zkoušky.
- **Místní nácvik F09:** používá pouze dočasný dokladový systém, nikoli certifikáty nebo spojení s Playgroundem. `NACVIK` není provozní pokladna.

## Nastavení profilu EET (G02)

Následující výřez ukazuje doplnění do kořenového objektu [config.json](../config.json), nikoli náhradu souboru. **Ukázka sama nic neodesílá.** Hodnoty `*Ref` jsou názvy odkazů pro správce, ne obsah certifikátu, soukromý klíč ani heslo. Připojení vyžaduje také připravené úložiště a klienta.

```json
{
  "eetEnvironment": "playground",
  "eetMode": "verification",
  "eetProfiles": {
    "playground": {
      "eicPopl": "CZ8551015704",
      "idJednotky": "202",
      "idPokl": "HORKA-PG-01",
      "certificateRef": "HORKA-PG-01",
      "registerCaRef": "PG-EET-CA",
      "responseCaRef": "PG-ODPOVED-CA",
      "responseTimeoutMs": 2000
    }
  }
}
```

Prostředí vybírá adresu i identitu. `verification` je ověření bez POK, `normal` žádá o potvrzení na vybraném serveru. `registerCaRef` označuje autoritu pro pokladní certifikát a `responseCaRef` pro podpis odpovědi FS; nenahrazují ověření TLS. Pro produkci se samostatně doplní profil `production` s vlastními údaji. Změny načte až nový start. Původní konfigurace bez všech tří polí zůstává dokladová. Neúplnou konfiguraci, duplicitní klíč nebo neznámou volbu aplikace odmítne, server sama nezmění.

## Oddělená data Playgroundu (G03)

1. Pro místní vývoj se smyšlenými platbami nastavte v příkladu výše `eetMode` na `normal`, `eetEnvironment` ponechte `playground`. Zatím není zapojen přenos na FS. Neměňte provozní `mainDbFile` ani provozní čítač.
2. V kořeni projektu vytvořte `eet-playground\config\receipt_nr_counter.cfg` s prvním testovacím číslem, například `007`. Spusťte jednou `py -m lib.SeasonDatabase --create`. Vznikne nový soubor `eet-playground\uctenky.db`. Není přípustné použít kopii provozní databáze.
3. Spusťte `py form2.py` a zkontrolujte nápis **PLAYGROUND / normal**. Čítače, fronta, zálohy, ODS, PDF a archiv mají vlastní prostor pod `eet-playground`. Fyzická tiskárna je vypnutá. Po restartu se použije pouze čítač příslušného prostředí. V případě neshody prostředí či identity fronty se nic nepřevede ani nevymaže.
4. Při `verification` se provozní formulář ani archiv neotevřou. Jde pouze o nastavení pro technickou zkoušku budoucím klientem, ne o vyřízení existující fronty. `production` s `normal` je zablokováno do L04. Pro původní dokladový režim nepoužívejte žádný ze tří konfiguračních klíčů EET.

## Samostatná zkouška na čistých Windows (G04)

Na čistou cílovou instalaci Windows s Pythonem 3.13 (64 bitů) a Windows PowerShell 5.1 zkopírujte do **téže složky** pouze [test_windows_signing.py](../tests/test_windows_signing.py) a [G04SignedXml.cs](../tests/G04SignedXml.cs). Z této složky spusťte:

```powershell
py -3.13 -I -S -B .\test_windows_signing.py
```

Očekávaný výsledek je `Ran 1 test` a `OK`, bez přeskočení testu. Při chybě ponechte stávající nastavení Windows a zaznamenejte chybové hlášení. Neposílejte žádná hesla, klíče ani certifikáty.

Test přes Windows PowerShell načte systémovou knihovnu .NET `SignedXml`. Vytvoří dva dočasné neexportovatelné klíče u poskytovatele Windows CNG a dva zkušební certifikáty. Podepíše jen `soap:Body` pomocí RSA-SHA256, SHA-256 a Exclusive C14N, s certifikátem v `wsse:BinarySecurityToken`. Ověří podpis požadavku i **simulované** odpovědi po přenosu přes XML a odmítne nesprávný veřejný klíč. Nepracuje s provozními klíči, konfigurací, databází ani sítí. Neověřuje ještě trvalé uložení klíče, důvěryhodnost skutečné odpovědi FS ani komunikaci s Playgroundem.

## První spuštění nové sezóny

1. V [config.json](../config.json) nastavte `mainDbFile` na **nový soubor**, například `".\\data\\uctenky_2027.db"`. Nezadávejte cestu k archivu.
2. Do [receipt_nr_counter.cfg](../config/receipt_nr_counter.cfg) zadejte první číslo dokladu, například `007`. Úvodní nuly určují minimální šířku čísla.
3. V kořeni projektu jednorázově spusťte `python -m lib.SeasonDatabase --create`. Existující soubor příkaz nepřepíše. Běžné spuštění pokladny ani archivace databázi nezakládá.

## Zvýšení čísla dokladu během sezóny

Do [receipt_nr_counter.cfg](../config/receipt_nr_counter.cfg) zapište na jeden řádek požadované **příští číslo dokladu** a restartujte Účtenky. Novou databázi nezakládejte. Při každém startu pokladna převezme číslo ze souboru, jen pokud je vyšší než příští číslo v SQLite. Například při změně z `168` na `200` bude další doklad `200`, po jeho uložení `201`. Nižší hodnotou nelze číslování vrátit zpět.

U založené sezóny může soubor chybět, pak platí číslo z databáze. Nečitelný soubor nebo neplatné číslo zastaví spuštění s vysvětlením. Aplikace soubor nepřepisuje. Změna se netýká již vydaných dokladů ani číslování tržeb EET.

## Historie předchozího ukládání

Následující hlášení zachycují dřívější neúspěšné pokusy, nikoli stav tohoto exportu.

> Aplikaci ani databázi jsem nezměnil a žádnou tržbu jsem neodeslal. Samostatný soubor s analýzou se kvůli chybě projektové kontroly zápisu neuložil; výsledkem je analýza výše.

> Soubor `integrace_eet_2_0.md` se do adresáře [analyza_eet](./) neuložil. Projektová kontrola zápisu hledá svůj skript na disku `C:\` místo v kořeni projektu.


