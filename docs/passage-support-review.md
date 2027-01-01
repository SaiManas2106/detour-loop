# What happens when the answer disappears?

A passenger wants to book wheelchair assistance. A draft gives the platform number and the location of the entrance. Neither answers the booking question. The experimental reader can now ask for missing evidence, suggest a line to inspect or leave the decision open.

**Release decision** Keep the new reader in the local comparison. On 112 new questions it prevented four unsupported suggestions and introduced three. Both the full rule and the more conservative alternative missed the [predeclared release criteria](passage-support-plan.md). The default editor, its coverage warnings, citations and saved selections are unchanged.

## Try a withdrawal

```sh
python tools/check_evidence.py --example assist
python tools/check_evidence.py --example assist --omit-answer
python tools/check_evidence.py --example bike --omit-answer
```

The first command finds a line explaining how to book. The second removes it in memory. The reader asks for operator confirmation. In the third case it abstains. Those are different outcomes. A quiet draft can still be missing an answer. These [fictional examples](../data/semantic-absence-demo.json) use recorded CPU scores.

For private drafts, use [local JSON input](semantic-review.md) and the existing `qnli`, `mini` and [`answer`](../answerability.py) models. Supply non-sensitive line IDs. Output omits the raw question and text. This command makes no network requests.

```sh
python tools/check_evidence.py --stdin --models artifacts/semantic-models
python tools/check_evidence.py --stdin --models artifacts/semantic-models --withdraw booking
```

The preview requires the ID of an unselected passage and at least two other lines. It recomputes from the remaining lines, reports the original selection review, and flags a suggestion that surfaced only after the withdrawal. It cannot change the saved draft. A missing reader produces an unavailable status and leaves the original review visible.

## Held-out evidence

