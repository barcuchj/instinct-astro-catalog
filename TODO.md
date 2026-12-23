# TODO

## Dokončeno

- [x] Oddělit veřejná katalogová data od soukromé Connect IQ aplikace.
- [x] Připnout OpenNGC `v20260501`, ověřit SHA-256 a zaznamenat CC BY-SA 4.0 atribuci.
- [x] Importovat všech 110 Messierových označení, normalizovat NGC/IC labely a sloučit 651 jednoznačných `Dup` řádků.
- [x] Zachovat M102 jako nejistý historický alias NGC 5866 a uchovat upstream tvrzení, že jde o duplicitu M101.
- [x] Mapovat OpenNGC typy a Hubbleovy podtypy do češtiny včetně M73 jako asterismu.
- [x] Připravit počáteční curation 61 snadných cílů pro TS ED 125/975 a Sky-Watcher 305/1500 při Bortle 5, Měsíci pod obzorem, dobré průzračnosti a bez filtrů.
- [x] Generovat deterministický balíček se třemi chunky do 8 KiB a manifestem SHA-256.
- [x] Generovat stabilní `data/latest.json` ukazující na verzovaný manifest pro kontrolu nové verze klientem.
- [x] `DATA-04`: dynamické polohy planet Merkur–Neptun ponechat v samostatné aplikaci; veřejný statický katalog neobsahuje jejich koeficienty ani časově proměnné souřadnice.
- [x] `DATA-05`: znovu sestavit release, ověřit staged diff/licenci a aktualizovat PR #1. Release `2026-12-23.1` je sloučený do `main` a dostupný přes stabilní `data/latest.json`.

## Rozpracováno

- [ ] `DATA-02`: individuálně projít další Messierovy/NGC/IC kandidáty a doložit hraniční příznaky. První výběr zůstává konzervativní; zejména NGC kandidáti programu Astronomical League nejsou automaticky označeni jako snadní.

## Odloženo

- [ ] Aktivovat automatický fetch manifestu/JSON bloků z hodinek až po dokončení klientské cache a simulátorového testu. Veřejný repozitář bude hostit soubory přes raw GitHub URL; veřejný účet ani externí server nejsou potřeba.
