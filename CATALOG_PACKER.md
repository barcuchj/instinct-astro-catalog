# Kompaktní katalog a curation vstup

Nástroj tools/pack_catalog.py sestavuje deterministický balíček pro hodinky z normalizovaného JSON OpenNGC importeru a samostatného ručně spravovaného curation JSON. Nevytváří klasifikaci ani příznaky easy sám. Packer kód a importer jsou MIT; odvozená katalogová data zůstávají CC BY-SA 4.0 podle LICENSE-DATA.md.

## Spuštění

    python3 tools/pack_catalog.py --catalog /path/to/normalized.json --curation /path/to/curation.json --output-dir data/release/2026-12-23.1 --latest-index data/latest.json

Packer nejdřív načte a ověří oba vstupy, sestaví všechny chunky v paměti a až pak zapíše chunky a manifest. Volitelný `--latest-index` po dokončení release zapíše stabilní ukazatel na verzovaný manifest; při každém vydání je potřeba aktualizovat stejný soubor. Nevytváří source katalog ani curation soubor. Při chybějících příznacích, neznámém objektu/označení, chybějících podmínkách, neplatném JSON nebo objektu přes limit skončí chybou.

## Curation JSON v1

Kořen musí obsahovat přesně tato pole:

| Pole | Typ | Požadavek |
| --- | --- | --- |
| schema_version | integer | Musí být 1. |
| data_version | string | Povinná verze výstupu, 1–48 alfanumerických znaků, teček, podtržítek nebo spojovníků; začíná alfanumerickým znakem. |
| conditions | object | Povinné popisné podmínky, které budou zkopírovány do manifestu. |
| objects | array | Curation záznamy. Nezařazené source objekty se ignorují. |

Objekt conditions má povinný description a neprázdné pole metrics. Každá metrika má povinné name, method a scalar value; může mít unit a notes. Method je volný text, takže vstup podporuje Bortle, SQM i jiné metody bez pevné závislosti na jedné stupnici. Potvrzený referenční rámec pro pozdější curation je Bortle 5, Měsíc pod obzorem, dobrá průzračnost a žádné filtry; tento nástroj jej nepřednastavuje ani nevydává curation hodnocení.

Každý objekt curation má povinné:

| Pole | Typ | Požadavek |
| --- | --- | --- |
| object_id | string | Musí přesně odpovídat stabilnímu id v normalized importer JSON. |
| display_label | string | Kanonické zobrazené katalogové označení, které je mezi catalog_ids objektu nebo jeho Messier aliasy. |
| easy_125 | boolean | Povinné skutečné JSON true/false. |
| easy_305 | boolean | Povinné skutečné JSON true/false. |
| ocular_size_arcmin | object, optional | Curation rozměry major/minor v arcmin. Každá osa je kladné konečné číslo nebo null; alespoň jedna osa musí být známá. Pokud pole chybí nebo je null, použijí se dostupné rozměry z importeru. |

Chybějící, null nebo jinak neznámá hodnota easy_125/easy_305 zastaví balení. Záznam se zařadí jen tehdy, když je alespoň jeden příznak true; záznamy false/false se do chunků nedostanou. Každý curation object_id smí být uveden jen jednou. Český typ/podtyp se vždy odvodí z připnutého OpenNGC `Type`/`Hubble` podle [TYPE_MAPPING.md](TYPE_MAPPING.md); není součástí ručně editované curation položky.

## Výstup

Každý chunk je kompaktní UTF-8 JSON s koncovým newline a obsahuje schema_version, data_version, chunk_index a vybrané objekty. Objekt obsahuje id, display_label, všechny katalogové aliasy, český typ/podtyp, J2000 souřadnice, ocular-relevant angular size a oba boolean easy příznaky. M102 je veden samostatně jako nejistý historický alias NGC 5866; výstup jeho objektu proto nese malé pole `uncertain_aliases` s vysvětlením a M101 zůstává samostatný cíl.

Limit 8192 bajtů se měří nad kompletními serializovanými bajty chunku včetně obálky, delimitérů a newline. Pokud jediný záznam limit překročí, packer jej odmítne a uvede jeho id i požadovaný počet bajtů.

Manifest má schema_version, data_version, upstream dataset/autora/verzi/odkaz/licenci, conditions metadata, chunk_limit_bytes, object_count a pro každý chunk název, byte_length, SHA-256 a počet objektů. Názvy manifestu a chunků vycházejí z data_version a pořadového indexu. Záznamy a metriky se řadí deterministicky; výstup neobsahuje čas generování.

Stabilní `data/latest.json` obsahuje `schema_version`, `data_version` a relativní cestu `manifest` k verzovanému manifestu. Klient nejdřív načte tento malý ukazatel a pak manifest pro aktuální release.

## Syntetické testy

Testy vytvářejí pouze syntetické OpenNGC-shaped objekty a curation záznamy. Neobsahují upstream katalog, ruční easy výběr ani publikované datové chunky. Spusťte:

    python3 -m unittest discover -s tests -v
