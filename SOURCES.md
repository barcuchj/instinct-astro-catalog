# Zdroje a atribuce

## OpenNGC

- **Autor/udržovatel:** Mattia Verga a přispěvatelé projektu OpenNGC.
- **Použitá verze:** `v20260501` (při buildu stáhnout přesně tuto značku, nikoli pohyblivou větev).
- **Zdroj:** [OpenNGC – GitHub](https://github.com/mattiaverga/OpenNGC/tree/v20260501); [README a popis sloupců](https://github.com/mattiaverga/OpenNGC/blob/v20260501/README.md); [NGC CSV](https://raw.githubusercontent.com/mattiaverga/OpenNGC/v20260501/database_files/NGC.csv).
- **Licence:** CC BY-SA 4.0, jak uvádí upstream README.
- **Ověření vstupu:** importer ověřuje přesné SHA-256 bajtů obou připnutých CSV; hodnoty a postup jsou v [CATALOG_IMPORT.md](CATALOG_IMPORT.md).
- **Plánované použití:** výběr Messierových, NGC a IC cílů; katalogová označení/aliasy; souřadnice; dostupná klasifikace, rozměry a fotometrické údaje pro odůvodnění snadnosti.
- **Plánované změny:** výběr podmnožiny pro SynScan katalogy, kanonizace označení a aliasů, české typy/podtypy a příznaky `easy_125`/`easy_305` pro deklarované referenční podmínky.

Při prvním vydání dat doplň datum stažení, seznam skutečně použitých polí a změny oproti předchozí verzi. Význam povrchové jasnosti `SurfBr` se přebírá z upstream [NGC field guide](https://github.com/mattiaverga/OpenNGC/blob/v20260501/NGC_guide.txt): B-band průměr uvnitř 25 mag izofoty, nikoli V-band.

## Dynamická data planet

Způsob výpočtu nebo zdroj efemerid není dosud vybrán. Než se přidá, zaznamenej instituci/autora, verzi a datum, licenci, přesnost a podmínky použití. Upřednostni výpočet v hodinkách, aby GPS pozorovatele neopustila zařízení.
