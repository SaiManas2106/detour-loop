# When all the suggestions miss the answer

An editor asks whether a passenger can bring a bicycle. The search results describe payment and station Wi-Fi. Picking the more relevant sentence still leaves the editor without a bicycle policy.

## Try it in under a minute

Run these commands from the repository root with Python. The [four fictional examples](../data/semantic-support-demo.json) use recorded local model scores. They need no account, download or network connection.

```sh
python -B tools/try_support.py --example bicycle --select ticket station
python -B tools/try_support.py --example rack
python -B tools/try_support.py --example card
```

1. **Look for a missing answer.** The current editor has no reason to prefer either line. The experiment asks for evidence about bicycles. Both selections stay visible.
2. **Add a source.** Keep the same question. Select a line that describes the bicycle rack. The experimental prompt disappears.
3. **Check a refusal.** The driver cannot accept cards. A negative answer is useful evidence.

This is a way to identify questions an editor may need to send to an operator. It does not measure staff time, certify the answer, write a citation or publish instructions. The [comparison](../tools/try_support.py) stays separate from the editor because of one new false prompt in the follow-up.

## What happened on new sites?

We froze a [first check](https://github.com/SaiManas2106/detour-loop/commit/f7aab6f) and [key](https://github.com/SaiManas2106/detour-loop/commit/e355cec) in separate steps. It recovered 14 missing-answer warnings but reduced precision on the 99 clear pairs from 79.7% to 78.6%. [Read the failure and the follow-up plan](subject-plan.md). The first 123 questions became development material. We froze [the next candidate](https://github.com/SaiManas2106/detour-loop/commit/2ff9a2c) and then [a second key for ten further sites](https://github.com/SaiManas2106/detour-loop/commit/3746d5c). Both trials use the same released editor as their baseline.

The follow-up selected 115 published questions from 321 eligible entries. It excluded earlier domains and 1,506 previous normalized questions. The same deterministic sampler selected 75 topic matches and 40 controls. The nearest two other answers on each page came from BM25. Labels cover the attached answer and both alternatives independently. No retuning or relabeling followed the scores.

### Where both alternatives were insufficient

For 100 questions, neither alternative answered the question by itself. Each alternative was proposed in turn, then both were selected together. We did not independently label whether two partial answers combined could be sufficient. The joint counts measure prompts only.

| Selection | Current editor | Three negative model scores alone | With subject and reply checks |
| --- | ---: | ---: | ---: |
| One at a time | 52/200 | 132/200 | **78/200** |
| Both together | 15/100 | 45/100 | **22/100** |

The 26 additional single warnings recovered 17.6% of the 148 previous misses across eight sites. There were still 122 misses. With no direct answers in this slice, precision cannot be estimated for ordinary use.

### Where a direct answer was available

93 published-answer versus nearest-alternative pairs contained one direct and one insufficient answer. We tested both selections. The denominator for recall is 93 insufficient proposals. Precision is the share of warnings on insufficient proposals. Ten pairs had two direct answers, nine had two insufficient answers and three had an uncertain judgment. All 22 stay out of this table.

| Check | Useful | False | Precision | Recall | Useful / added |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current editor | 45 | 14 | 76.3% | 48.4% | — |
| Add warnings from three negative scores | 60 | 20 | 75.0% | 64.5% | 15/21 |
| Add subject and reply checks | 51 | 15 | **77.3%** | **54.8%** | **6/7** |

No earlier warning was lost. Five of six additional useful warnings involved discounts. A question about a student discount was paired with a refusal about animals. The editor should look for a fare policy before relying on that refusal. One additional prompt was false. A [Black Cat cruise answer](https://www.blackcat.co.nz/faq/) described the itinerary through duration, location and activities without repeating the requested category. The three scores and subject check all missed that connection.

- **61 screened pairs** had 27 useful warnings before and 32 after, with 13 false prompts throughout. Fourteen were excluded.
- **32 control pairs** went from 18 to 19 useful and one to two false prompts. Eight were excluded.
- **Sensitivity to websites.** Omitting each site in turn left three to six additional useful warnings. Precision held or rose in all ten recalculations. Half the six gains came from one coach website. These are sensitivity checks on the same observations.
- **Why the 95% goal remains open.** The current editor raised 14 false prompts, nine on booking questions. Ten came from detail checks and four from recommending another line. Even 93 useful warnings with 14 false would reach only 86.9%. With 51 useful warnings the limit for 95% precision is two false. The next technical priority is distinguishing a complete booking answer from a related booking term while preserving useful warnings.

### Every individual selection, including excluded pairs

| Available passages | Insufficient, warned before → after | Direct, warned before → after | Uncertain, warned before → after |
| --- | ---: | ---: | ---: |
| Published and nearest | 51 → 59 / 112 | 21 → 22 / 115 | 1 → 1 / 3 |
| Both alternatives | 62 → 88 / 214 | 2 → 2 / 14 | 1 → 1 / 2 |
| All three | 120 → 131 / 223 | 22 → 23 / 119 | 1 → 1 / 3 |

The extra false prompt in the first and third rows is the same itinerary answer. The rows overlap. Keep the two trials, the settings, prior retrieval measurements and the lift detector separate. These are project judgments on public English FAQs, with a deliberately constructed choice of alternatives. We have no independent human labels, natural traffic estimate or way to rule out prior exposure in model pretraining.

## Reproduce the results

```sh
python -B tools/support_audit.py
python -B tools/support_eval.py
python -B tools/subject_eval.py
```

The [audit](../tools/support_audit.py) checks files and recalculates both decisions about release, per-site sensitivity and the precision ceiling. The [first](../data/support-scores.json) and [follow-up](../data/subject-scores.json) records contain scores and decisions. [Question fingerprints](../data/subject-panel.json) identify source positions and [the key](../data/subject-key.json) describes judgments. The scorer checks both source ID orders. The offline commands recount recorded results without loading models.

For fresh inference install the [two CPU scorers](semantic-review.md) and run `python -B tools/get_answer_reader.py` once for the [additional reader and attribution](support-plan.md). Weights stay outside Git. Supply `--models artifacts/semantic-models` to the examples or use `python -B tools/try_support.py --stdin --models artifacts/semantic-models` with the existing local JSON input. The output separates editor advice from the experiment and excludes the draft text. If the answer reader is unavailable, the command reports the missing comparison and exits with status 2.

The scorers accept `--online` to reconstruct the public pages or `--local artifacts` with original local page copies. Add `--models artifacts/semantic-models` to rerun inference. A changed page or unexpected redirect stops reconstruction. Both CPU reruns reproduced all decisions from local copies. The follow-up also matched all 920 local comparison outputs. A second download matched 19 pages. Fullers360 redirected to a verification page on the second check. Its original local copy remains in the test. The repository excludes raw pages and model files.

## Public sources

- South African coaches [Intercity](https://www.intercity.co.za/faq/) and [Big Sky](https://www.bigskyintercity.co.za/frequently-asked-questions/), shuttles from [Parks Canada](https://parks.canada.ca/pn-np/ab/banff/visit/parkbus/louise/faq) and [Hills Airport Shuttle](https://www.hillshuttle.com.au/faq.php).
- [Great Central Railway](https://www.gcrailway.co.uk/visit/information/) and [Oil Creek and Titusville Railroad](https://octrr.org/faq/).
- [SuperCat](https://supercat.ph/faqs-guidelines/), [Black Cat](https://www.blackcat.co.nz/faq/), [Island Direct](https://islanddirect.co.nz/faqs/) and [Fullers360](https://www.fullers.co.nz/help/faqs). The [first study manifest](../data/support-panel.json) lists the ten earlier sources.

Use these archived comparisons only to evaluate the review tool.
