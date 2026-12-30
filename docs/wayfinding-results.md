# Where should the reader look?

## Locked before either reading

[Reader frozen at 9fcade6](https://github.com/SaiManas2106/detour-loop/commit/9fcade6) before the discovery searches. [Prior plan](location-transfer.md) and [labels with fingerprints](../data/assistance-wayfinding-sources.json). These are historical excerpts selected for distinct problems. Search favoured notices with a lift instruction or a closure. This is a small, deliberately difficult sample, with no sampling frame. The labels are AI-assisted and have no independent adjudication. There was no training on the sample.

| Source | Role | What a correct reading preserves |
|---|---|---|
| [Ente Autonomo Volturno](https://www.eavsrl.it/linea-metropolitana-impianti-di-risalita-ascensori-fuori-servizio-di-aversa-ippodromo/) | operator outage | Aversa Ippodromo names the failed unit, not an alternative. |
| [Freiburger Verkehrs AG](https://www.vag-freiburg.de/aktuelles/meldung/stadtbahnbruecke-aufzug-3-wird-abgebaut) | operator outage | The lift is out, and two track numbers describe where it led. |
| [Kita-Osaka Kyuko Railway](https://www.kita-kyu.co.jp/wp/wp-content/uploads/2025/05/tenken202506.pdf#page=1) | operator maintenance | Minoh-kayano inspection explicitly requires no stoppage. |
| [Hallandstrafiken](https://www.hallandstrafiken.se/nyheter/artiklar/2026-03-06-avstangd-hiss-vid-halmstad-resecentrum) | authority outage | Halmstad directs passengers to a walking route. |
| [Jernhusen](https://www.jernhusen.se/hitta-din-station/lund-centralstation/) | station outage | Lund Västra gives a closure only. |
| [City of Helsingborg](https://helsingborg.se/trafik-och-stadsplanering/trafik-och-byggprojekt/hissen-vid-ramlosa-station-byts-ut/) | authority update | Ramlösa reports reopening following an earlier closure. |
| [City of Yasu](https://www.city.yasu.lg.jp/ikkrwebBrowse/material/files/group/2/202403_syuusei.pdf#page=6) | authority outage | The north exit closure points to a specific footbridge. |
| [Münchner Verkehrs- und Tarifverbund](https://efa.mvv-muenchen.de/sta2/de-09162-100_hauptbahnhof100.pdf#page=1) | authority detour | München Hauptbahnhof identifies a street shared by the lift and entrances. A passage is closed. |
| [Town of Ando](https://www.town.ando.nara.jp/cmsfiles/contents/0000002/2563/No.575.pdf#page=16) | authority outage | Horyuji separates north and south closure dates, then suggests stairs. |
| [St. Clair County Transit District](https://scctd.org/westbound-elevator-at-east-riverfront-station-out-of-service-starting-december-13/) | authority outage | East Riverfront uses a lift in the opposite direction. Previously studied rail network. |
| [APAG Aachen](https://www.apag.de/de/parkobjekte/parkhaus-ebv-carre) | facility outage | A lift is under maintenance in a car park. |
| [Primary Stages](https://www.primarystages.org/accessibility) | third party guide | Only the second sentence of the uptown directions. Two successive passenger IDs on a familiar network. |
| [San Francisco State University](https://accessalert.sfsu.edu/alerts/past-alerts?page=7) | facility outage | The direction distinguishes the other end of the building. A new passage on a known campus. |

Only the first two are new direct operator outages. No passenger replacement number is printed in those excerpts. One mentions two track numbers next to an unavailable lift. Neither silence nor a correct warning earns passenger recall credit.

Yasu and Munich give new location instructions on public authority sources. St. Clair covers a network seen through Metro Transit St. Louis. Primary Stages gives directions on the familiar New York network and the campus is familiar too. Keep those three outside any new-network result. The Japanese schedule is a no-stop control. Station managers, transport authorities and municipal or building publishers stay separate from direct operators.

Each location label identifies a particular occurrence of the distinguishing place, including the named footbridge, the street, the first direction attached to the lift, or the end of the building. A correct reading requires an instruction for that lift and the exact printed place. No credit for finding the station elsewhere. An unnumbered highlight on an excerpt with no such instruction is an extra prompt. A passenger ID and an affected ID are separate links. The guide excerpt begins at the numbered instruction. The existence of guide IDs does not qualify as a replacement in an outage notice.

Use the original language, remove layout markup and join wrapped lines, retaining digits and punctuation. The first screen used the earlier register, whole-passage fingerprints, host families and masked templates. The later containment check below caught an excerpt this missed. Direct access here describes reading the publisher's page or file. Judgments about operators and network relationships still require manual review. Text stays in a private local archive. No traveller should base a trip on these historical examples.

## First readings

The [labels](https://github.com/SaiManas2106/detour-loop/commit/9f78e30) were committed before recording the [coordinates and equipment](../data/assistance-wayfinding-first.json). Both readers gave identical results on every excerpt. The table preserves all raw first readings, including the later exclusion.

| Group | Instruction present and highlighted | Exact place with instruction | Correct unavailable IDs | Extra location prompts on other excerpts |
|---|---:|---:|---:|---:|
| Two new direct operator outages | None present | None present | 0/2 | 0/2 |
| Eight other new publishers | 2/2 | 0/2 | None present | 0/6 |
| Three familiar settings | 2/2 | 1/2 | None present | 0/1 |

Both versions missed the German and Italian affected IDs. Neither promoted a closed unit to a recommendation. The two passenger links in the third-party guide were found, with no extras elsewhere. Neither precision nor recall on numbered alternative lifts can be estimated from the new operators. Both versions found the campus location but missed the footbridge, the street shared with other access points and the direction before the lift noun. The [controlled edits](location-transfer.md) improved. This first check does not demonstrate transfer of that improvement.

From the project root run `python -B tools/wayfinding_check.py` to check novelty and rescore saved coordinates. Add `--captures artifacts` with the original private excerpts to reproduce the extraction. Recording is exclusive so an existing file cannot be overwritten by the command.

## Exclusion and revision

The St. Clair direction was already inside a longer archived passage. Its [whole-passage fingerprint differed](../data/assistance-wayfinding-overlap.json). Both raw readings stay public, but this case is excluded from evidence. The revised check normalizes case, width, spacing and punctuation, compares both containment directions across 1,368 earlier texts, then checks earlier cases in this batch. The remaining 12 excerpts include three location instructions. Two are on unfamiliar sources and one is on a familiar campus. This check cannot prove the absence of paraphrases.

On those three, the first reader localized **1/3**. After inspecting the errors we added general support for named structures in Japanese, German street names and English lift directions. On the **same three** the revised reader localized **3/3**. Both found the instructions themselves. There were no extra place prompts on the nine remaining controls. The affected equipment misses remain at 2/2. Neither the new rules nor the human exercise change the underlying weights or the numbered lift logic.

This is a debugging result. The sample is now familiar. Run `python -B tools/wayfinding_check.py --retest --captures artifacts` with the archived material. The [first output](../data/assistance-wayfinding-first.json) is read-only on retests. Evaluate the next sources without changing the new patterns or selecting examples on their predictions.
