# Účtenky a EET 2.0 – podklady k integraci

**Revize k 29. 12. 2026** podle odpovědí analytika v etapě A. Právní a technické zdroje vycházejí z analýzy k 30. 11. 2026. Dokumenty popisují návrh, nikoli již zavedené odesílání do EET.

- [Pravidla kempu – etapa A](./pravidla_kempu_etapa_A.md) – uzavřená pravidla A-0 a příklady P01–P14.
- [Analýza integrace](./integrace_eet_2_0.md) – co bude recepce evidovat a kdy.
- [Podrobná analýza](./podrobna_analyza_eet_2_0.md) – výpočet částek, změny aplikace, komunikace a provoz.
- [Implementační plán](./implementacni_plan_eet_2_0.md) – etapy A–L včetně přejímacích zkoušek K.

**První verze:** jedna pokladna, hotovost a QR na recepci. Účtenky mají evidovat vlastní příjem kempu včetně celé pomocné položky, nikoli poplatek vybíraný pro obec. Fakturované zálohy zůstávají v účetnictví.

[Platební model etapy D](./implementacni_plan_eet_2_0.md#d-navrhnout-platební-model-a-identifikátory) vychází z [vyřešených bodů R1–R6](./implementacni_plan_eet_2_0.md#rozpory-v-etapě-a). Platební operace zatím existují pouze v paměti. Nejde o trvalý deník, napojení formuláře ani odesílání na FS.

## Historie předchozího ukládání

Následující hlášení zachycují dřívější neúspěšné pokusy, nikoli stav tohoto exportu.

> Aplikaci ani databázi jsem nezměnil a žádnou tržbu jsem neodeslal. Samostatný soubor s analýzou se kvůli chybě projektové kontroly zápisu neuložil; výsledkem je analýza výše.

> Soubor `integrace_eet_2_0.md` se do adresáře [analyza_eet](./) neuložil. Projektová kontrola zápisu hledá svůj skript na disku `C:\` místo v kořeni projektu.


