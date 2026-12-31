# Do the browser and standalone reader agree on the same passages?

December 31, 2026 · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) · [Starting evidence](https://github.com/SaiManas2106/detour-loop/commit/9e04f09) · [Earlier operator results](operator-results.md)

## Why this check

Two candidate numbered detours surfaced again in the Western Australian [Council record, printed page 1835](https://www.parliament.wa.gov.au/Hansard/hansard.nsf/7b5c8f11c849f36648257f4c001a6c0d/4ebe23227e4729bf48257e11001a556a/%24FILE/C39%20S1%2020150319%20All.pdf#page=77), answer (d) covering the Midland example, and [page 1836](https://www.parliament.wa.gov.au/Hansard/hansard.nsf/7b5c8f11c849f36648257f4c001a6c0d/4ebe23227e4729bf48257e11001a556a/%24FILE/C39%20S1%2020150319%20All.pdf#page=78), question 2609, answer (2) covering platform 7. After joining wrapped lines and removing answer markers, two indexed extracts agreed. The direct PDF download returned HTTP 403. The overlaps with the existing text are exact and verifiable without a new PDF download.

Both digests matched the [original December 28 study](../data/operators-first.json). The network is familiar, the answers are conditional examples, and the source is parliamentary evidence. The two examples together contain ten passage and lift pairs. **All ten are excluded** from the [unseen operator score](numbered-validation.md). Their older browser results and the later [standalone replay](../data/relations/replay.json) appeared to differ. That motivated this retrospective check.

## Scope of the comparison

Use every passage in [the earlier operator retest](../data/operators-retest.json), including controls. Keep the five original groups, operator IDs, and labels. Compare the rule-based browser reference extractor with both standalone versions on identical inputs. The optional private replay must reproduce each browser match in JavaScript and Python and both standalone readings from the unchanged weights. Preserve differences. No ensembling, rule changes or changes to the demo decisions.

Count exact passenger sets, correct, extra and missed links per method. Count the number of passages where the browser and frozen standalone lists differ. Show every difference, including false positives on controls. Also count any shared errors. Agreement cannot establish that the answer is right.

For the two rediscovered examples only, separately check whether each of four paths has all its component IDs in the set and whether an ordinary-path lift is included in the alternatives. [Path labels](../data/relations/interchange-labels.json) were prepared with AI assistance after inspecting the English paragraphs. Keep a shared final lift once per passage for scoring. Full component coverage cannot establish route order or accessibility.

These are known development results and the two discrepancies were inspected during discovery. This check is for consistency across tools. It has no role in selecting, tuning or certifying the reader.
