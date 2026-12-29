# Does the reader work on a new publisher?

[Design](role-transfer-plan.md) · [Reader frozen](https://github.com/SaiManas2106/detour-loop/commit/4333f9c) · [Labels registered](https://github.com/SaiManas2106/detour-loop/commit/a3dfc65) · [First predictions](../data/assistance-clauses-results.json) · [Source list](clause-followup.md)

**One more correct passenger ID, no previously correct ID lost, four wrong suggestions still present.** The improvement on new publishers comes from a single parking guide. Exclude that guide and the two readers have identical passenger ID scores. Keep a person responsible for every bulletin.

## What changed for an editor

A list of lifts can include the one that is broken, one for deliveries and one passengers can use. The [parser](../clause_reader.py) keeps column headings aligned with the cells beneath them, follows a shared action across a short list and retains printed source positions. It checks row width, ranges, conflicting roles and conditions separately. An editor can trace a recommendation and see whether an instruction in the draft dropped the time restriction or used a freight lift.

Try this invented case from the repository root in PowerShell.

```powershell
"Date | Closed lift | Freight lift | Alternative lift`n09:15 | 05 | 18 | B09" | python -B tools/read_outage.py --model copy
```

Look at `recommended_ids` for B09, `affected` for 05, `goods` for 18 and `condition_spans` for the timed row. The raw candidate list can include digits from the time. It is not a recommendation. This is a local review of historical text. It cannot certify current service.

## The new-publisher result

These are counts of distinct intended passenger IDs per passage. Precision divides correct suggestions by all suggestions. Recall divides correct suggestions by all intended IDs. Complete requires the exact set on a positive passage. The ten checked originals include two readings from rendered PDF pages. Indexed excerpts have weaker provenance.

| Set | Reader | Correct | Extra | Missed | Precision | Recall | Complete |
|---|---|---:|---:|---:|---:|---:|---:|
| 17 fresh publishers | Previous | 6 | 4 | 15 | 60.0% | 28.6% | 3/9 |
| Same 17 | New parser, simple cues | 7 | 4 | 14 | 63.6% | 33.3% | 3/9 |
| Same 17 | New parser, learned roles | 7 | 4 | 14 | 63.6% | 33.3% | 3/9 |
| 10 originals | Previous | 2 | 3 | 15 | 40.0% | 11.8% | 1/7 |
| Same 10 | New | 3 | 3 | 14 | 50.0% | 17.6% | 1/7 |
| 7 indexed | Both | 4 | 1 | 0 | 80.0% | 100% | 2/2 |

* The two new transit sources are indexed controls. [Sacramento](https://www.sacrt.com/alerts/) gives a conditional shuttle instruction. [Brescia](https://www.bresciamobilita.it/news/ascensore-vittoria-temporaneamente-fuori-servizio) describes taxi access linked to platform opening hours. Both readers avoided a made-up numbered lift and missed both conditions. Neither passage names a replacement unit. Precision and recall for that transit task remain unmeasured.
* The remaining sources are building and access instructions. At [Jamsil](https://jamsil.chamc.co.kr/guide/location/parking.cha) the reader now finds one of six units across two routes. All 14 missed passenger IDs are in Korean directions with compact boarding instructions, successive legs, multiple unit markers or dotted lists.
* Four false suggestions remain. A starting point was treated as a destination in [Bascom Hall](https://intranet.bascom.wisc.edu/elevators/). Three units came from Japanese delivery instructions. The freight purpose was recognized for only one of five expected IDs.
* The reader missed all seven required conditions and the sole numbered campus closure. Even a complete list can hide a lost audience restriction. The two excluded passages include a related municipality and one previously seen London passage. They are retained for audit.

The labels were prepared with AI assistance. This was a targeted search, with one passage per publisher and uneven difficulty. There is no independent human adjudication of this batch. The sample cannot establish a 95% precision claim or unchanged recall across agencies.

## Testing the learned component

The [five-way local classifier](../clause_model.py) scores passenger directions, closures, freight, worker instructions and other mentions. It uses a fixed multilingual cue dictionary and regularized logistic regression on 292 authored phrases. The threshold is 0.75. No agency, URL, station, language name or raw unit number enters the fitted weights. Training uses the Python standard library. The output score is not a calibrated probability of safety.

Holding out whole instruction families showed an improvement from [74 errors](../data/clause-weights.json) to [14](../data/clause-transfer.json) on the same initial 172 examples after adding 120 examples covering all five roles. Across all 292 there were 14 errors, including 10 substitutions and four escorted journeys. Simple cue priority made 48. Withholding each language gave zero errors, but the dictionary already covers each language.

The [additional overlap audit](../data/clause-novelty.json) found that 277 of 292 language holdouts and 223 of 292 family holdouts had an identical combination of classifier inputs in their training split. The following tests refit the model without those matches.

| Held out at fitting time | Examples | Wrong roles | Extra passenger labels | Missed passenger labels |
|---|---:|---:|---:|---:|
| One exact input combination, original training | 172 | 18 | 0 | 18 |
| One combination, expanded training, same 172 scored | 172 | 4 | 0 | 4 |
| One combination, all 58 combinations in turn | 292 | 4 | 0 | 4 |
| Whole family and all matching combinations across languages | 292 | 63 | 14 | 25 |

The last comparison was worse than simple priority. All 14 extra passenger labels in this stress test came from staff examples. This measures a classifier refit under restricted training, before extraction and editorial safeguards. It is separate from the four extra IDs in the field test. On both the previous 19 real passages and all 19 follow-up passages, substituting cue priority for learned selection produced identical saved readings. The extraction changes have evidence of value. Any incremental benefit from the fitted weights on real texts is still open.

## Regression evidence

* The [previous 19 passages](roles-followup.md) were development material. The [retest](../data/assistance-clauses-retest.json) went from 2 correct, 2 extra and 17 missed passenger IDs to 19 correct with no extras. Exact positive lists rose from 2/7 to 7/7. Warning coverage rose from 0/6 to 4/6, conditions from 0/7 to 6/7, freight from 2/4 to 4/4 and staff from 0/1 to 1/1. Exact places stayed at 1/2 and restoration at 0/1.
* [192 invented tables](../tools/column_cases.py) rotate four columns, two ID sets and four languages. The previous reader found eight correct passenger IDs with 12 extras and 184 misses. Both new variants found all 192, with all timed holds, closures and cargo cases. These are related permutations.
* Four earlier authored suites totaling 632 passages showed identical readings. Boston retained 188 correct links and 132 warnings. The private comparison covered 943 earlier distinct texts across 110 files. No passenger IDs changed. Four passages gained closure markings, two gained qualification information. [Change list](../data/clause-archive-changes.json)
* A subsequent full test run found four failures in older checks involving negated closures, changes of subject and ambiguous ranges. The [guard correction](https://github.com/SaiManas2106/detour-loop/commit/e9ee5ec) addressed those existing tests. The training data, weights, registered labels and field scores were untouched. Private replays matched both saved comparisons exactly after that fix.

## Reproduce

```text
python -B tools/train_clauses.py
python -B tools/clause_novelty.py
python -B tools/clause_check.py
python -B tools/clause_check.py --fresh
```

The first two commands refit on authored examples. The others regenerate synthetic readings or calculate scores from saved results. Re-reading the real captures requires the private source folder and the extra flag `--captures artifacts`. The archive comparison uses `--history artifacts` on the development command. No operator credentials or paid service are involved.

The next independent test should vary the same route between passenger, worker and shipment instructions, include direction changes across sentences and measure the completeness of conditions on each leg. Keep these 19 passages out of future first-test totals.
