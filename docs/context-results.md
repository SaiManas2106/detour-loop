# Four number matches, one pair to verify

Open **Impact → See a real example from Dortmund**. An editor is about to reuse a detour to lift 2. A second notice lists that lift as unavailable. Turn on **Include matches from other stations** to inspect the three other pairs a search by lift number alone would return.

![One same-station match and three matches at different stations](station-comparison.png)

## What the editor can do with this result

The [Dortmund archive](https://dortmund-lebt.de/2026/06/29/verkehrslage-dortmund/) reproduces four notices attributed to DSW21. At Westfalenhallen, the notice for lift 1 recommends lift 2 for a period spanning 20 April to 3 July 2026. A second notice lists lift 2 out from 11 May to 11 August. Both printed ranges include 29 June. **Ask the operator to verify the detour before reusing it.** Westfalenpark and Westentor have their own lifts with those numbers.

The [comparison](../archive_check.py) uses the first model predictions and manually transcribed station, affected lift and date fields. It compares all four notices together on one illustrative day, using inclusive calendar dates and the desk’s time checks within each station and operator. The two uncertain windows remain unbounded. Station identity alone rules out three pairs here. The archive cannot verify when both versions were visible or whether either lift worked. [DSW21's live page](https://www.bus-und-bahn.de/verkehrsmeldungen) is a changing source.

**What we measured** was the difference in candidate pairs. An operator with station identifiers could also filter by station. The model's contribution is finding the proposed lift in prose. The demo makes it possible to review the resulting match and the discarded candidates. Minutes saved, incidents prevented and revenue remain unmeasured. To test the business case, compare time to a correct decision, missed conflicts and unnecessary holds in the [counterbalanced editor exercise](editor-trial.md).

## What happened on previously unseen passages?

[Plan](operator-challenge.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/9ec24ec) · [Labels before scoring](https://github.com/SaiManas2106/detour-loop/commit/d39206a) · [First predictions](../data/context-transfer-scores.json)

Both readers returned the same correct sets of IDs on these eight passages. Keep the four groups separate. Each ID is counted at most once per passage. A descriptive cue asks a reviewer to read an unnumbered direction or availability statement.

| Source and scope | Passages | Correct IDs | Extra / missed | Descriptive cues found |
|---|---:|---:|---:|---:|
| HOCHBAHN lift works at [Schlump](https://www.hochbahn.de/de/presse/pressemitteilungen/neue-aufzuege-fuer-u3-schlump-109244) and [Wandsbek Markt](https://www.hochbahn.de/de/presse/pressemitteilungen/neuer-aufzug-fuer-u1-wandsbek-markt-119166) | 2 | 0 | 0 / 0 | 0 of 0 |
| [Dortmund third-party archive](https://dortmund-lebt.de/2026/06/29/verkehrslage-dortmund/), similar templates | 4 | 2 | 0 / 0 | 1 of 1 |
| [Nuremberg municipal access information](https://www.nuernberg.de/internet/stadtportal/christkindlesmarkt.html), limited hours | 1 | 0 | 0 / 0 | 1 of 1 |
| [WMATA Pentagon](https://www.wmata.com/news/pentagon-station-construction.html), entrance closure | 1 | 0 | 0 / 0 | 1 of 1 |

**The 95% target across new operators is still open.** The new operator-issued lift notices contained no numbered alternatives. Precision and recall are undefined for that group. The two archive recommendations were both found, with no extras. Those two links share an operator and similar language. They are separate from the [prior operator study](transit-results.md), which found 22 correct, two extra and zero missed on 36 passages. Adding the two Hamburg controls leaves the count at 22/24 precision (91.7%) and 22/22 recall (100%) across first readings by successive versions. The positive links in this strict comparison still all come from Lyon. No independent human labels or reviewer outcomes are available.

### One failure the ID metric missed

At Lorenzkirche, the first reader found the reference to a department-store lift but split a time at the dot in 9.30. The highlight started at character 240 and omitted the opening-hours condition. The revised excerpt covers characters 142 to 287, end exclusive. The [capture check](../tools/context_eval.py) verifies both readings, including unchanged IDs. Try **Test notices → Inspect one notice with the local AI → Limited opening hours** for an invented example. The reader does not infer a lift ID or verify current access from a description.

## Did the local model improve?

The [context reader](../context_reader.py) adds weights trained on [84 fictional examples](../tools/train_context.py), plus rules for explicit warnings, unavailable equipment and directions by description. The following comparisons use previously examined data. The reader receives only text, including the heading where available. Neither method receives the expected lift ID.

| Known sample | Prior precision → revised | Prior recall → revised | Correct / extra / missed, before → after |
|---|---:|---:|---:|
| 284 Boston notices | 98.52% → 99.50% | 100% → 100% | 200 / 3 / 0 → 200 / 1 / 0 |
| 69 New York directions | 97.83% → 98.04% | 88.24% → 98.04% | 45 / 1 / 6 → 50 / 1 / 1 |

[Both remaining errors](../data/context-known.json) matter. Boston notice 382243 suggests its own unavailable lift 858. The reader flags the two mentions for review and the extra ID still counts. In New York the source prints 231X where the inventory expects EL231X. The reader preserves the literal ID, counting one extra and one miss. No earlier correct link was lost. All 211 known links on 249 earlier passages and all 48 on 72 warning cases were retained with no extras.

## Reproduce the checks

Run `python -B tools/train_context.py` and `python -B tools/context_eval.py` from the repository root. The first reproduces the added weights. The second runs the known Boston, New York and warning cases and audits saved predictions against the locked labels. Original third-party text stays out of the repository. With the local snapshots, `python -B tools/context_eval.py --captures` also verifies text digests, regenerates the first and revised readings and checks the 249 older passages. The archived publisher repeated previews alongside expanded messages. We removed duplicate preview text, navigation and extra whitespace and kept the heading and message body. Labels were AI-assisted.

The local inspector and `python -B tools/read_outage.py --model context` use the revised reader. The portable desk shows saved examples. These experiments do not give the standalone reader permission to change a publication decision.
