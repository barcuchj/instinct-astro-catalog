# Import katalogu OpenNGC

Nástroj tools/import_openngc.py čte lokální CSV připnutého vydání OpenNGC v20260501 a vytváří deterministický JSON. Import je pouze lokální; skript sám nic nestahuje. Kontrolní součty se ověřují proti přesnému obsahu upstream souborů.

## Vstup

Uložte oba soubory do ignorované složky data/source/:

| Soubor | Zdroj | SHA-256 |
| --- | --- | --- |
| NGC.csv | [OpenNGC v20260501](https://raw.githubusercontent.com/mattiaverga/OpenNGC/v20260501/database_files/NGC.csv) | 840fe0c9ee1332e551b2e722a0e92726cd7b157914a3d2177602832aadd3aa9e |
| addendum.csv | [OpenNGC v20260501](https://raw.githubusercontent.com/mattiaverga/OpenNGC/v20260501/database_files/addendum.csv) | 1d8f0914e643ada325a5a94d88d8fefad6a4937a2f77cc34f21483af22b11983 |

SHA-256 je vypočtený z přesných bajtů souboru bez normalizace konců řádků. Očekávaný počet řádků v této verzi je 13 969 pro NGC.csv a 64 pro addendum.csv. Přesný tag a licence jsou uvedeny v [upstream release](https://github.com/mattiaverga/OpenNGC/releases/tag/v20260501) a jeho README.

## Spuštění

    python3 tools/import_openngc.py --source-dir data/source --output /tmp/instinct-astro-catalog.json

Při chybějícím souboru, neshodném SHA-256, změně schématu nebo neplatném zdrojovém poli skript skončí chybou a katalog nevytvoří. Nepřidává čas běhu ani jiné proměnlivé údaje; objekty i označení se řadí deterministicky.

## Normalizace

- Zahrne všechny řádky NGC.csv jako kandidáty a messierovské řádky M40/M45 z addendum.csv. Ostatní řádky addenda se do tohoto importu nezařazují.
- Vydá přesně označení M001 až M110. M40 zůstává samostatnou dvojhvězdou, M45 má zdrojové označení Mel022 a označení M045. Historicky sporné M102 se v aplikaci přiřazuje NGC5866 s `identity_uncertain=true`; současně se uchovává fakt, že OpenNGC v řádku `addendum.csv` označuje M102 jako duplicitu M101. Zdůvodnění je v [kuraci](CURATION.md).
- Kanonizuje veřejná NGC/IC označení bez upstream čtyřmístného nulového doplnění (`NGC0457` → `NGC457`, `IC0001` → `IC1`), přičemž interní `source_name` a stabilní id zachovají původní jméno.
- Záznamy OpenNGC typu `Dup` sloučí do jednoznačného cíle jako aliasy; připnutá verze obsahuje 651 sloučených duplicit. Neexistující objekty `NonEx` zůstanou v normalizovaném mezivýstupu jako zdrojové záznamy, ale nejsou způsobilé pro balíček.
- Zachová zdrojový typ, hubbleovský podtyp, identifikátory a dostupné souřadnice, rozměry, magnitudy, povrchový jas, common names a provenance/poznámky. Souřadnice převádí z J2000 HH:MM:SS / ±DD:MM:SS na stupně. Chybějící údaje zůstanou null nebo prázdným seznamem.
- SurfBr se ukládá jako průměrný B-band surface brightness v mag/arcsec² uvnitř 25 mag isophote podle OpenNGC field guide. Katalogová hodnota se nepřevádí na V-band.
- easy_125 a easy_305 jsou u každého objektu vždy explicitně null; import nepředstírá kurátorské rozhodnutí o pozorovací snadnosti.
- source_type_code a source_subtype_code zachovávají upstream kód Type a Hubble. České štítky se reprodukovatelně vytvářejí až v packeru podle [TYPE_MAPPING.md](TYPE_MAPPING.md); M73 je výslovná kurátorská výjimka typu `Asterismus`.

Výstupní data jsou odvozena z OpenNGC, licencována CC BY-SA 4.0 a vyžadují atribuci/share-alike podle [LICENSE-DATA.md](LICENSE-DATA.md). Tento import nepublikuje ani necommitne vygenerovaný katalog.

## Testy

Testy používají pouze malé syntetické řádky se zástupnými NGC/IC/M označeními; žádná upstream data nejsou ve fixtures. Spusťte:

    python3 -m unittest discover -s tests -v
