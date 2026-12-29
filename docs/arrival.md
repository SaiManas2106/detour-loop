# Which lift belongs to which starting point?

**A draft can preserve every lift number and still send both riders the wrong way.** In the fictional example below, someone walking from the tram stop would be sent to the lift intended for someone arriving by car. The editor can see the exact pair that changed, restore it, then verify the source.

![The source assigns lift 08 to the tram stop and 21 to the car park. The draft reverses both.](arrival.png)

[Phone view](arrival-mobile.png) · [Plan](arrival-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/14c33fb) · [Registered labels](https://github.com/SaiManas2106/detour-loop/commit/a89e2fb) · [First readings](../data/assistance-arrival-results.json) · [Sources](arrival-followup.md)

## Try the editorial decision

Run `python -B tools/replay.py`, open `artifacts/Detour-Loop.html` and choose **Quick tour → Check two starting points**. The example uses saved results from the local reader. It is separate from the [recorded Sprite run](verification.md).

1. Choose **Swap lifts**. Matching numbers alone would miss both changed assignments.
2. Choose **Remove labels**. The draft still names both lifts, but a reader cannot tell which one to take.
3. Choose **Reorder lines**. The same assignments survive in the opposite order. An editor can move on to checking other details.
4. Choose **Restore wording**. The example restores the original text. The hold remains in place. Nothing is published or changed on the desk.
5. Expand **What did it catch and where can it fail?** to see a paragraph the reader cannot reliably assign. The desk highlights possible starting points for manual review.

For your own text, run `python app.py` and use **Test notices → Inspect one notice with the local AI**. The offline file replays examples only. Neither mode checks the live condition of an elevator.

## What the extra comparison buys

The earlier reader could detect a swap by position. Its uncertainty about reordering and omitted labels gave the editor the same message in two cases requiring different actions. The new comparison uses explicit headings and printed lift IDs. It pairs each starting point across the two texts before comparing its lifts. A repeated heading or an unmatched new heading requires manual review. Other warnings keep their priority.

| Edit | Compare only the set of numbers | Previous comparison | Starting-point comparison |
|---|---|---|---|
| Swap the lift IDs | Identical | 18 changed | 18 reassigned |
| Remove both labels | Identical | 18 uncertain | 18 missing |
| Move whole lines | Identical | 18 uncertain | 18 assignments preserved |
| Keep the text | Identical | 18 matched | 18 assignments preserved |

**36 previously inconclusive comparisons now explain the difference.** All 72 still require an editor. The [exercise](../tools/arrival_cases.py) uses six invented patterns, three number pairs and four edits. The [results](../data/arrival-edits.json) test the explanation and each displayed assignment. They do not measure error rates in service, review time or prevented incidents. The [existing workflow study](impact.md) separately measures which sentences reached the shortlist.

## What happened on real text

We froze the reader and then registered 16 passages, including ten from new publishers. We retained earlier operators and related material as separate controls. The original and revised versions made **identical predictions on every scored field** in this batch.

| Evaluation | Passenger IDs correct / extra / missed | Exact positive lists | Conditions found | Closure warnings |
|---|---|---|---|---|
| 25 earlier passages, before | 16 / 2 / 4 | 11 of 13 | 0 of 8 | 3 of 5 |
| Same 25 after development | 20 / 0 / 0 | 13 of 13 | 8 of 8 | 5 of 5 |
| Ten new publishers, both readers | 6 / 0 / 1 | 5 of 6 | 0 of 5 | 0 of 2 |
| Six prior or related sources, both readers | 5 / 1 / 2 | 4 of 5 | 1 of 2 | 0 of 1 |

**One of six new passages with passenger IDs matched every scored field.** All seven intended IDs came from visitor directions. Four of the six positive passages used lift 4. Six correct suggestions give 100% observed precision and 6/7 gives 85.7% recall under the registered interpretation. Neither version recovered the lift in the [Princeton directions](https://princetoncomputerarch.github.io/). Both missed two location descriptions. The six successful suggestions are too few and too clustered to demonstrate 95% precision on unfamiliar operators.

- [Hammond-Henry Hospital](https://www.hammondhenry.com/clinics/outreach-clinic) gave directions from different entrances. Both readers found 1 and 2. Neither verified the entrance assignments. We counted lift 1 because the instruction continues with an exit from the elevator. If 1 is only a landmark, five of six suggestions are correct and one intended ID is missed. Omitting that publisher gives four correct, no extras and one miss.
- [Walker Art Center](https://www.walkerart.org/visit/accessibility/) described two ways to the theater, both using lift 2. The readers recovered the number and missed the approach information.
- [Osaka Monorail](https://www.osaka-monorail.co.jp/info/detail/573) was the new transit operator. Its amended notice includes two different periods of work and later restoration statements. Neither version captured the two closure warnings or either restoration. The notice describes a nearby alternative without a unit number. **There were zero new transit operators with a numbered replacement to score.**
- The [Ōtsu notice](../data/map-results.json) belonged to a previous issuer. Both versions found replacement 4 and missed the warning for 5. The Uijeongbu loading guide produced an incorrect passenger suggestion. Both readers missed the two conditional lift IDs in the Perth residential guidance.

The [manual prompt](../entry_review.py) was added **after** the first readings. It highlights distinct English entry phrases when the reader cannot pair them. Retesting the ten new-publisher passages displayed it on the hospital and theater directions. It does not assign an ID, repair the five missed conditions, or change any saved score. It can miss implicit approaches and highlight an unrelated landmark. Use an editor to decide which instructions apply.

## How to verify

```sh
python -B tools/arrival_edits.py
python -B tools/arrival_check.py
python -B tools/arrival_check.py --fresh
```

The first command recomputes all 72 comparisons. The next two verify the [development results](../data/assistance-arrival-retest.json), prior controls, publisher separation and the first readings from stored predictions. The last command also reports sensitivity to the hospital interpretation. Labels were set with AI assistance, without an independent reviewer.

The private replay compared 980 earlier texts from 112 files, excluding the 25 development passages. Twelve acquired context or an ambiguity flag. None lost an earlier recommendation or warning. Both versions retained 188 correct Boston links and 132 warnings. The private checks used `--captures artifacts --history artifacts` on development material and `--fresh --captures artifacts` on the new passages. Original passages are excluded from the public package. No classifier weights or thresholds changed.
