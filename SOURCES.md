# Zdroje a atribuce

## OpenNGC

- **Autor/udržovatel:** Mattia Verga a přispěvatelé projektu OpenNGC.
- **Použitá verze:** `v20260501` (při buildu stáhnout přesně tuto značku, nikoli pohyblivou větev; lokální kontrolní součty byly ověřeny 2026-12-21).
- **Zdroj:** [OpenNGC – GitHub](https://github.com/mattiaverga/OpenNGC/tree/v20260501); [README a popis sloupců](https://github.com/mattiaverga/OpenNGC/blob/v20260501/README.md); [NGC field guide](https://github.com/mattiaverga/OpenNGC/blob/v20260501/NGC_guide.txt); [NGC CSV](https://raw.githubusercontent.com/mattiaverga/OpenNGC/v20260501/database_files/NGC.csv); [addendum CSV](https://raw.githubusercontent.com/mattiaverga/OpenNGC/v20260501/database_files/addendum.csv).
- **Licence:** CC BY-SA 4.0, jak uvádí upstream README.
- **Ověření vstupu:** importer ověřuje přesné SHA-256 bajtů obou připnutých CSV; hodnoty a postup jsou v [CATALOG_IMPORT.md](CATALOG_IMPORT.md).
- **Použitá pole:** `Name`, `Type`, `RA`, `Dec`, `Const`, `MajAx`, `MinAx`, `PosAng`, B/V/J/H/K magnitudy, `SurfBr`, `Hubble`, Messier/NGC/IC cross-reference, common names, další identifikátory a upstream poznámky/provenance.
- **Provedené změny:** NGC/IC čtyřmístné nulové doplnění je odstraněno z veřejných labelů, 651 řádků `Dup` je sloučeno do jednoznačných cílů, M102 je redakčně mapováno na NGC 5866 s nejistotou, typy se mapují do češtiny podle [TYPE_MAPPING.md](TYPE_MAPPING.md) a 61 cílů má příznaky `easy_125`/`easy_305`.

Při každém vydání zapiš datum kontroly, seznam skutečně použitých polí a změny oproti předchozí verzi. Význam povrchové jasnosti `SurfBr` se přebírá z upstream [NGC field guide](https://github.com/mattiaverga/OpenNGC/blob/v20260501/NGC_guide.txt): B-band průměr uvnitř 25 mag izofoty, nikoli V-band.

## Pozorovací zdroje pro kuraci

Astronomical League, Faint Fuzzies, Nightbase, Skyhound, Binocular Sky, Tony Flanders a SEDS jsou citovány v [CURATION.md](CURATION.md). Jejich pozorování, predikce a popisy slouží pouze jako doklad vlastního rozhodnutí o `easy_*`; neimportuje se z nich katalog, text ani obrázky. Licence jejich webového obsahu se nepoužívá ani se nepředpokládá. Datum kontroly výběru je 2026-12-23.

## Dynamická data planet

Způsob výpočtu nebo zdroj efemerid není dosud vybrán. Než se přidá, zaznamenej instituci/autora, verzi a datum, licenci, přesnost a podmínky použití. Upřednostni výpočet v hodinkách, aby GPS pozorovatele neopustila zařízení.
