# Can an editor find a better source before citing the wrong one?

[Check whether a passage applies to this particular trip](trip-conditions.md). The optional follow-up checks time, direction, service and access while keeping the original results below reproducible.

**A rider asks for the step-free way out to Juniper Street during the day.** Word search shows a van that runs in the evening and a lift reserved for staff. Two local models point to another sentence. It gives the public exit through the bakery courtyard and names elevator **67B**. Going into the station takes a different lift. The editor can inspect the extra line without losing the two originals.

Try this fictional decision from the repository root with Python 3.11 or later. These commands use saved scores and require no account or model download.

```sh
python -B tools/review_question.py --case L01
python -B tools/review_question.py --case L02
python -B tools/review_question.py --case S01
python -B tools/review_question.py --case S02
```

On the inbound question L02, the first two results still miss 67A and the models abstain. On S01 and S02, the question changes from 13:45 to 14:15. Both instructions stay visible. A human must apply the 14:00 cutoff. A source comparison cannot certify the right trip.

## What changes in the editor?

[Open the citation desk](../tools/citation_desk.py) with `python -B tools/citation_desk.py --semantic`. Enter `pierQ01`, try citing `pier02`, then type `edit` to reconsider and inspect `pier04`. Type `pier04` to save just that ID locally or press Enter at the line prompt to leave citations alone. Type `quit` to close. The practice book stays in `.state`.

