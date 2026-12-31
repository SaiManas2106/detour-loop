# Which unit is the alternative?

[Results and the Cedarvale error](copy-results.md) · [Original protocol and labels](https://github.com/SaiManas2106/detour-loop/commit/e9843b6)

The [third transit search](field-loss-plan.md) was fixed at [a35230c](https://github.com/SaiManas2106/detour-loop/commit/a35230c). This page records the screening decisions and two separate follow-up groups before either reader evaluated them. [Source digests](../data/relations/copy-sources.json) · [AI-assisted references](../data/relations/copy-labels.json) · [Reconstruction](../tools/copy_sources.py)

## Twenty-two service feeds

December 31, 2026 UTC. Of 22 catalog IDs, 19 produced readable feeds, including three without alerts. The requests for mdb-1777, mdb-3391 and tld-5847-sa returned 504, 404 and 404 respectively. The 73,036 entities include vehicle or trip information. Only **716 were alert occurrences**. There were 794 distinct renderings when counted within each feed and summed, including translations. One Renfe alert ID appeared twice outside the lift sample. The screen tracks position as well as identity so neither occurrence is discarded.

| Source | Selected occurrences | Renderings | Why it supplies no new transit test |
|---|---:|---:|---|
| GTT, Turin | 1 | 1 | [Prior operator](instruction-sources.md). Lift named by location. |
| Renfe | 39 | 56 | [Prior operator](feed-results.md). Includes failed units, tracks and railway works. |
| Metro Bilbao | 1 | 2 | [Prior operator](contexts-followup.md). Spanish and Basque on one event. |
| DELFI, Germany | 6 | 6 | A redistribution feed. No issuer or source link attached to these alerts. The numbers describe tracks. |
| Maryland Transit Administration | 2 | 2 | [Prior operator](passenger-followup.md). Alternative stations. |
| Toronto Transit Commission | 3 | 3 | [Prior station examples](../data/focused-retest.json). The numbers identify unavailable equipment. |
| **Total** | **52** | **70** | No confirmed, numbered passenger alternative from an unfamiliar transit operator. |

The effect and multilingual term search is a discovery method with unknown recall. Only Toronto moves to a separate closure check. No row enters the [211-passage comparison](numbered-validation.md).

## Two Swedish campus incidents with a replacement

These are real facilities notices from **one unfamiliar publisher**, Akademiska Hus. They are outside the transit target. We found two numbered instructions by directed search, so these examples cannot estimate their frequency. Score each dated section separately, counting the three updates as a single incident when interpreting results. Never combine earlier advice and a later repair into one live direction.

| Wording tested | Alternative | Unavailable |
|---|---|---|
| [Frescati, Stockholm](https://www.akademiskahus.se/en/Campus-Real-Estate/Stockholm/frescati/issues/4215) · 6 September 2024 | None | 87 |
| Same incident · 17 September | 86 | 87 |
| Same incident · 25 October | None | None. The repair is reported complete. |
| [Campus Norrköping](https://www.akademiskahus.se/campus--fastigheter/linkoping/campus-norrkoping/issues) · 6 October 2026 | H6A | H6B |
| [Täppan freight lift](https://www.akademiskahus.se/campus--fastigheter/linkoping/campus-norrkoping/issues/5145/) · 17 December 2026 | None | No printed lift ID. Dates and hours are controls. |

Use the original English paragraphs for each Frescati update in isolation. Exclude the retrospective page title and decorative dividers. For the two Swedish cases use the listed heading and text from the lift card and the full linked freight notice, respectively. These are all the lift cards on the captured Norrköping page. Decode HTML and collapse inline whitespace without rewriting the words. Keep the two languages separate. The [operator history check](../tools/operator_gate.py) screens the host, issuer and fingerprints. Check excerpts and masked patterns against the 2,898 prior passages plus the 69 [additional controls](alert-search-plan.md).

## Three more codes that occur only in titles

Use every selected Toronto alert from the [service feed](https://bustime.ttc.ca/gtfsrt/alerts), with the original short heading and description. Score the exact closure labels at [Museum](https://www.ttc.ca/routes-and-schedules/13/1/14649) (2Y1L), Forest Hill (ELV02-B) and Cedarvale (06-ELV-B). None recommends a numbered alternative. Retain truncated headings, leading zeros and hyphens. As in [Rouen](closure-trace.md), a printed code does not establish a physical asset mapping.

## Decisions fixed before prediction

For each group report correct, extra and missed links per role and release. A fragment counts as an extra if returned, and does not satisfy the full ID. Check each group for a previously correct link lost. Keep the full set of outputs even when empty. On each passage with an ID, also try a short English draft with that ID in the frozen desk. Report the exact ID in the draft, a warning against that ID, a general hold and an unavailable comparison separately. A restored lift or an unnumbered freight notice has no draft probe. These drafts are constructed. A held draft never earns credit for a specific warning.
