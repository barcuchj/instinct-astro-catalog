# Instinct Astro Catalog

Veřejný datový repozitář pro samostatnou Connect IQ aplikaci [Instinct Astro Guide](https://github.com/barcuchj/instinct-astro-guide). Neobsahuje její zdrojový kód ani osobní polohy.

## Rozsah katalogu

- Import zachovává všech 110 čísel Messierova katalogu. Watch výběr obsahuje jen potvrzené snadné cíle; M40 zůstává dvojhvězdou, M45 otevřenou hvězdokupou a sporné M102 se připojuje k NGC 5866 jako nejistý alias.
- Příznaky `easy_125` a `easy_305` pro objekty Messier, NGC a IC; u NGC/IC se zveřejní jen vybrané snadné cíle. Příznaky jsou zvlášť pro aperturu 125mm refraktoru a 305mm Dobsonu.
- Planety Merkur–Neptun jako dynamické cíle; Měsíc není v rozsahu a současné souřadnice planet se nesmí vydávat za pevná katalogová data.
- Katalogové označení, český typ/podtyp, souřadnice DSO a jen dostupné údaje potřebné k vysvětlení klasifikace.

Aplikace lokálně dopočítá výšku pro aktuální čas a GPS pozorovatele a zobrazí jen objekty s výškou nejméně 30°. Potvrzená referenční podmínka pro „snadný“ je obloha Bortle 5, Měsíc pod obzorem, dobrá průzračnost a žádný předpokládaný filtr. Štítek znamená snadnou detekci a identifikaci cíle, nikoli záruku pozorovatelnosti za každé oblohy.

## Data, publikování a licence

Zdrojová databáze je OpenNGC, připnutá verze `v20260501`. Je dostupná pod CC BY-SA 4.0; odvozená katalogová data musí zachovat atribuci a share-alike podmínky. Podrobnosti jsou v [SOURCES.md](SOURCES.md), [LICENSE-DATA.md](LICENSE-DATA.md) a [popisu importu](CATALOG_IMPORT.md). Vlastní importní/packovací kód je pod licencí MIT v [LICENSE](LICENSE).

Verzovaný balíček `2026-12-23.1` obsahuje 61 objektů ve třech UTF-8 JSON blocích do 8 192 bajtů a manifestu se SHA-256. `data/latest.json` ukazuje na aktuální verzovaný manifest, takže hodinky mohou při spuštění zjistit novou verzi. Po sloučení do `main` jsou soubory dostupné přes veřejné GitHub raw URL; samostatný server ani účet hostingu nejsou potřeba. Surové stažené zdrojové soubory se necommitují.

## Stav

Je hotový deterministický import připnutého OpenNGC, česká typologie, počáteční curation 61 snadných cílů a validovaný kompaktní pack. Celý normalizovaný upstream mezivýstup má přibližně 15,6 MB, proto se necommituje ani neposílá na hodinky. Planety zatím v balíčku nejsou: použitelný výpočetní zdroj a licenční podmínky se musí vyřešit před publikací efemerid. Další kroky jsou v [TODO.md](TODO.md).
