# Can we claim 95% precision at unfamiliar operators?

**Still unproven.** Of 213 passages, 14 qualified across eight unfamiliar transit operators. None named a replacement lift and neither reader proposed one. Precision has zero predictions to divide by and recall has zero reference links. Omitting each operator in turn, or retaining only the first passage per operator and template (11 passages), gives the same conclusion.

## Does a different archive link make a passage new?

Two [Perth route examples](interchange.md) matched the original development passages exactly. All ten links stay out of the target. On the full 24-passage retest, both standalone versions differed from the browser reference rules on those two examples. The browser and standalone results must be reported separately.

## Can a clean ID result conceal an instruction?

Yes. The [Naoetsu event notice](https://www.echigo-tokimeki.co.jp/information/detail?id=2685) closes a study room. Riders using the lifts during the restriction need to contact staff for guidance. Both releases correctly avoided treating the platform pairs 1–2 and 3–4 as lift numbers. **Neither marked either staff phrase.** On a separate retest the local copy tool gave only its general reminder to consult the source. An editor needs to retain the access condition even when there is no replacement ID.

| Japanese input | Part of the transfer score? | Both readers |
|---|---|---|
| Naoetsu, two adjacent bullets | Yes, one temporary restriction | No IDs or location prompts, 0 of 2 staff phrases covered |
| [Repair completed](https://ainokaze.co.jp/23161) with obsolete text removed | No, completed work | No IDs or location or condition prompts |
| Same update with two deleted sentences retained | No, repeated article | Same output |
| [Parking changes during lift construction](https://ainokaze.co.jp/21213) | No, parking restriction | No IDs or location or condition prompts |

The [labels and exclusions](https://github.com/SaiManas2106/detour-loop/commit/f0d8e46) preceded inference. See the [selection and overlap checks](platform-plan.md) and [first readings](../data/relations/platform-readings.json). Run `python -B tools/platform_review.py` to check the stored outputs. The optional `--captures artifacts` also requires the private HTML and earlier sources. The three excluded readings contribute no additional operators or observations to the target.

## Did the remaining directory entries yield a positive?

The [remaining 223 distinct feed addresses](notice-language-plan.md) yielded 196 readable snapshots. The 64 selected alert occurrences added no qualifying new operator. We have accounted for all 272 entries in the fixed pool including one duplicate address. A failed download or a keyword miss cannot count as a correct negative.

The [Boston language diagnostic](editor-briefing.md) includes five events with numbered alternatives in a familiar system. On 77 language views both readers found 20 passenger links, added one and missed 25. This gives 95.24% precision and 44.44% recall. The English subset alone retained 10 of 10 passenger links. The other versions share nine events. The repeated views, low recall and familiar source make this unsuitable as evidence for the unseen-operator target.

## Can an equipment count trigger a false instruction?

The [Aichi Loop Railway schedule](https://www.aikanrailway.co.jp/pdf/station/elevator.pdf) captured on December 31 names four stations and gives approximate January inspection times. The numbers 2, 1, 2 and 2 describe how many lifts each row covers. Neither reader treated them as asset IDs. We [fixed the labels and extraction rules before scoring](https://github.com/SaiManas2106/detour-loop/commit/95c832c).

| Same page, different extraction | Characters | Extra passenger IDs | Extra closure IDs | Review highlights |
|---|---:|---:|---:|---:|
| Visible text in reading order | 280 | 0 | 0 | 0 |
| All glyphs including invisible punctuation | 326 | 0 | 0 | 0 |
| Native PDF content order | 349 | 0 | 0 | 0 |

Both versions gave these [first readings](../data/relations/aichi-readings.json). Only the first row counts. The notice describes an interruption. Empty ID lists say nothing about whether a particular lift is available. The [selection notes](aichi-plan.md) explain the two incomplete Saitama posters and the separate BART plan. Run `python -B tools/aichi_review.py` to check the recorded results. The optional `--captures artifacts --verify-pdf` requires the original private captures, GTFS bindings and the two PDF libraries. This month's digest prevents a replacement file at the same address from silently changing the test.

## What did the third search find?

The [22-feed search](copy-labels.md) retained 52 leads from 716 alert occurrences. No new operator qualified. Two [Swedish campus instructions](copy-results.md) named alternatives. Both readers found 86 and missed H6A. Both also incorrectly suggested the fragment 06 in one Toronto notice. The facilities publisher and the previously seen transit operator are outside the transfer sample. The [copying experiment](field-loss.md) checks the risk of losing a closure when directions survive.

## What did another 16 feeds add?

The [next search](alert-search-plan.md#frozen-results) screened 5,476 alerts from 15 readable feeds. One download failed. The 69 relevant texts included 67 equipment counts and two location directions. Neither version invented an ID. Only one of the two landmarks appeared in a highlight. No text added a new operator with a numbered alternative, and the 69 controls stay outside the table below.

## What did a second feed change?

The [ten-feed search](rouen-plan.md) screened 647 alerts. Two feeds carried the same four Rouen disruptions. The first changed the wording. For example, the [Joffre-Mutualité passenger page](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11279) describes access between the platform and the outside. The processed version describes the mezzanine. An editor should verify that endpoint before copying directions. The event appears once in the test, with the original wording.

The [four references](https://github.com/SaiManas2106/detour-loop/commit/4798ca1) were fixed before scoring. Neither release proposed a false passenger ID. **Both missed all three printed closure codes**, including 1CMR5 at Joffre-Mutualité. These codes describe the outage in the heading. Their physical asset mapping is unverified. Our separate [first readings](../data/relations/rouen-readings.json) preserve that failure. A blank reading never clears a draft.

The [French diagnosis](closure-trace.md) found that all three codes survive in the original network headings but disappear in the processed feed. In the original text, ID shape, placement and abbreviated status each present a problem. The editor held all six constructed drafts using these codes for review, with zero equipment-specific warnings.

## Can an interstate number look like a lift?

The [Charlotte extension](shuttle-plan.md) adds two June 2025 elevator outages to the six eligible passages in the original panel. At [Sharon Road West](https://www.charlottenc.gov/CATS/News/Service-Alert-%E2%80%93-Sharon-Road-West-Elevators-Out-of-Service) one alternative station has I-485 in its name. Neither release identified the highway or the phone number as a lift. At [Tyvola](https://www.charlottenc.gov/CATS/News/Service-Alert-Tyvola-Station-Elevators-Out-of-Service) neither release returned a number either. The two alerts count as one shuttle template when station names are collapsed. Before the Rouen study, that left seven eligible examples across five operators.

Both releases still highlighted a shuttle description on both passages. Those are two broad prompts with no specific replacement lift. A clean equipment-ID result can coexist with extra reading. The [first outputs](../data/relations/charlotte-readings.json) preserve the spans, separately from the numbered-ID score. The [references](../data/relations/charlotte-labels.json) and comparison plan were [committed before scoring](https://github.com/SaiManas2106/detour-loop/commit/b059710).

The question is whether a bulletin editor can trust a highlighted replacement ID. A separate question is whether the tool identified the equipment out of service. The second question matters even when the first answer is correct.

The [draft diagnostic](identity-audit.md) shows why a general hold and an equipment-specific warning need separate measurements. It also checks the difference between internal codes and printed numbers at 42 stations.

A separate [test of 110 Boston revisions](update-audit.md) found all 51 passenger links and 100 of 121 closed IDs. In one update the editor lost a specific warning even though the closure remained in the new text. These are familiar-operator results, outside the 205-passage comparison and the new-operator target.

In [130 additional alerts](revision-check.md) the two readers also found 167 of 170 recommendations without extras. Every positive description overlapped prior material. The [screening method](revision-check-plan.md) explains why alert numbers alone cannot define an unfamiliar sample.

## One new bulletin gives two useful tests

On 20 March 2026 [AMT Genova](https://www.amt.genova.it/amt/ascensori-stazione-metro-di-sarzano-santagostino-temporanea-sospensione-del-servizio-dal-20-marzo/) described work at Sarzano/Sant’Agostino. The same two lift numbers appear on opposite sides of different instructions. Both readers gave these results.

| Section supplied to the reader | Passenger lift expected | Passenger lift returned | Closed ID returned |
|---|---|---|---|
| 1 closed | 2 | 2 | None |
| 2 closed | 1 | 1 | None |
| 3 closed | No ID | No ID | None |

Given the entire bulletin, both returned **1 and 2** for passengers and no closed IDs. Those are the right passenger IDs in aggregate. The output alone cannot tell an editor which direction applies. Treating the two directions as simultaneous would create a false conflict. Verify the applicable heading before holding a draft.

The sections supplied by the evaluator gave 2/2 correct passenger links and 0/3 closed IDs. This is one new event at a familiar operator. The whole article is a separate check on the same text and adds no observations.

## Can a working neighbor trigger a false instruction?

The [Buenos Aires subway board](https://emova.com.ar/index.php/accesibilidad/) lists lift descriptions and statuses. We reviewed every station with a stopped lift in one [operator feed snapshot](https://apiaccesibilidad.emova.com.ar/Accesibilidad.svc/getlineas). The [locked method](scope-plan.md) preserves the 40 lift descriptions and their statuses in 13 station blocks.

- Both readers made **zero false passenger suggestions** on all 13 boards, including the ten that mix working and stopped lifts. A working lift might lead somewhere else.
- Both missed **17 of 17 stopped IDs**. The feed already supplies a status flag. For this format, an editor should use the supplied equipment status and check the connection manually. A blank reading gives no assurance that equipment is working.
- Emova was new to the project. Its status board contains no direction to use a specific substitute. Counting all 23 working lifts as correct alternatives would reward guessing.

The remaining two controls also produced no passenger IDs. In [Kyiv](scope-plan.md#two-further-controls), 8 identifies a reopened exit. The host was already in the project history. Only indexed wording was available for Pittsburgh’s Mt Lebanon outage. The [locked references](../data/relations/scope-labels.json) and [first results](../data/relations/scope-readings.json) keep both cases visible.

## Evidence for the target

| Evidence | Original passages or sections | Passenger links correct / expected | Extra | Role in the decision |
|---|---:|---:|---:|---|
| [c2c and HTM](frozen-operators.md), [Detroit](street-review.md) | 3 | 0 / 0 | 0 | Eligible. No positive example. |
| [Metrovalencia](identity-audit.md#a-new-operator-in-spain) | 3 | 0 / 0 | 0 | Eligible. Four outages on one operator board. |
| [Charlotte](shuttle-plan.md) | 2 | 0 / 0 | 0 | Eligible. Two shuttle alerts, one family. |
| [Rouen](rouen-plan.md) | 4 | 0 / 0 | 0 | Eligible. Three closure headings and one assistance schedule. |
| [Genoa](scope-plan.md) | 3 | 2 / 2 | 0 | One prior operator |
| [Buenos Aires](scope-plan.md) | 13 | 0 / 0 | 0 | Structured station status |
| [Salvador](cabin-trial.md) | 2 | 0 / 2 | 0 | One municipal event with two missed cabins |
| [Boston](lamp-wording.md) | 151 | 124 / 124 | 0 | Familiar network |

The table shows selected groups. The [original breakdown](reader-coverage.md) covers **205 passages in 14 languages**, including guides, indexes and development retests. Two Charlotte and four Rouen alerts, one Aichi schedule and one Naoetsu restriction bring the extended comparison to 213. The blind panel stays fixed at 205. No previously correct passenger link was lost anywhere in this replay. Recall on unseen operators remains unknown. Labels were prepared with AI assistance. [Independent reading](operator-panel.md) and [volunteer timing](timed-review.md) have different purposes and neither supplies a transfer score.

## Reproduce the decision

Run from the repository root with Python, without credentials or network access.

```sh
python -B tools/numbered_validation.py
python -B tools/numbered_validation.py --require-target
```

The first command checks the [reader freeze](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and recounts the public results for both versions. It fingerprints the reader’s 71 local modules and 13 referenced JSON assets with normalized line endings. The second command intentionally exits with code 1 while the primary target is unproven. A successful software test only verifies the calculation.

With the original private source archive, add `--captures artifacts` to repeat inference, check station coverage against the snapshot, reconstruct all three section boundaries and compare the entire bulletin. The [18 labels and protocol](https://github.com/SaiManas2106/detour-loop/commit/a1a586d) were committed before prediction. The [Valencia plan](identity-plan.md) and its three references were committed separately before testing that operator. All 202 earlier candidate records were preserved. No tuning or translated inputs were used.

The [scoring program](../tools/numbered_validation.py) counts exact passage and ID pairs. It requires positive denominators, at least 95% precision, no recall decline and no previously correct link lost. A gain at one station cannot cancel a loss at another. The [tests](../tests/test_numbered_validation.py) include that failure and the threshold boundary.

Run `python -B tools/rouen_review.py` for the earlier four Rouen alerts and operator omissions at that stage. Its optional `--captures artifacts` also requires the ten original downloads, the catalog, GTFS bindings, the rendered text and all prior sources. `python -B tools/shuttle_review.py` retains the earlier Charlotte comparison. The public check uses source digests and stored predictions. The full Aichi overlap check also screens the later feed controls and supplementary cases from [Sweden and Toronto](copy-results.md). Repeating it on private captures requires the archived feeds and GTFS bindings.

For the next round, prioritize original passenger bulletins that explicitly pair a closed unit with a numbered alternative, from multiple unaffiliated operators. Screen these packets too before locking new labels. Report different events and recurring templates separately. The [sampling limits](relations.md#prospective-rule-for-the-next-field-test) apply even if a small sample passes.
