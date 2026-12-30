# Which lift can the passenger use?

**30 December 2026, before running either reader.** Use the [frozen release](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and its existing closure baseline on identical inputs. The [18 references](../data/relations/scope-labels.json) are AI-assisted readings. No independent adjudication yet. Keep every result, including abstentions. Original passages and feed snapshots stay local.

## One notice, three different closures

[AMT Genova, 20 March 2026](https://www.amt.genova.it/amt/ascensori-stazione-metro-di-sarzano-santagostino-temporanea-sospensione-del-servizio-dal-20-marzo/) describes maintenance at Sarzano/Sant’Agostino. Two lifts are to remain operational. Use all three sections headed by a lift closure, with both arrival and departure instructions where present. Flatten HTML tags to spaces, collapse whitespace and trim. Count distinct passenger and affected IDs within each section.

| Condition | Passenger lift | Reason |
|---|---|---|
| 1 closed | 2 | Includes a train change to reach the other platform. |
| 2 closed | 1 | Travel direction reverses. |
| 3 closed | None named | Only an entrance is specified. |

Also run the full bulletin from the article title after the breadcrumb through the third section, excluding publication details. SHA-256 `66e28ea0118d7e7cb5602007f8c0e0b85f92aecfccb10ae5d4fa1a1b4ccb59ae`. Report IDs by role and compare to the union across conditions. A role set alone cannot establish which lift is available under which condition. The heading boundaries are supplied during the section test. Do not claim automatic segmentation. This is a new passage from a **known operator**. All four readings belong to one event and contribute zero primary observations.

## A working lift is not a referral

Use the [Emova accessibility board](https://emova.com.ar/index.php/accesibilidad/) and its [public Buenos Aires subway feed](https://apiaccesibilidad.emova.com.ar/Accesibilidad.svc/getlineas). The UTF-8 snapshot has SHA-256 `6f582f370e9b2fa6273f84a79da57f558f568536ee29ebecd11d2510915d4fca`. From all 85 station entries take every station with at least one stopped lift. Keep **all** its lift entries in feed order. Collapse whitespace within each description, append the operator’s Spanish status label as displayed and join with a line break. Exclude timestamps, escalators and navigation. None of the 13 stations is in the page’s station suppression list.

The 40 entries include 17 stopped lifts and 23 working ones. Ten stations have both. Count stopped IDs as affected. No passenger instruction is given. Count false passenger referrals by ID and by station, including on the ten mixed boards. Measure affected precision and recall separately. This is one new operator and one structured snapshot, separate from free-text outage notices. No inference about the usability of any route.

## Two further controls

- [Kyiv Metro, 23 June 2025](https://t.me/s/metro6/419) and [district copy](https://svyat.kyivcity.gov.ua/news/stantsiia-metro-sviatoshyn-vykhid-8-do-chornobaivskoi-ploshchi-vidnovyv-svoiu-robotu). Use only the original post, without the subscription link. Exit 8 reopened while a lift remained under repair. No lift ID. Exclude from the primary group because of the previously encountered platform host.
- [Pittsburgh Regional Transit, Mt Lebanon](https://truetime.portauthority.org/bustime/wireless/html/servicebulletindetail.jsp?direction=Light+Rail%3AINBOUND&id=Light+Rail%3A99995&route=Light+Rail%3ARED&serviceBulletinName=Mt+Lebanon+Elevator+OS&showAllBusses=off). Retain the indexed subject, service and message, collapsing table separators to spaces. The direct host timed out. No lift ID. Retain the index flag even though the operator is new.

## Decision

Use the [existing eligibility and precision rule](relations.md#prospective-rule-for-the-next-field-test). Check prior names, affiliates, domains, normalized fingerprints, masked templates and containment against 1,587 archived passages. Keep the two extended trials and these two controls outside the primary outcome. Do not count mirrored sections, working lifts, exits, stations or repeated copies as independent replacement instructions. Add these sources to future exposure checks. Preserve the frozen model, thresholds and wording.
