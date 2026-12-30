# First readings on additional operators

The [reader at c55d8b2](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and the [eligibility and decision rules](relations.md#prospective-rule-for-the-next-field-test) predate this search. Compare it to the previous closure reader from 9be7a2d. Use unchanged weights, no calibration and the same original-language passage for both. Labels below are AI-assisted readings made before running either version. This is a targeted sample from public information on 30 December 2026.

## Locked cases

| Source | Language | Classification | Reading before prediction |
|---|---|---|---|
| [c2c](https://www.c2c-online.co.uk/media-centre/latest-news/work-to-commence-on-chafford-hundred-lift-upgrade/) | en | New operator | Chafford Hundred. The substitute is bus X80. The date and bus route are not lift IDs. |
| [Amtrak](https://www.amtrak.com/stations/pvd) | en | shared station | Providence. The garage lift is unavailable. The effective date is the only number. Shared station with MBTA, treated as related. |
| [Železnice Slovenskej republiky](https://www.zsr.sk/en/sluzby-verejnosti/pre-cestujucich/list-of-stations-and-their-accessibility?id=132068) | sk | infrastructure outage | The underpass lift has failed. Stairs are the only reported access. |
| [Hanoi Metro](https://metrohanoi.vn/cap-nhat-tinh-hinh-cong-tac-kiem-tra-sua-chua-khac-phuc-tai-cac-nha-ga-tuyen-2a-cat-linh-ha-dong/) | vi | Index excerpt | Line 2A. One faulty lift and one faulty escalator at different stations. Both 01 values are counts. |
| [Metro Istanbul](https://www.metro.istanbul/SeferDurumlari/Ariza) | tr | Index excerpt | Altunizade. Entrance 1 identifies an entrance to the lift undergoing planned work. |
| [South Florida Regional Transportation Authority](https://media.tri-rail.com/connector?_t=1750364667&cmd=file&target=v1_XEFib3V0XFJpZGVyIEluZm9ybWF0aW9uXEZyZXF1ZW50bHkgQXNrZWQgUXVlc3Rpb25zIC0gYWRhIC02LTI1LnBkZg2#page=3) | en | operator guide | The alternate is at the next available station. Numbered options in a contingency guide are not equipment. |
| [Ente Autonomo Volturno](https://www.eavsrl.it/linee-flegree-impianti-di-risalita-ascensore-na-148-fuori-servizio-della-stazione-di-fuorigrotta-del-29-12-2026/) | it | Known operator | Fuorigrotta. NA 148 is the failed asset. A nearby station name does not supply a numbered replacement. |
| [Tokyo Jitsugyo Health Insurance Society](https://www.tojitsu-kenpo.or.jp/contents/bn2/pdf/i2026summer.pdf#page=15) | ja | facility outage | One of lifts 1 and 2 at a time will be renewed. No direction to use a named unit. |
| [National Taiwan University College of Medicine](https://ntucmlac.cloud.ntu.edu.tw/userfiles/news/20171221-%E5%B0%8F%E5%9E%8B%E5%8B%95%E7%89%A9%E7%B5%84%E4%BD%BF%E7%94%A8%E8%80%85%E8%A6%8F%E7%AF%8412-17.pdf#page=1) | zh | facility guide | Conditional entry. Use 3 ordinarily and 5 during maintenance. The door numbers repeat those IDs. |
| [Metroselskabet](https://m.dk/da/linjer-og-koereplaner/orientkaj-koebenhavn-syd/?_rsc=1plyr) | da | Index excerpt | Copenhagen M4 page. Only the street-level lift is reported unavailable here. |
| [HTM](https://www.htm.nl/nieuwsberichten/lift-halte-spui-kapot/) | nl | New operator | Spui. Passengers needing a lift are directed to the lift at Grote Markt. |
| [Greater Anglia](https://www.greateranglia.co.uk/about-us/news-desk/news-articles/greater-anglia-advises-passengers-next-phase-chelmsford-station) | en | Known operator | Chelmsford. Platform 1 is served by the suspended lift. Accessible taxis and a minibus are suggested. |

Search included station outages, ferry services, asset status lists and accessible transfer instructions in Europe, Asia, the Americas and Australasia. Save short relevant passages locally and [publish references and digests](../data/relations/frozen-operators.json). Pages and search snippets can change. Four candidates were removed before scoring for text containment with older cases, including passages from Bielefeld, Perth and two hospitals in Taiwan. Keep cases with known issuers as diagnostics when their passages are distinct.

Primary evidence requires a directly retrieved operating agency outage. Screen aliases, names and host relationships against prior top-level data, plus exact, normalized, digit-masked and embedded passages including the last field and Boston wording batches. Treat Providence conservatively because it is a shared Amtrak and MBTA station. ŽSR is a rail infrastructure manager. The Tri-Rail guidance and the campus entrance procedure describe conditional situations. Keep guides, venue works, prior operators and index excerpts outside the primary result. Include this registry in future novelty checks.

For each eligible operator, count unique (passage, instructed lift ID) pairs, extra and missed links, and previously correct links lost. Repeat with each operator omitted. Require at least one true and one predicted link, at least 95% precision, no loss of recall and zero lost correct links. Report undefined denominators. A location can still be useful even when there is no equipment ID. Test exact distinguishing spans separately. Keep every locked row regardless of performance.

## First result

[Labels locked in Git](https://github.com/SaiManas2106/detour-loop/commit/989689e) · [First readings](../data/relations/frozen-readings.json) · [Offline scorer](../tools/frozen_operators.py) · [Blind review](operator-panel.md)

The 12 original passages passed the duplicate screen against 1,570 earlier texts and each other. Both readers returned the same equipment sets on this sample.

| Direct new operator | Reference passenger IDs | Correct | Extra | Missed | Lost vs earlier |
|---|---:|---:|---:|---:|---:|
| c2c | 0 | 0 | 0 | 0 | 0 |
| HTM | 0 | 0 | 0 | 0 | 0 |

**The 95% target remains unverified.** Neither reader invented a lift ID. Neither passage gives a numbered substitute. Precision and recall are both undefined, including after omitting either operator. There is no positive link here on which to test recall preservation. The separate [Boston replay](lamp-wording.md) again recovered all 124 links in 151 notices with no extra or lost links. The operator is familiar.

HTM describes a genuine alternative by location. Both readers missed that location and prompted on a bus substitution at c2c. Across all 12 passages neither reader identified either distinguishing place exactly. The Tri-Rail passage received a broad highlight. Both readers prompted on two passages without a target, c2c and Greater Anglia. Both missed two passenger IDs on the campus guide, and three affected IDs in the Italian and Japanese passages combined. These diagnostic errors remain in the record. No labels or inference behavior changed after the first reading.

Run `python -B tools/frozen_operators.py` to recount every case and the operator omissions. With the local archive, add `--captures artifacts` to repeat the overlap checks and both predictions. Reuse `prior` and add this batch to the history before further prospecting. Expand the target sample with original outage notices explicitly offering other lifts by ID, preferably from several unrelated networks. Keep those separate from the [controlled editor exercise](number-edits.md).

[Next test on a new municipal operator in Brazil](cabin-trial.md) · [Separate timed survey](timed-review.md)
