# Which lifts does a notice actually recommend?

On the [80 notices held out for the third reader](../data/passenger-eval.json), the third reader found **50 of 55** recommended lifts, added **14** extra links and matched **63 of 80** notices exactly. It met the [90% recall goal](language-plan.md) at **90.9%** and missed the **95% precision goal** at **78.1%**. Seven of the 34 notices without a named alternative triggered a suggestion. An editor needs to check both the highlighted text and the rest of the notice.

## After the third reader was scored

The revised rules recognize more warning, landmark and staff-only language. They match 80/80 of these known examples with all 55 recommendations and zero extras. The [fourth-run report](../data/language-regression.json) and `python -B tools/language_eval.py --current` protect these corrections. See the [subsequent real-notice evaluation](agency-evaluation.md) and [wording overlap analysis](whole-study.md) for evidence beyond these examples.

## What counted

Each notice contributes one link per distinct other lift explicitly offered to a passenger. Count intermediate steps and alternatives. Exclude the source lift, repeats, warnings, landmarks and routes contingent on reopening. Comparison ignores case and separators in equipment codes while preserving meaningful prefixes, suffixes and leading zeros. Evidence points to the original spelling.

* **Numeric** is the [original reader](../tools/legacy_language.py) from `a0eaed4`. It recognizes numbers following lift terms and filters some warnings. A number alone gets no credit for an `EL` identifier.
* **Literal** takes all equipment candidates recognized by that round's grammar, skipping the checks for what the rider is told to do. Changes to list punctuation and number formats can change this baseline.
* **Context** uses the same candidates. The [first rules](../tools/first_language.json) excluded common negatives, future advice and descriptions. The [second](../tools/second_language.json) added checks for crews, signs and withdrawn instructions. The [third rules](../tools/third_language.json) also look for a passenger direction, a purpose or a short sign.

## First scores on fresh records

Each round used a frozen reader. Earlier English challenges became regression cases after inspection. The rounds differ in wording and difficulty, so differences across rounds cannot measure improvement on the same unseen material.

Exact requires matching the entire set of IDs. Precision divides matched links by all suggested links. Recall divides matched links by all labeled links. False alerts count negative notices with any suggestion, once per notice. A dash means no predictions.

| Round and sample | Reader | Exact | Matched | Extra | Missed | Precision | Recall | False alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 · [English](../data/english-test.json) | Numeric | 23/48 | 19 | 12 | 25 | 61.3% | 43.2% | 9/21 |
| | Literal | 21/48 | 41 | 31 | 3 | 56.9% | 93.2% | 21/21 |
| | Context | 32/48 | 39 | 17 | 5 | 69.6% | 88.6% | 13/21 |
| 1 · [New York](../data/external-test.json) | Numeric | 24/51 | 0 | 0 | 33 | — | 0% | 0/24 |
| | Literal | 51/51 | 33 | 0 | 0 | 100% | 100% | 0/24 |
| | Context | 51/51 | 33 | 0 | 0 | 100% | 100% | 0/24 |
| 2 · [English](../data/english-final.json) | Numeric | 19/48 | 13 | 11 | 20 | 54.2% | 39.4% | 10/20 |
| | Literal | 22/48 | 32 | 25 | 1 | 56.1% | 97.0% | 19/20 |
| | Context | 35/48 | 30 | 10 | 3 | 75.0% | 90.9% | 10/20 |
| 3 · [English](../data/passenger-eval.json) | Numeric | 30/80 | 29 | 31 | 26 | 48.3% | 52.7% | 21/34 |
| | Literal | 32/80 | 53 | 51 | 2 | 51.0% | 96.4% | 33/34 |
| | Context | 63/80 | 50 | 14 | 5 | 78.1% | 90.9% | 7/34 |

### Ordinary and difficult notices

The authors put ordinary cases first and deliberately difficult cases second. These are the context reader's first scores on each half.

| Round and IDs | Exact | Matched | Extra | Missed | Precision | Recall | False alerts |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2 · fresh-001–024 | 20/24 | 19 | 2 | 2 | 90.5% | 90.5% | 2/6 |
| 2 · fresh-025–048 | 15/24 | 11 | 8 | 1 | 57.9% | 91.7% | 8/14 |
| 3 · ride-001–040 | 35/40 | 23 | 2 | 3 | 92.0% | 88.5% | 2/17 |
| 3 · ride-041–080 | 28/40 | 27 | 12 | 2 | 69.2% | 93.1% | 5/17 |

In round 1, `en-test-028` counted a direction on a sign passengers were told to ignore. In round 2, `fresh-040` counted an engineer's ride. The final round still exposed three distinct risks.

* **Missed number.** In `ride-003`, the phrase “blue elevator, number 0027” escaped detection entirely.
* **Extra stop.** In `ride-076`, the reader found both required rides but also added 9142, a landmark beside the ramp.
* **Wrong lift.** In `ride-064`, it missed the recommended EL915 and returned EL916 by a service gate. This single notice contributes both a miss and an extra.

## Limits and historical checks

Independent AI passes wrote the English challenges and labeled the New York records. No human panel, accessibility advocacy group or transit agency validated the labels. These selected cases cannot estimate operating error rates, establish simultaneous outages or certify a usable route.

Data obtained from the New York Metropolitan Transportation Authority (MTA). The locally stored **historical equipment inventory** retrieved on 28 December 2026 contains static alternative directions. It may be stale, incomplete or inaccurate. The [sampling and source terms](external-sample.md) explain the equipment screen, separate station complexes and controls. The developer knew the ID conventions. The positive sample contained no clear warnings against a named target, and literal matching tied context. This independent analysis carries no MTA endorsement and offers no travel guidance.

The third reader matched all 24 [English](../data/english-dev.json) and 18 [New York](../data/external-dev.json) development cases, both earlier 48-notice challenges and the 51 New York test records. These are now regression checks. Separately, current review decisions match all 98 archived Boston pairs across the [original 24](sources.md), [2025 sample](new-sample.md) and [2023 sample](confirm-results.md). The first 2025 run added two expired targets and the first 2023 run missed a heading-only instruction. All 20 [recorded Sprite observations](verification.md) replay offline.

## Reproduce offline

Run from the repository root with Python 3.11+ and Node.js 18+. No credentials or downloads are needed.

```sh
python -B tools/language_eval.py
python -B tools/language_eval.py --second
python -B tools/language_eval.py --third
node tools/check_lab.cjs
python -B tools/evaluate.py
python -B tools/transfer.py
python -B tools/confirm.py
python -B -m unittest tests.test_replay.ReplayTests.test_exact_record_replays_without_gateway
```

The first three commands verify sample hashes, evidence spans and exact saved reports in order — [round 1](../data/language-results.json), [round 2](../data/language-current.json) and [third reader](../data/language-passenger.json). Each report lists failed IDs and all predictions in `sets` under the sample name. To reproduce a half, select the corresponding IDs in `details` and call [`metrics(rows, "upgraded")`](../tools/language_eval.py). The Node check compares targets, purposes and spans on the 269 language records and 284 additional real notices, converting Python code points to JavaScript UTF-16 units. Agreement checks implementation consistency only.
