# Instrukce pro Instinct Astro Catalog

## Data a licence

- Jde o veřejný katalogový projekt pro samostatnou aplikaci Instinct Astro Guide.
- Zdroj OpenNGC musí být připnutý na verzi `v20260501` s přesnými SHA-256 kontrolními součty. Nikdy tiše nepřejdi na pohyblivou upstream větev.
- Surové CSV ukládej jen do ignorované `data/source/`; nikdy je necommituj.
- Odvozená katalogová data vyžadují CC BY-SA 4.0, atribuci a share-alike. Každý release zaznamená zdroj, verzi, použité a upravené údaje.
- Vlastní zdrojový kód a testy jsou pod licencí MIT (`LICENSE`); tato licence nepřebíjí CC BY-SA 4.0 pro OpenNGC-derived data.
- `easy_125` a `easy_305` ponech `null`, dokud není objekt ručně/zdrojově posouzen podle potvrzené podmínky: Bortle 5, Měsíc pod obzorem, dobrá průzračnost, bez filtrů. „Snadný“ znamená snadnou detekci a identifikaci. Chybějící fotometrická data nesmějí sama znamenat snadný cíl.
- Zatím nevydávej celý normalizovaný mezikatalog; cílový výstup pro hodinky musí být kompaktní, vybraný a validovaný.

## Soukromí

- Repozitář neobsahuje GPS, identifikátory zařízení, pozorovací historii, klíče ani tokeny.
- Planetární data řeš tak, aby aplikace neposílala polohu uživatele vzdálenému serveru.
- Dynamické planetární cíle zahrnují Merkur–Neptun; Měsíc je mimo potvrzený rozsah.

## Vývoj a GitHub

- Zachovej malý import bez zbytečných závislostí; testy používají jen syntetické fixture.
- Před commitem ověř diff, `.gitignore`, surová data, secrets a velikost datových artefaktů.
- Pracuj v krátké větvi `feat/`, `fix/`, `docs/`, `test/` nebo `chore/`; Conventional Commit; draft PR proti `main`.
- GitHub Actions spusť jen při změnách relevantních kódu/testů/workflow; používej `concurrency` s `cancel-in-progress: true`.
