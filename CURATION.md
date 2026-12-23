# První výběr snadných DSO

Datum kurátorské revize: 2026-12-23.

Vstupní rozhodnutí jsou v [`curation/initial-easy.json`](curation/initial-easy.json). Každý záznam je jedinečný kanonický objekt; vygenerovaný watch pack obsahuje jen objekty snadné alespoň pro jeden zadaný dalekohled.

## Výsledek

- 61 unikátních DSO: 46 Messierových cílů a 15 dalších NGC/IC objektů.
- `easy_125 = true`: 53 objektů (38 Messierových a 15 NGC/IC).
- `easy_305 = true`: všech 61 objektů.
- 8 cílů je v této revizi jen pro 305mm Dobson: M50, M53, M65, M76, M84, M86, M87 a NGC 5866.
- NGC 5866 se zobrazuje jako kanonický cíl; M102 je připojeno jako nejisté historické označení s vysvětlením.

Podmínky: Bortle 5, Měsíc pod obzorem, dobrá průzračnost, bez filtrů. „Snadný“ znamená detekce a identifikace, ne detail. Okamžitá výška 30° je samostatný lokální filtr aplikace.

## Rozhodnutí a hranice důkazů

- Messierův výběr je konzervativní. U galaxií a mlhovin nestačí integrovaná magnituda; rozhoduje i plošný jas, rozměr a typ.
- NGC 7789 je zahrnutá už pro 125mm refraktor: cílem je detekce difuzního zesílení, ne rozlišení hvězd.
- NGC 7009 je intrinsicky snadná planetární mlhovina, ale při limitu 30° se v ČR zobrazí jen těsně a na nejjižnějším okraji.
- M50 je blízko výškového limitu: při zeměpisné šířce 50° N vrcholí přibližně 32°.
- M76 je pro 305mm odůvodněná extrapolace z pozorování menší aperturou, ne přímé měření přesně při Bortle 5.
- NGC 5866/M102 je `easy_305 = true`, `easy_125 = false`. Pozorování 12,5″ při SQM-L 21,3 a záznamy menšími aperturami podporují snadné rozpoznání oválu; model Nightbase hodnotí při Bortle 5 jako snadný už 150mm Newton. Přímý 305mm záznam přesně při Bortle 5 nebyl nalezen. Neimplikuje to viditelnost prachového pásu.
- Další NGC/IC z programu Astronomical League zatím nejsou automaticky přidány; seznam je kandidátní fond a vyžaduje kontrolu po jednotlivých objektech.

Podrobné zdůvodnění viditelnosti a hraničních objektů je v soukromém app repozitáři v `docs/visibility-candidates.md`; tato veřejná poznámka shrnuje všechna rozhodnutí potřebná k reprodukci balíčku.

## Podpůrné zdroje

Zdroje podpírají pozorovací stránku rozhodnutí, ale jejich text ani obrázky se do balíčku nekopírují.

- [Astronomical League Urban Observing Program](https://www.astroleague.org/urban-observing-program/) a [jeho seznam DSO](https://www.astroleague.org/urban-program-deep-sky-objects-list/) – kandidátní množina pro Bortle 5 a horší, apertury 6–10″; zařazení do programu samo o sobě neznamená snadnost.
- [Faint Fuzzies – otevřené hvězdokupy](https://www.faint-fuzzies.de/en/observations-open-clusters.php) – přímé záznamy NGC 663 a NGC 7789 v Bortle 5/5+.
- [Faint Fuzzies – Messierův katalog](https://faint-fuzzies.de/en/observations-messier.php) – pozorování NGC 5866/M102 menšími aperturami i 12,5″ přístrojem.
- [Nightbase – M102/NGC 5866](https://nightbase.app/galaxies/m102-spindle-galaxy) – modelová, nikoli pozorovací, obtížnost podle apertury a Bortle.
- [Skyhound](https://observing.skyhound.com/archives/) – jednotlivé popisy a doporučené apertury, mimo jiné pro [M3](https://observing.skyhound.com/archives/may/M__3.html), [M35](https://skyhound.com/observing/archives/jan/M_35.html), [M37](https://skyhound.com/observing/archives/jan/M_37.html), [M48](https://observing.skyhound.com/archives/feb/M_48.html), [M57](https://skyhound.com/observing/archives/jul/M_57.html), [M64](https://observing.skyhound.com/archives/apr/M_64.html), [M81/M82](https://www.skyhound.com/observing/archives/mar/M_81.html), [M76](https://observing.skyhound.com/archives/nov/M_76.html), [NGC 2392](https://observing.skyhound.com/archives/feb/NGC_2392.html), [NGC 6210](https://observing.skyhound.com/archives/jun/NGC_6210.html), [NGC 7009](https://www.skyhound.com/observing/archives/aug1/NGC_7009.html) a [NGC 7662](https://www.skyhound.com/observing/archives/oct/NGC_7662.html).
- [Binocular Sky – IC 4665](https://binocularsky.com/binoc_object_file.php?aperture=70&object_id=IC4665) a [NGC 6633](https://binocularsky.com/binoc_object_file.php?aperture=100&object_id=NGC6633) – malá apertura jako podpůrný důkaz pro otevřené hvězdokupy.
- [Tony Flanders – jarní Messierovy objekty](https://tony-flanders.com/messier-guide-early-spring/) – přímé porovnání obtížnosti M65 a M66.
- [SEDS – historická identifikace M102](https://messier.lamost.org/seds/seds.org/messier/en/m/m102d.html) a [Sky-Watcher SynScan V5 manual](https://inter-static.skywatcher.com/downloads/synscan_v5_hand_control_manual_sshcv5-f-170808v2-en.pdf#page=21) – historická nejistota aliasu; manuál identitu M102 nerozlišuje.

`easy_*` jsou vlastní kurátorská rozhodnutí. Tato databáze nepřevádí cizí popisy ani pozorovací logy. Licence pozorovacích webů se nepoužívají jako licence pro jejich obsah; v tomto projektu se z nich nepřebírá text, obrázky ani jejich databázové záznamy.

## Reprodukce

Surové zdroje OpenNGC stáhni do ignorované `data/source/`, pak spusť:

```sh
python3 tools/import_openngc.py --source-dir data/source --output /tmp/instinct-astro-normalized.json
python3 tools/pack_catalog.py --catalog /tmp/instinct-astro-normalized.json --curation curation/initial-easy.json --output-dir data/release/2026-12-23.1
```

Packer ověří schéma, aliasy, souřadnice, booleany, českou typologii, SHA-256 a plnou UTF-8 velikost chunku. Každý JSON chunk je nejvýše 8 192 bajtů; celý balíček má jen několik desítek kilobajtů. Odvozené datové soubory podléhají CC BY-SA 4.0 podle [LICENSE-DATA.md](LICENSE-DATA.md); importní a packovací kód je MIT.
