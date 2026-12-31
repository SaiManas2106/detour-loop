# Does the evidence apply to this trip?

**Same dock, same destination, thirty minutes apart.** At 13:45 an editor should inspect the instruction for W2. At 14:15 the draft points to W9. Word search had already found both lines. The optional condition check shows which one matches the requested time and keeps both visible.

### Try it offline

From the repository root with Python 3.11 or later, run these two fictional examples. Both work without downloads or an account.

```sh
python -B tools/review_question.py --case S01 --conditions
python -B tools/review_question.py --case S02 --conditions
```

Try `--case L02` for the entrance from Juniper Street. The first two results include an exit using 67B. The comparison finds the entrance using 67A. Try `--case L05` to see why the daytime minibus fare cannot settle the price of an evening van.

For an interactive review, run `python -B tools/citation_desk.py --shift orchard --conditions`. Open `N14` and try citing `orchard01`. The rider wants to leave without using a lift. The selected line gives the opposite direction and uses a lift. Type `edit` to reconsider and inspect `orchard02`. Press Enter at the line prompt to leave the citation unchanged. Try `N18` with `orchard01`. The desk still requires verification of a missing deposit policy. Type `quit` to close. Practice records are local.

The mode is **opt-in**. It works with recorded Pinecone results or the [two installed CPU models](semantic-review.md#reproduce-or-try-your-own-question). Add `--conditions` to the existing `--stdin --models artifacts/semantic-models` command to check unpublished text locally. No new Sprite run or cloud inference was involved. The hosted Boston walkthrough is unchanged.

## How the check works

The [condition interpreter](../evidence_scope.py) compares explicit details in short English instructions. It can flag different clock windows, overnight service days, entrance versus exit, origin versus destination, direction of travel, route and lift numbers, vehicle types, restricted equipment and access credentials. Unknown or compound instructions often need manual review. The [name guard](../condition_review.py) treats ambiguous company and place words cautiously.

The original lines, detail expansions and missing-fact guards remain visible. If the draft is missing a required detail, a related model result stays visible as context without a separate prompt to cite it. When one source matches a disputed condition, the editor can inspect it. A match cannot establish that the draft is complete or that equipment is working. The editor decides which IDs to save. A withdrawal still invalidates stale saves.

## What changed on new questions?

**The 95% target was met only on the authored condition test.** On the latest public sample, the optional mode produced exactly the same warnings as the previous workflow. It missed 25 of 42 incomplete proposals.

Propose each passage in turn. A correct warning challenges the incomplete answer. A false warning challenges the direct answer. Precision counts correct warnings among all warnings. Recall counts incomplete proposals challenged. An abstention on an incomplete answer counts as a miss. We checked individual reversals as well as totals.

| Panel | Clear pairs | True warnings, before → after | False warnings, before → after | Precision, before → after | Recall, before → after | True warnings lost |
|---|---:|---:|---:|---:|---:|---:|
| [First public sample](condition-sources.md), initial rule | 50 of 60 | 27 → 27 | 4 → 7 | 87.1% → 79.4% | 54.0% → 54.0% | 1 |
| [New fictional cases](../data/condition-cases.json), initial rule | 48 of 48 | 18 → 40 | 2 → 1 | 90.0% → **97.6%** | 37.5% → **83.3%** | 0 |
| [Fresh public follow-up](condition-retest-sources.md), revised rule | 42 of 60 | 17 → 17 | 3 → 3 | 85.0% → **85.0%** | 40.5% → **40.5%** | 0 |

**Why the first revision failed.** In Akron it read the operator name METRO as a rail mode. It gained one true warning and lost another, which the unchanged recall total concealed. All three new false warnings came from this mistake. We kept [that result](../data/condition-scores.json) and froze a [separate follow-up](condition-followup.md). Rechecking the original public sample with the name guard restored the baseline. This repeat is development evidence.

**What persisted on new operators.** All three false warnings on [the follow-up](../data/condition-retest-scores.json) were already present in the original workflow. They came from The CAT questions 2–4. A list of booking requirements did not match the booking-policy rule. The rental vehicle question triggered checks for notice, booking and rental availability. An explanation of why two fares were equal triggered a request for a price. The next independent test should distinguish reasons, requirements and amounts, and measure whether the system recognizes a direct answer without a price or deadline. These examples are now known.

| Public source | Clear pairs | Correct warnings | False warnings |
|---|---:|---:|---:|
| [CATA](https://www.cata.org/rider-tools/rider-guide/faqs) | 10 | 5 | 0 |
| [Manche Îles Express](https://www.manche-iles.com/en/faq/) | 12 | 4 | 0 |
| [Bay Ferries, The CAT](https://www.ferries.ca/thecat/faq) | 13 | 5 | 3 |
| [Dublin Coach](https://www.dublincoach.ie/help-faq) | 7 | 3 | 0 |

| Fictional condition | Correct warnings, before → after | False warnings, before → after |
|---|---:|---:|
| Time | 3 → 11 of 12 | 1 → 1 |
| Direction | 2 → 10 of 12 | 1 → 0 |
| Service | 6 → 10 of 12 | 0 → 0 |
| Access | 7 → 9 of 12 | 0 → 0 |

The 48 fictional questions share 24 source pairs. Reversing the intended answer tests sensitivity to wording. The revised rule reproduced all the original fictional decisions, but only the first test was fresh. The public samples cover wider topics and include very few explicit conditional contrasts. The question and answer labels are AI-assisted builder judgments. These small clustered, artificially balanced tests do not establish population precision, lift-ID recognition accuracy, staff time saved or rider outcomes. Public material may have appeared in pretraining.

## Does it reduce interruptions without removing evidence?

We replayed every possible single-line selection on 145 earlier practice questions. Each selection is a simulation. The same question can appear many times. This is a separate development diagnostic.

- For the **624 selections with no answer anywhere in the draft**, alternative-line suggestions fell from 105 to 3. The other 102 previously suggested passages remained visible as context. The new mode also showed 25 condition warnings. Counting actual extra requests to reconsider before saving, including those driven by conflicts, the count fell from **105 to 10**. The pre-existing missing-detail confirmation still applies separately.
- For 883 incomplete selections on answerable questions, useful extra suggestions increased from 257 to 263. All 257 previous useful suggestions were retained. Complete evidence rose from 198 to 204. None of the 197 already complete selections prompted reconsideration.
- The initial Pinecone meaning results plus existing detail rules stayed at 91/92 complete, and the hybrid desk stayed at 83/92. Both retained their 45 earlier missing-detail warnings. All prior evidence remained visible.
- On the 18 earlier station exercises, complete support increased from 8 to 9 of 12 answerable questions at a cost of one additional line across the set. These familiar questions helped develop the rules.

## Check the records

[Original protocol](condition-plan.md) · [First inputs frozen](https://github.com/SaiManas2106/detour-loop/commit/325148cf07989c0492c35026d85f88a48a319d81) · [Revised rule frozen](https://github.com/SaiManas2106/detour-loop/commit/514a69656815f7f1b003fe36911948f87abd4ec7) · [Follow-up inputs frozen](https://github.com/SaiManas2106/detour-loop/commit/595400541bc496b0ed13cdca3580244ac34a37f2)

```sh
python -B tools/condition_audit.py
python -B tools/condition_eval.py
python -B tools/condition_retest.py
```

The first command verifies the saved records, replays the fictional cases and checks all 1,704 earlier single-line selections. The next two recount the published outcomes and list missed or falsely challenged case numbers. Each saved row holds two score pairs and two pairs of Boolean decisions. The first row of decisions uses the first answer as the proposal. Each decision pair gives the baseline followed by that trial’s condition rule.

To re-fetch the public sources and recompute decisions from the saved model scores, append `--online` to either evaluation command. Add `--models artifacts/semantic-models` to rerun inference after the [optional installation](semantic-review.md#reproduce-or-try-your-own-question). The scripts reject source drift and preserve the original records. No copies of the operator answers or private text are required in Git.
