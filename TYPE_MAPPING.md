# České typy objektů

Packer odvozuje `type_cs` a volitelný `subtype_cs` z polí OpenNGC `Type` a `Hubble`. Text se do každé curation položky neopisuje, takže jeden zdrojový kód nemůže dostat různé české názvy podle ručního přepisu.

| OpenNGC `Type` | `type_cs` | `subtype_cs` |
| --- | --- | --- |
| `*` | Hvězda | — |
| `**` | Hvězda | Dvojhvězda |
| `*Ass` | Hvězdná asociace | — |
| `OCl` | Hvězdokupa | Otevřená |
| `GCl` | Hvězdokupa | Kulová |
| `Cl+N` | Hvězdokupa | S mlhovinou |
| `G` | Galaxie | Odvozeno z `Hubble` níže |
| `GPair` | Skupina galaxií | Dvojice |
| `GTrpl` | Skupina galaxií | Trojice |
| `GGroup` | Skupina galaxií | Skupina |
| `PN` | Mlhovina | Planetární |
| `HII` | Mlhovina | Oblast H II |
| `EmN` | Mlhovina | Emisní |
| `RfN` | Mlhovina | Reflexní |
| `DrkN` | Mlhovina | Temná |
| `Neb` | Mlhovina | Neurčená |
| `SNR` | Pozůstatek supernovy | — |
| `Nova` | Nova | — |
| `Other` | Jiný objekt | — |

`Dup` se při importu sloučí do jednoho jednoznačného cíle a `NonEx` se do watch balíčku nezařazuje. Neznámý typ je chyba importu/packeru, nikoli tichý štítek.

## Hubbleova morfologie galaxií

- `E…` → eliptická.
- `E-S0` → eliptická / lentikulární.
- `S0` → lentikulární; `S0-a` → lentikulární / spirální.
- `S…` → spirální.
- `SB…` → spirální s příčkou.
- `SAB…` → spirální s přechodnou příčkou.
- `I…` → nepravidelná.
- `E?` a `S?` → podtyp se neukazuje, protože zdrojový kód je nejistý.

Jedna obsahová výjimka: NGC 6994 / M73 se zobrazuje jako **Asterismus**, protože tento objekt není přesvědčivou skutečnou hvězdokupou, přestože jej OpenNGC vede pod obecným typem `Other`. M102 se nevykresluje jako druhý cíl M101; jeho sporný alias NGC 5866 se označí `identity_uncertain` a detail obsahuje vysvětlení.

Zdroj kódů a významu `Hubble`: [OpenNGC field guide v20260501](https://github.com/mattiaverga/OpenNGC/blob/v20260501/NGC_guide.txt). České štítky a výjimka M73 jsou vlastní transformace katalogu a podléhají podmínkám pro odvozená data uvedeným v [LICENSE-DATA.md](LICENSE-DATA.md).
