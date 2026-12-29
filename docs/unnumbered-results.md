# What if the draft has every right number but the wrong directions?

An [AMT metro notice in Genoa](https://www.amt.genova.it/amt/metropolitana-interventi-ascensori-stazione-di-dinegro-2/) described one lift outage at Dinegro in April 2021. Toward Brin, passengers were directed to 4 then 2. Toward Brignole, the sequence was 4 then 3. The notice limited who could use 2 and 3 and required assistance from staff. A draft can list 2, 3 and 4 and still omit every one of those distinctions.

**Try it in Test notices → Inspect one notice with the local AI → Two directions, staff required.** In this invented example, the two directions share lift 8 and diverge to 15 and 16. The editor sees each sequence and can open the original restrictions. In the local server, enter `8,15,16` in the draft ID field. Even a matching set triggers a hold. The [follow-up](purpose-results.md) compares explicitly labeled lift sequences in Italian. An editor verifies eligibility, route safety and other wording against the source.

## A new operator exposed a complete miss

[Protocol and article labels](unnumbered-plan.md#additional-operator-after-the-first-repair) · [Frozen predictions](../data/direction-metro-first.json) · [Development retest](../data/direction-metro-retest.json)

The frozen reader emitted no recommendations on four Italian lift outage bulletins. Precision was undefined and recall was 0%. An added local rule reads Italian equipment references and separates directions and restrictions. There was no fitted weight or threshold change. Source language, grammar and retrieval can all limit transfer.

| Dinegro notices | First pass | After repair on the same text |
|---|---:|---:|
| Distinct (article, recommended lift ID) links | 0/12 | 12/12 |
| Extra links | 0 | 0 |
| First article per wording pattern | 0/6 links | 6/6 links |
| Ordered per-direction sequences including their source lines | 0/4 | 4/4 |
| Explicitly affected IDs | 0/2 | 2/2 |
| IDs with staff conditions | 0/4 | 4/4 |
| Restricted notices held even with the reader's own list | 0/2 | 2/2 |

- The [February 2021](https://www.amt.genova.it/amt/metropolitana-interventi-ascensori-stazione-di-dinegro/) and [April 2021](https://www.amt.genova.it/amt/metropolitana-interventi-ascensori-stazione-di-dinegro-2/) notices switch which lift is affected. Only the direction toward Brin changes its sequence.
- The [May 2022 closure](https://www.amt.genova.it/amt/interventi-ascensore-lato-mare-della-stazione-di-dinegro-stazione-regolarmente-aperta/) and [June follow-up](https://www.amt.genova.it/amt/ascensore-della-stazione-metro-di-dinegro-ultimati-i-lavori-limpianto-riaprira-dopo-il-collaudo-stazione-regolarmente-aperta/) repeat a list of alternatives. Completed work did not establish reopening. Count these as one wording pattern.
- A [Brignole escalator outage](https://www.amt.genova.it/amt/metropolitana-scale-mobili-stazione-metro-di-brignole/) names two lifts, both missed initially and recovered in the retest. A [pedestrian entrance closure](https://www.amt.genova.it/amt/stazione-metro-di-brignole-temporanea-chiusura-dellaccesso-da-via-canevari/) names no lift IDs. Both sit outside the primary measure.

**The 95% independent target remains open.** The [earlier multi-operator evaluation](transit-results.md) had 22 correct, two extra and zero missed, all positive examples from Lyon. Genoa adds a second operator with explicit positives and a new first-pass failure. Combining just those two historical experiments would give 22 correct, two extra and 12 missed (91.7% precision, 64.7% recall). The experiments used different frozen readers, so the pooled figures describe their history. Today's version needs a fresh test. The 12/12 retest comes from one station, two recurring patterns and labels assigned by one AI reviewer. No independently reviewed positive transfer result for this revision is available yet.

### Did the repair just learn these numbers?

In [96 controlled variations](../tools/metro_audit.py), the operator, station and destination names were replaced. All four single-digit equipment numbers were reassigned to new IDs including a leading zero and three-digit ID. Matching platform numbers changed too. All 24 permutations on each of four articles preserved the expected lift sets, order, staff requirements, affected IDs and source offsets. These are variations of the same Italian wording. The check can detect dependence on a name or number, but cannot establish performance on a new writing style.

## Separate evidence for the editor

| Source | First reading | Development retest |
|---|---|---|
| [STAR Rennes](https://www.star.fr/actualites/travaux-ascenseurs) and [SL Stockholm](https://www.trafiklab.se/api/other-apis/sl/deviations/) | 4 of 10 unnumbered instruction lines, no extra highlights | 10 of 10, no extras |
| [Ichinoya parking near Machida Station](https://www.ichinoya.jp/topics/view/771) | Both the recommended lift and the lift named in the work description were suggested | Only 1 suggested. A draft copying 2 triggers a hold |

The [locked line labels](../data/direction-lock.json) include three Rennes lift outage sections from **one indexed publication**, three Stockholm lift outages and two separate controls. The STAR site denied a direct request (HTTP 403). The STAR sections use the indexed text. Stockholm includes all four messages mentioning lifts in a 109-message [SL snapshot](https://deviations.integration.sl.se/v1/messages?future=true). The endpoint changes. All 10 target lines come from Rennes. Taking only the first passage per operator and template gives 2/5 initially and 5/5 after revision. Neither reader invented a lift ID on these eight passages. Entrances, bus numbers and telephone numbers do not qualify. The separate Japanese publisher operates a car park. None of these cases adds a numbered transit positive.

A local replay found no change to the earlier ID lists, highlights, warnings, conflicts, map or track references, locations and updates on 580 prior passages. Results also matched the earlier [six-feed and Boston draft checks](feed-results.md). The 6,122 substitutions and 1,005 correctly copied drafts are simulations with repeated language. These measurements establish decision behavior only. Time saved and operational outcomes remain unmeasured.

## Independent readers

The [six-notice volunteer exercise](https://saimanas2106.github.io/detour-loop/) uses familiar Boston texts. It measures interpretation. It cannot confirm Italian-language transfer or quantify staff time. [Reader and item digests](../data/panel-freeze.json) freeze the comparison before responses. Keep individual responses off GitHub. Verify eligibility and independent participation separately, count each person once, and compare only items with at least two agreeing readers and nobody unsure. Track all six items, disagreements and uncertainty. A page view or a browser test contributes zero human observations. No participant results are included here.

## Reproduce the checks

```sh
python -B tools/unnumbered.py
python -B tools/direction_retest.py
python -B tools/metro_audit.py
python -B tools/metro_audit.py --current
python -B tools/panel.py --check
```

These public commands score stored readings and verify the frozen form. To rerun both metro readers on source text, save the six original HTML pages in [manifest order](../data/direction-metro.json) as `amt26-0.html` through `amt26-5.html`. Use `--captures artifacts` with the first-pass command. The reader verifies each extracted article digest before inference. The current reader's full capture check also requires the earlier local-only source and feed captures. Never regenerate first predictions after a repair.
