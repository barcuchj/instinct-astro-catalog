# Instinct Astro Catalog

Veřejný datový repozitář pro samostatnou Connect IQ aplikaci [Instinct Astro Guide](https://github.com/barcuchj/instinct-astro-guide). Neobsahuje její zdrojový kód ani osobní polohy.

## Rozsah katalogu

- Všech 110 čísel Messierova katalogu se zachováním označení a aliasů; zvláštní pozornost M40/M45 a historickému aliasu M102.
- Příznaky `easy_125` a `easy_305` pro objekty Messier, NGC a IC; u NGC/IC se zveřejní jen vybrané snadné cíle. Příznaky jsou zvlášť pro aperturu 125mm refraktoru a 305mm Dobsonu.
- Planety Merkur–Neptun jako dynamické cíle; Měsíc není v rozsahu a současné souřadnice planet se nesmí vydávat za pevná katalogová data.
- Katalogové označení, český typ/podtyp, souřadnice DSO a jen dostupné údaje potřebné k vysvětlení klasifikace.

Aplikace lokálně dopočítá výšku pro aktuální čas a GPS pozorovatele a zobrazí jen objekty s výškou nejméně 30°. Potvrzená referenční podmínka pro „snadný“ je obloha Bortle 5, Měsíc pod obzorem, dobrá průzračnost a žádný předpokládaný filtr. Štítek znamená snadnou detekci a identifikaci cíle, nikoli záruku pozorovatelnosti za každé oblohy.

## Data, publikování a licence

Zdrojová databáze je OpenNGC, připnutá verze `v20260501`. Je dostupná pod CC BY-SA 4.0; odvozená katalogová data musí zachovat atribuci a share-alike podmínky. Podrobnosti jsou v [SOURCES.md](SOURCES.md), [LICENSE-DATA.md](LICENSE-DATA.md) a [popisu importu](CATALOG_IMPORT.md). Vlastní importní/packovací kód je pod licencí MIT v [LICENSE](LICENSE).

Záměr: generovat malé verzované JSON bloky s manifestem a kontrolními součty. Cílová velikost bloku je nejvýše 8 kB, tedy výrazně pod limitem 32 kB jedné položky Garmin `Application.Storage`. Surové stažené zdrojové soubory se necommitují. Konkrétní endpoint a proces zveřejnění budou stanoveny před prvním vydáním dat.

## Stav

Je hotový deterministický upstream import s kontrolou checksumů a syntetickými testy. Přibyl packer pro kurátorský vstup: umí vytvořit deterministické chunky do 8 KiB a manifest se SHA-256, ale bez skutečných kurátorských záznamů zatím žádná produkční data negeneruje. Celý normalizovaný upstream mezivýstup má přibližně 15,6 MB, proto se necommituje ani neposílá na hodinky. Navazující kroky jsou v [TODO.md](TODO.md).
