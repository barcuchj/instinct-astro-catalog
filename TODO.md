# TODO

## Dokončeno

- [x] Oddělit veřejná katalogová data od soukromé Connect IQ aplikace.
- [x] Zvolit OpenNGC jako připnutý výchozí zdroj a zaznamenat CC BY-SA 4.0 povinnosti.
- [x] Určit cílový rozsah Messier / NGC / IC / planety a modely 125 mm / 305 mm.
- [x] Implementovat stdlib import připnutých CSV s checksum/schema validací, syntetickými testy, všemi 110 M označeními a M102 aliasem.
- [x] Ustálit referenční podmínku „snadný“: Bortle 5, Měsíc pod obzorem, dobrá průzračnost, bez filtrů; jde o detekci/identifikaci.
- [x] Zahrnout planety Merkur–Neptun; Měsíc vynechat.
- [x] Implementovat deterministický packer, metadata podmínek, manifest, SHA-256 a limit 8 KiB s rezervou pod limitem 32 KiB.

## Plánováno – kompaktní katalog

- [ ] `DATA-01`: mapovat upstream typy na stabilní české typy/podtypy a definovat malé aplikační schéma.
- [ ] `DATA-02`: vytvořit reprodukovatelný seznam snadných M/NGC/IC pro 125mm a 305mm; záznamy s nedostatečnými daty neoznačit automaticky jako snadné.
- [ ] `DATA-04`: rozhodnout dynamický výpočet planet a endpoint statického hostingu; zaznamenat limity a zdroje.
- [ ] `DATA-05`: po ruční kuraci vydat první katalog až po kontrole licence, atribuce, reprodukovatelnosti a velikosti dat.