- Pinecone supplies the original search results from the [recorded Sprite run](citations.md). The editor still controls every citation. The saved source version is checked again after the editor responds.
- [Existing rules](evidence-check.md) check for missing details and can bring additional lines into view. The optional [second opinion](../semantic_review.py) compares the whole question against each active line. The selected lines and detail warnings always stay. Withdraw a line and it stops being a candidate.
- [QNLI-ELECTRA](https://huggingface.co/cross-encoder/qnli-electra-base) and [MS MARCO MiniLM](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) must both prefer a different passage to the strongest visible score for each model. At least one score must cross zero with a margin of three raw units or more. At most one extra line is offered. Scores are uncalibrated. A stronger passage can still be wrong.
- The desk can replay saved scores only for the exact practice question and unmodified active lines. On missing files or model errors it keeps manual review and the old checks. The browser demo and earlier private Sprite results remain unchanged. The new comparison runs locally.

## Test 1 · New questions and operators

We [froze the decision rule](https://github.com/SaiManas2106/detour-loop/commit/f4a068f174bd55d07490a8ae32da85e68337b21e) before choosing sites. We then [fixed the 60 inputs and judgments](https://github.com/SaiManas2106/detour-loop/commit/71f85162e051a43f80192bc9d5b3eb8cdcb6593c) before either model scored them. The 15 questions per operator passed a normalized duplicate check against 637 earlier records. Each was compared with all 15 answers on its page. Only the question and one passage at a time went to the models. [Selection details and exclusions](semantic-sources.md) · [Test plan](semantic-plan.md) · [900 score pairs](../data/semantic-scores.json)

**How much does an editor have to read?** Each row counts the publisher's paired answer appearing anywhere among the displayed passages. All 60 questions remain in the denominator, even when their answers are incomplete.

| Method | Published answers shown | Passages shown |
|---|---:|---:|
| First two by BM25 word search | 40/60 | 120 |
| Same two plus previous detail rules | 41/60 | 121 |
| Those results plus the next lexical passage on the six triggered questions | 42/60 | 127 |
| Those results plus the local comparison | **44/60** | **127** |
| Always show three by BM25 | 44/60 | 180 |

The comparison retained all 41 prior hits. **Three of its six extra suggestions recovered the published answer.** It matched the count of always reading three with 53 fewer passages. Each method found three answers the other missed. Passage counts measure reading opportunities. We did not measure time saved, staff costs or passenger outcomes.

The preplanned comparison isolating the new rule starts with just two lexical results. Adding six semantic suggestions found 43/60, versus 41/60 when spending those same six slots on the next lexical results. The 42/60 equal-cost comparison in the table also includes the old detail expansion. These are local comparisons, separate from the Pinecone test.

**Can the editor distinguish two similar sources?** Pair the publisher's answer with the highest-ranked other answer under BM25. An abstention leaves the decision to the editor. For example, on a question about terminal arrival without a car, the comparison surfaced the fourth-ranked passage about arriving before departure. On a question about changing trains it offered a payment passage instead.

| Source | Published preferred | Other preferred | Abstained | Published visible before → after detail rules plus comparison¹ |
|---|---:|---:|---:|---:|
| [Leduc Transit](https://www.leduc.ca/residents/leduc-transit/transit-faq) | 8 | 0 | 7 | 9 → 10 |
| [CTrail eTix](https://etix-faqs.ctrail.com/) | 6 | 0 | 9 | 9 → 9 |
| [Steamship Authority](https://www.steamshipauthority.com/about/faqs) | 7 | 0 | 8 | 12 → 13 |
| [Black Ball Ferry Line](https://www.cohoferry.com/faqs) | 5 | 1 | 9 | 11 → 12 |
| **Total** | **26** | **1** | **33** | **41 → 44** |

¹ Both columns in the last comparison include the earlier detail rules. Its baseline differs from bare word search. The other three columns refer to the two-passage comparison only.

Each single model ranked the published answer higher on 49/60 and the competitor on 11/60. They disagreed on 20/60. Requiring agreement and a margin reduces decisions. The competitor preferred on Black Ball question 14 described vehicles, while the paired answer referred readers elsewhere. Neither settled the original question.

### What the warning numbers mean

Before scoring, AI-assisted builder review identified **52** direct answers paired with incomplete alternatives. Four other pairs had neither answer direct, two had both direct and two had an unclear competitor. All eight remain in the table above. [Read the pre-scoring labels](../data/semantic-labels.json).

For each clear pair, first propose the incomplete passage, then reverse the test and propose the direct one. The earlier rule checks the proposed passage alone. A comparison prompt means the other passage won. A combined prompt counts either reason, once. This diagnostic separates a challenge from an actual editorial decision.

| Signal | Incomplete proposals challenged | Unnecessary challenges on direct answers | Correct share of challenges |
|---|---:|---:|---:|
| Detail warning alone | 7/52 | 4/52 | 7/11 |
| Two-model preference alone | 23/52 | 0/52 | 23/23 |
| Either reason | 28/52 | 4/52 | **28/32 (87.5%)** |

The comparison added 21 correct challenges and no new false ones here. It abstained on 29 of the 52 clear pairs. The four previous false alarms remain. **This does not validate 95% precision.** The 23 decisive comparisons cover only 44% of the clear pairs. The source set is small, clustered and English-only. Its artificial balance affects precision. No independent editors adjudicated the labels. Public questions could have appeared in pretraining. This task does not measure lift-ID detection, route validity or production performance.

## Test 2 · Eighteen new fictional questions

After scoring the public panel we [froze new wording, drafts and answers](https://github.com/SaiManas2106/detour-loop/commit/97cacccc4388978b70141f75f5ae1b76fed44f66). Three fictional stations exercise direction, time, access, multi-line answers and absent facts. The comparison and both models stayed fixed. These authored cases are a separate stress test. [Protocol](semantic-scenarios.md) · [Questions](../data/semantic-scenarios.json) · [Scores](../data/semantic-scenario-scores.json)

- The previous workflow exposed every required line for 7/12 answerable questions across 38 passages on all 18 cases. The new workflow reached 8/12 with 39 passages. A lexical control given that extra slot also reached 8/12.
- In the seven single-answer comparisons the better source won three times. Four were undecided, including both sides of the time cutoff.
- The old rules flagged 3/6 missing answers. The comparison added no hints to those six. On L05 the old rule still brought up a daytime college fare for a question about an evening van. The next validation priority is whether the evidence applies to the specific service and time.

## Regression and development checks

[Practice audit](../tools/semantic_practice.py) · [Question and line fingerprints with saved scores](../data/semantic-practice.json) · [Earlier FAQ scores](../data/semantic-development.json)

For the 145 familiar questions, all original warnings, selections and detail expansions survived. In both the first two Pinecone meaning results with detail checks (91/92 complete) and the hybrid desk with ties and detail checks (83/92), the new check made no initial additions. The 45 old missing-detail prompts stayed in both views. These results establish retention for these inputs only.

We also tried every single-line choice a practice editor could make. The 1,704 choices repeat the same questions and are a diagnostic, never independent users. After existing detail expansions, the comparison left 197 complete choices alone. For 883 incomplete choices on answerable questions, it made 265 suggestions. Of these, 257 supplied a required line and 198 completed the evidence. A useful suggestion occurred on 35 different questions. On 624 choices where the draft had no answer, it still suggested 105 alternatives. An existing missing-detail warning remained on 81 of those 105. Editors must verify every claim even when a model prefers one passage.

The earlier 315 public FAQ questions were used during development. For that experiment the alternative was the next answer in the full page order, wrapping at the end of each site. This differs from the earlier split-panel FAQ test. The two-model rule favored 202 originals, zero alternatives and abstained on 113. That experiment informed the margin, so it is excluded from both new tests.

## Reproduce or try your own question

The first two commands only read local records. The third explicitly requests the four public FAQ pages and checks the text fingerprints, ordering and selected competitors. If a site changes, the original scores remain available. No third-party FAQ text is required in the repository.

```sh
python -B tools/semantic_audit.py --cases
python -B tools/semantic_practice.py
python -B tools/semantic_eval.py --online
```

For fresh inference, use a separate Python 3.12 environment on a compatible CPU. The opt-in installer downloads approximately 194 MiB of [pinned model files](../semantic_models.py) once and checks their hashes. The local comparison itself needs no network. The last command also fetches the four FAQ sites for verification.

```sh
python -m pip install --only-binary=:all: -r requirements-semantic.txt
python -B tools/get_semantic_models.py
python -B tools/semantic_audit.py --models artifacts/semantic-models
python -B tools/semantic_practice.py --models artifacts/semantic-models
python -B tools/semantic_eval.py --online --models artifacts/semantic-models
```

Run `python -B tools/review_question.py --stdin --models artifacts/semantic-models` with a single JSON object on standard input. Supply up to 32 current lines from one draft and optional `selected` IDs. Without IDs, the first two lexical results are used. The output contains line IDs and review status. It never writes to the citation book. Use opaque IDs and avoid personal information.

```json
{"question":"Where can I borrow a push chair?","lines":{"A":"The waiting room is open.","B":"Borrow a push chair at the pink kiosk."},"selected":["A"]}
```

For the local practice editor, `python -B tools/citation_desk.py --models artifacts/semantic-models` recomputes comparison scores while keeping Pinecone on recorded search results. The default editor remains available without the optional models.
