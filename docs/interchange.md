# Two passages where the readers disagree

A lift can be the **ordinary route** in one explanation and the **backup** in another. In the first Perth example, the reader must leave out lift 3-13 when that lift fails. In the second, it is one of the alternatives.

[Comparison plan](interchange-plan.md) · [Earlier browser retest](operator-results.md) · [Frozen reader](numbered-validation.md)

## Which result belongs to which tool?

We compared the browser’s local reference rules with the baseline and frozen standalone readers on exactly the same 24 previously studied passages. They agreed on the recommended lifts in all 22 Atlanta and London passages, which together had only four labeled passenger links. Both Perth paragraphs produced differences.

| Method | Exact passages | Correct IDs | Extra | Missed |
|---|---:|---:|---:|---:|
| Browser reference rules | 24/24 | 14 | 0 | 0 |
| Baseline standalone | 22/24 | 13 | 2 | 1 |
| Frozen standalone | 22/24 | 13 | 2 | 1 |

The browser and frozen reader shared no missed or extra links on this set. Neither standalone version gained or lost a correct link relative to the other. The source labels were prepared with AI assistance. This is a retrospective check of development examples. These counts cannot establish accuracy on new networks.

## What an editor would need to check

| Paragraph | Ordinary lift in the contingency | Two paths in the source | Difference |
|---|---|---|---|
| [Midland example, p. 1835](https://www.parliament.wa.gov.au/Hansard/hansard.nsf/7b5c8f11c849f36648257f4c001a6c0d/4ebe23227e4729bf48257e11001a556a/%24FILE/C39%20S1%2020150319%20All.pdf#page=77) | 3-13 | 1-13 → 2 → 4-13 or 2-13 → 6 → 4-13 | Both standalone lists included 3-13 and omitted 6. |
| [Platform 7 example, p. 1836](https://www.parliament.wa.gov.au/Hansard/hansard.nsf/7b5c8f11c849f36648257f4c001a6c0d/4ebe23227e4729bf48257e11001a556a/%24FILE/C39%20S1%2020150319%20All.pdf#page=78) | 2-13 | 1-13 → 2 → 6 or 3-13 → 4-13 → 6 | Both standalone lists included 2-13. |

All components were present for four of four paths in the browser list and three of four in each standalone list. Even a complete set of numbers can mix two paths. Before reusing a direction, an editor needs the condition, sequence and destination in the original text. These historical examples describe hypothetical failures in 2015. They are unsuitable for travel advice.

## Why these ten links stay out of the target

The new archive links differ from the original URLs. The full English passages, with paragraph breaks joined, matched the digests of 2607d and 2609b from [the first study](../data/operators-first.json). The two entries also matched earlier passages and number-masked patterns in the local archive of 2,982 distinct texts. All ten links remain excluded. Reusing an old passage from a different URL would inflate the amount of independent evidence.

Run `python -B tools/interchange.py` to join the [browser results](../data/operators-retest.json), [paired readings](../data/relations/replay.json) and [paths](../data/relations/interchange-labels.json) by digest. With the original local inputs and Node.js, add `--inputs` to recheck JavaScript and Python span parity and both standalone predictions. This comparison changes no model or editorial decision.
