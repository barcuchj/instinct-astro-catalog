# Instinct Astro Catalog

Veřejný datový repozitář pro samostatnou Connect IQ aplikaci [Instinct Astro Guide](https://github.com/barcuchj/instinct-astro-guide). Neobsahuje její zdrojový kód ani osobní polohy.

## Rozsah katalogu

- Všech 110 čísel Messierova katalogu se zachováním označení a aliasů; zvláštní pozornost M40/M45 a historickému aliasu M102.
- Příznaky `easy_125` a `easy_305` pro objekty Messier, NGC a IC; u NGC/IC se zveřejní jen vybrané snadné cíle. Příznaky jsou zvlášť pro aperturu 125mm refraktoru a 305mm Dobsonu.
- Planety jako dynamické cíle; jejich současné souřadnice se nesmí vydávat za pevná katalogová data.
- Katalogové označení, český typ/podtyp, souřadnice DSO a jen dostupné údaje potřebné k vysvětlení klasifikace.

Aplikace lokálně dopočítá výšku pro aktuální čas a GPS pozorovatele a zobrazí jen objekty s výškou nejméně 30°. Štítek „snadný“ bude vycházet z popsaných referenčních podmínek; není zárukou pozorovatelnosti za každé oblohy.

## Data, publikování a licence

Zdrojová databáze je OpenNGC, připnutá verze `v20260501`. Je dostupná pod CC BY-SA 4.0; odvozená katalogová data musí zachovat atribuci a share-alike podmínky. Podrobnosti jsou v [SOURCES.md](SOURCES.md) a [LICENSE-DATA.md](LICENSE-DATA.md).

Záměr: generovat malé verzované JSON bloky s manifestem a kontrolními součty. Cílová velikost bloku je nejvýše 8 kB, tedy výrazně pod limitem 32 kB jedné položky Garmin `Application.Storage`. Surové stažené zdrojové soubory se necommitují. Konkrétní endpoint a proces zveřejnění budou stanoveny před prvním vydáním dat.

## Stav

Repozitář nyní obsahuje dokumentaci a plán. Zatím neobsahuje hotový katalog ani nasazený endpoint. Navazující kroky jsou v [TODO.md](TODO.md).
