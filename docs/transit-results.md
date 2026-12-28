# Can the standalone reader find a replacement elevator at a new operator?

**28 December 2026. The 95% operator target remains open.** Across three prospective rounds, 36 operator-issued elevator outage passages yielded 22 correct links, 2 extra and 0 missed, or **91.7% precision and 100% recall**. All 13 passages that named a replacement or intermediate lift came from the same operator, TCL in Lyon. The other 12 operators supplied controls. The revised reader removed both extras on retest. It still needs an independent positive test at further operators.

[Follow-up with Hamburg controls and a separate Dortmund archive](context-results.md) · [Protocol](transit-plan.md) · [First predictions](../data/transit-results.json) · [Field comparison](../data/bulletin-results.json) · [Final audit](../data/map-results.json)

**29 December follow-up.** [Four Genoa notices](unnumbered-results.md) add a second operator with explicit alternatives. The first attempt missed all 12 links. The repaired reader recovered them on the same articles. These results remain separate from this earlier study.

## What changed for a reviewer

A [TCL Line A notice](https://www.tcl.fr/disruptions/accessibilite?date=4919122026&line=line%3ASYTNEX%3AA) identified elevator 211 as affected, then named 211 in its detour. The local reader returns a hold for review and highlights both positions. Three notices had that pattern, with IDs 211, 213 and 844. It is a conflict in the published text. The application cannot infer what the passenger encountered. The page changes over time.

The first multilingual model also mistook the affected elevator for an alternative twice when the detour gave no replacement number. One notice suggested contacting an agent. The second suggested an elevator by location. Training on fictional examples with different field headings fixed both on retest. The warning runs after classification and never removes a prediction.

Try the same review on an invented example in PowerShell.

~~~powershell
"Affected equipment: Elevator 29`nDetour: Please use elevator 29." | python -B tools/read_outage.py --model map
~~~

Look for `conflicts`, `affected_spans`, `recommendation_span` and the hold message. `recommended_ids` describes what the notice says. Check the original before acting. The `map` option reads **text**, including text extracted from detour maps. It cannot infer a route from a drawing. `mention_groups` preserves IDs printed together and their offsets, including affected and incidental mentions. Character positions start at zero and end just before the reported end offset. No step-free route, equipment readiness or service restoration is established.

## First reading of each set

Each version was [frozen](https://github.com/SaiManas2106/detour-loop/commit/4cc2c7d) before opening its independent texts. The [field revision](https://github.com/SaiManas2106/detour-loop/commit/bc6f89a) and [map revision](https://github.com/SaiManas2106/detour-loop/commit/d04c210) followed separate plans. These rows show the results available at each stage. The totals combine successive versions. The last model has a separate, much smaller test.

| First reading | Cases | Correct | Extra | Missed |
|---|---:|---:|---:|---:|
| Transit, seven new operators, elevator interruptions | 27 | 22 | 2 | 0 |
| Transit, entrance and escalator work | 9 | 5 | 0 | 1 |
| Bulletin, three new operators, elevator interruptions | 6 | 0 | 0 | 0 |
| Bulletin, municipal elevator restriction in Okayama | 1 | 0 | 0 | 4 |
| Bulletin, Frankfurt escalator work | 3 | 1 | 0 | 0 |
| Map, three new operators, elevator interruptions | 3 | 0 | 0 | 0 |
| Map, municipal elevator outage in Ōtsu | 1 | 1 | 0 | 0 |

- The previous layout model returned no correct IDs and no extra IDs on the first 27. The new reader preserved recall and found all 22. Excluding the three self-reference cases gives 18 correct and 2 extra, or 90% precision. Taking one case per affected asset in the first round gives 15 correct and 2 extra. The measured result depends on repeated instructions. [TCL Line D example](https://www.tcl.fr/disruptions/accessibilite?date=1328122026&line=line%3ASYTNEX%3AD)
- The [Frankfurt notice](https://www.vgf-ffm.de/de/fahrgastinfo/barrierefreies-reisen/status-fahrtreppen/) identifies a lift during an escalator outage. It is excluded from elevator-outage precision. In the first round a [Taipei entrance diversion](https://www.metro.taipei/News_Content.aspx?n=30CCEFD2A45592BF&s=2D1C6E2BD15043EB&sms=72544237BBE4C5F6) was missed. The later model recovered it on retest.
- The [Okayama detour](https://www.city.okayama.jp/cmsfiles/contents/0000075/75201/1Fto2F-V1%28Japanese%29.pdf#page=1) identified three options for one movement and a fourth lift for the next. The bulletin reader missed all four. Map-specific grouping and context recovered those four on known text. A comma inside a destination list initially cut off the final verb, which the last parser change fixed.
- The [Ōtsu station-access notice](https://www.city.otsu.lg.jp/machi/c/doro/69196.html) instructed people to use 4 during work on 5. On this fresh municipal case the bulletin reader predicted both, and the map reader returned only 4. The three new railway controls had no named alternatives. An empty set of true and predicted IDs gives undefined precision and recall. This last round did not independently test recall on a positive issued by a railway operator.

The 50 independent passages span 15 publishers and 34 expected links. The 38 elevator-related passages including municipal notices yielded 23 correct, 2 extra and 4 missed across versions. Five other notices from Munich were developer-visible and reserved for development. [One public MVG example](https://ru.muenchen.de/pdf/2019/ru-2019-10-04.pdf#page=35) illustrates why the distinction matters. In all we collected 55 passages from 16 publishers. Twenty-five passages contained a named substitute or intermediate lift.

## Verification and limitations

Run `python -B tools/verify.py` for offline checks. The scripts rebuild local weights, verify the recorded predictions and recompute first readings without substituting later results. The latest model retains all 174 prior links on the 194 older examples. It recovered 36 of 36 on the 51 passages it could learn from in this round with no extras. Those are regression results.

The local add-ons use authored contrasts for multilingual roles, bulletin fields and additional Japanese verbs. They need no paid inference, downloads, credentials, translation API or desk decisions. The model receives the passage alone, without metadata about publishers, URLs or labels. The CLI remains opt-in. The review desk is unchanged.

We compared two AI label readings before inference, without independent human validation. We checked earlier publishers, hosts and normalized text. The collections were purposive and language coverage was disclosed before training. Some publisher pages were available only as complete entries in indexed official pages. Fifteen of the 27 Lyon entries relied on that evidence. The linked status pages may have changed since collection. [Transit input locks](../data/transit-lock.json), [bulletin locks](../data/bulletin-lock.json) and [map locks](../data/map-lock.json) preserve source and label file digests. The public records include individual URLs, passage digests, IDs, model scores and source offsets. The original passages stay local. The study commands accept `--inputs` for full replay with those captures.

The next useful evidence is a precommitted, multi-operator set of real elevator outages with explicit IDs. Preserve the controls and test each earlier correct reference for loss. Treat the first score from each new operator as permanent even when a later version fixes the wording.