[Model and plan before sourcing](https://github.com/SaiManas2106/detour-loop/commit/05d4c81) · [Sources and judgments before inference](https://github.com/SaiManas2106/detour-loop/commit/72d9df0) · [Scorer](../tools/absence_eval.py) · [Recorded decisions](../data/absence-scores.json)

The [new model](../passage_support.py) estimates the support for each individual passage. It uses three existing CPU scores, with no operator or question identifiers. A four-coefficient logistic regression was fitted on 2,771 earlier passage judgments from 1,136 questions. The 18 sites in the preceding two studies informed the rule for retaining, withholding or adding a suggestion. The three underlying models remain frozen. No fitting or threshold changes followed the new collection.

We selected 112 questions from 259 usable entries on [12 new English-language transport sites](../data/absence-sources.json). We excluded 2,004 earlier normalized questions and shared four-word sequences against 1,350 earlier questions available as text and the other selected questions. This checks project overlap. It cannot rule out every paraphrase or prior model exposure.

The [project key](../data/absence-key.json) labels 121 sufficient, 206 insufficient and nine uncertain passages. Seven answers were indirect. The labels lack independent human review. Two alternatives per question came from the same site by keyword ranking. Removing an answer simulates an incomplete draft. The questions and passages are real, and the removals are controlled tests. No rider or staff outcomes are inferred.

### When neither alternative answered

After removing the published answer, 95 questions had two insufficient passages. The earlier reader suggested a passage on **32/95**. The candidate suggested one on **31/95**, asked for confirmation on **19/95** and abstained on **45/95**. All 19 requests in this setting were justified. Detection recall was **20%**. The conservative version that only intervenes on explicit requests left all 32 unsupported suggestions in place.

- Two newly withheld suggestions were on [Durham Region Transit](https://www.durhamregiontransit.com/travelling-with-us/on-demand-frequently-asked-questions/) questions about correcting a location and bringing items. Two were on [Potomac Eagle](https://potomaceagle.com/faqs/) questions about seat selection and onboard restrictions.
- Three inappropriate new suggestions concerned concert admission at [Red Rocks Shuttle](https://redrocksshuttle.com/faq), a specific destination at [Shuttle Bus](https://shuttlebus.co.nz/faq/), and advance warning for oversized luggage at [Minibus Express](https://www.minibus.co.nz/faq/). The stronger combined ranking found plausible alternatives that did not resolve the actual question.
- Removing one site at a time changed the net reduction from one extra unsupported suggestion to two prevented. The small overall gain is sensitive to which sites were included.

### How much useful evidence survived?

Suggestion precision is the sufficient share of all suggestions, counting uncertain ones against the target. Recall is the share of answerable questions where the suggested line was sufficient. The same questions recur in each row. Each row has its own denominator.

| Passages shown | Earlier precision | Candidate precision | Earlier recall | Candidate recall | Gained / lost |
|---|---:|---:|---:|---:|---:|
| Published answer and nearest rival | 77/82 (93.9%) | 79/83 (95.2%) | 77/103 (74.8%) | 79/103 (76.7%) | 3 / 1 |
| Published answer and both rivals | 65/71 (91.5%) | 69/74 (93.2%) | 65/103 (63.1%) | 69/103 (67.0%) | 5 / 1 |
| Only the two rivals | 9/42 (21.4%) | 9/42 (21.4%) | 9/16 (56.25%) | 9/16 (56.25%) | 0 / 0 |

One useful answer about [Peak Rail ticket privileges](https://www.peakrail.co.uk/steam-trains-peak-district-plan-your-visit/faqs-2/) was lost in both settings that included it. On the first row the new rule found a future booking answer and a weather answer, among others. Leaving out one site at a time moved the first row’s precision between 94.6% and 97.3%. Neither reader located more than three of the seven indirect answers with all three passages present.

**Equal-size stress test.** Using both two-passage presentations gives 224 decisions on 112 questions. Suggestion precision rose from 86/124 (69.4%) to 88/125 (70.4%). Recall rose from 86/119 (72.3%) to 88/119 (73.9%). The candidate made 20 justified requests out of 22 (90.9%) and caught 20 of 98 missing answers (20.4%). It overlooked an address at [Lehigh Gorge](https://www.lgsry.com/faqs/) and a waitlist instruction at [Gettysburg Railway](https://gettysburgrailway.com/faq/). In the three-passage setting only one of three requests was justified. The prevalence of missing answers in these simulations is controlled.

**Existing editorial prompts.** Of the 112 original pairs, 92 had exactly one sufficient and one insufficient passage. The unchanged `--coverage` editor caught 51 gaps and generated eight false prompts. Its own precision was 51/59 (86.4%) and recall was 51/92 (55.4%). A suggestion from the comparison never removes one of those prompts.

### What changes after a withdrawal?

We added a review cue after seeing the results, without changing the model or the scoring rule. Of 42 suggestions in the alternatives-only setting, 38 had not been suggested on the three-passage draft. Of those 38, 31 were insufficient and seven were useful. The preview flags the change in rank and leaves the evidence visible. This retrospective diagnostic needs a new sample. It has no credit in the results above.

## Verify locally

```sh
python tools/fit_passages.py
python tools/absence_audit.py
python tools/absence_eval.py
```

These commands refit the four coefficients from [numeric features](../data/support-fit.json), recount the frozen decisions, and print results with each site omitted. No model downloads are required. Each score record contains the earlier and candidate positions (zero-based or null), candidate status and reason. The pair also records both prior warnings. The key uses one-based positions.

- Add `--online` to the evaluation command to reconstruct the selected material from public sites and verify both orders against the saved scores. Changes in source text stop verification. Add `--models artifacts/semantic-models` to rerun inference.
- Use `--local artifacts` on the evaluation and audit commands with matching `faq93-SITE.html` copies and the [earlier archives](pointer-review.md#reproduce). The full audit checks all 112 withdrawal previews and 784 prior editorial decisions.
- To reconstruct the fit inputs from the archived development questions, run `python tools/fit_passages.py --local artifacts --models artifacts/semantic-models`. Raw pages, private user text and model files are excluded from Git.
