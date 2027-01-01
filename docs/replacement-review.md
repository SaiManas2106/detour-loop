# When a source disappears, does the replacement answer the question?

After the editor removes a line about toilets, the best remaining search result describes a wheelchair bay. The new safeguard asks for evidence. In another case the only clue that commentary exists is a list of recorded languages. The safeguard keeps that useful indirect answer. But when asked **which** languages, the reader still accepts a count without the names. These are three recorded cases from [Glasgow](https://citysightseeingglasgow.co.uk/answering-your-frequently-asked-questions-faqs-about-our-glasgow-hop-on-hop-off-bus-tour/).

```sh
python -B tools/replacement_audit.py --example
```

**Decision.** Keep both comparisons optional. The withdrawal check preserved all earlier successes in its new test and made five useful requests for evidence. It fell short of the 95% precision goal. Results measure the experimental question reader on English FAQ passages. They do not measure live rider outcomes, elevator detection or Pinecone ranking.

## What changed

The [independent check](../sufficiency.py) combines the five existing CPU signals with answer form, overlap and the presence of the requested detail. It scores each passage without its retrieval position or competitors. The [withdrawal check](../replacement_check.py) uses the same fixed weights. It runs only if a suggested source disappears and another passage would take its place. It compares strength of evidence before and after the withdrawal, keeping the old text out of the remaining choices.

The default editor, its citation history and all cloud behavior are unchanged. Both checks are advisory. In local review, use `--sufficiency` for the first comparison or `--withdraw ID --replacement` for the narrower one. The private command reads the existing JSON format from standard input with installed local models. It reports IDs, statuses and reasons without returning draft text.

```sh
python -B tools/review_parts.py --example N16 --withdraw forge06 --sufficiency
python -B tools/review_parts.py --stdin --models artifacts/semantic79 --withdraw a --replacement
```

The first command is a fictional rehearsal. An escort from 6 am answers when help starts. A noon closure alone cannot replace that fact. The second command expects private input with a line named `a`. We tested the private path with the existing practice cases, the first two Glasgow examples above and a booking question from [The English Bus](https://theenglishbus.com/faq). Their whole-question results matched the saved decisions. The new FAQ comparisons score whole questions. The part-by-part view is exploratory.

## Two different tests

Compare each change with the same [prior experimental reader](../answer_form.py) on identical surviving texts. Both primary comparisons pool two presentations per question, the posted reply with its closest rival and the two rivals alone. The second check additionally knows which of the three it suggested before removal. The samples differ and the second design used the first results. Never pool them as one independent score.

| Paired results | Correct suggestions / suggestions | Correct / answerable | Suggested on clear gaps | Correct asks / asks | Gaps explicitly detected | Indirect answers recovered |
|---|---:|---:|---:|---:|---:|---:|
| First 78, previous | 61/81 (75.3%) | 61/86 (70.9%) | 15/65 | 26/30 | 26/65 | 7/15 |
| First 78, independent check | 60/77 (77.9%) | 60/86 (69.8%) | 12/65 | 26/30 | 26/65 | 7/15 |
| Next 70, previous | 45/65 (69.2%) | 45/73 (61.6%) | 14/62 | 34/44 | 34/62 | 5/16 |
| Next 70, withdrawal check | 45/60 (75.0%) | 45/73 (61.6%) | 9/62 | 39/49 | 39/62 | 5/16 |

A clear gap means every available passage is insufficient. A suggestion must point to a sufficient passage. Uncertain selections count against precision. An explicit request is correct only on a clear gap. Silence never counts as detecting a gap. Each recovery denominator counts presentations with at least one labeled indirect answer. The checks preserved the indirect answers already found. Many others were missed.

### First trial and why the design changed

| Setting | Correct / suggested, previous → check | Correct / answerable, previous → check |
|---|---:|---:|
| Posted reply and one rival | 53/57 → 52/56 | 53/74 → 52/74 |
| Two rivals alone | 8/24 → 8/21 | 8/12 → 8/12 |
| All three, separate | 51/57 → 50/56 | 51/74 → 50/74 |

The independent check withheld three weak replies after removal. Free assistance could not establish free travel for a carer. A companion discount could not establish whether a route served two cities. Getting off at a stop could not establish a scheduled lunch break. But it also hid a [valid weather cancellation policy](https://savannahharborcruises.com/faqs/) in two settings. The answer explained rescheduling and a refund without restating the weather trigger. This is why the follow-up leaves initial suggestions alone. Omit one website at a time and paired precision spans 75.4–81.8%, recall 66.2–73.6%.

### Second trial and every removal

Start with three passages and remove each one separately. That produces 210 dependent transitions from 70 questions. The primary paired comparison uses the first two rows. The last row is a subset of all transitions.

| Surviving passages | Correct / suggested, previous → check | Correct / answerable, both | Suggested on clear gaps | Explicitly detected gaps |
|---|---:|---:|---:|---:|
| Posted reply and nearest rival | 44/47 → 44/47 | 44/65 | 1/4 → 1/4 | 2/4 → 2/4 |
| Both rivals after posted answer removed | 1/18 → 1/13 | 1/8 | 13/58 → 8/58 | 32/58 → 37/58 |
| Posted reply and second rival | 48/51 → 48/51 | 48/65 | 1/4 → 1/4 | 1/4 → 1/4 |
| All 210 removals | 93/116 → 93/111 | 93/138 | 15/66 → 10/66 | 35/66 → 40/66 |
| Only the 47 removals of a suggested line | 2/12 → 2/7 | 2/5 | 8/38 → 3/38 | 22/38 → 27/38 |

The same five corrections account for every improvement. The safeguard requested evidence for passenger eligibility instead of fleet availability, recommended booking time instead of emergency contact details, onboard toilets instead of a wheelchair bay, payment security instead of voucher exchange, and booking urgency instead of checkout steps. These correspond to `trail 2`, `coast 2`, `glas 8`, `hop 4` and `eng 4` in the saved key. No request or correct substitution was lost. All five changes were on clear gaps. The sample is too small to infer perfect reliability.

**Remaining limitation.** When the published answer was absent, only one of 13 suggestions was sufficient. The reader missed seven of eight answerable cases in that setting. Only eight of the twelve wrong or uncertain suggestions were on clear gaps. The others involved uncertainty or selecting the wrong answer when another one was available. The next priority is distinguishing a plausible but incomplete answer from an indirect answer that actually supplies the requested detail. Omit any one site and paired precision ranges from 72.0% to 77.4%, recall from 56.2% to 69.5%. The reduction in unsupported suggestions persists in all eight omissions.

## Evidence and reproducibility

- [Independent test plan](sufficiency-plan.md) · [ten sites and search log](../data/sufficiency-sources.json) · [234 passage labels](../data/sufficiency-key.json) · [decisions](../data/sufficiency-scores.json)
- [Withdrawal test plan](replacement-plan.md) · [eight sites and search log](../data/replacement-sources.json) · [210 passage labels](../data/replacement-key.json) · [decisions](../data/replacement-scores.json)

Both designs were committed before their respective searches. Labels and scoring code were committed before running the models. The 1,340 labeled development passages come from six earlier batches. The checks exclude the earlier sites, question wording and near duplicates. No exact question or passage fingerprint matched the preceding eight and nine panels respectively. Live pages were rechecked, both ID orders agreed and the local replay matched. These are project judgments on public FAQs and simulated withdrawals. There is no independent human labeling or guarantee against related operators, similar templates or model pretraining exposure.

```sh
python -B tools/fit_sufficiency.py
python -B tools/sufficiency_eval.py
python -B tools/replacement_eval.py
python -B tools/replacement_audit.py
```

These commands run offline with the public repository. To reconstruct original passages from the public websites, append `--online` to either evaluation. A page change can prevent reconstruction. Add `--models PATH` with locally installed CPU models to recompute the raw signals. The audit accepts `--local artifacts` with the original private cache. Git contains the compact fitted coefficients and numeric records. The external model files, downloaded pages, credentials and private replies remain outside the repository.
