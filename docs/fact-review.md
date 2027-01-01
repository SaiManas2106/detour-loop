# Does this passage give the passenger the fact they asked for?

An enthusiastic yes about chartering a train can look like permission to eat on board. The experimental check caught that mismatch in the [Kempton FAQ](https://kemptontrain.com/faqs/). It also rejected a useful list of bus amenities. **Keep the comparison advisory.** Neither version reached 95% precision or preserved every correct suggestion.

## Try a withdrawal

```sh
python -B tools/review_parts.py --example N54 --withdraw summit04 --facts
```

In this fictional example the passenger wants a reopening time and an alternative route. The reader points to Friday morning in `summit04`. Removing it leaves directions via a ramp in `summit05`. The ramp gives no time. The reader also misses the route as a direct answer to the follow-up, so the editor still needs the full text.

[Inspect the implementation](../tools/review_parts.py). The optional view compares the [previous experiment](../answer_form.py) with the [second filter](../fact_conflict.py). It shows the requested detail, reasons to check the source and, when available, a candidate clause. For private input the comparison returns source IDs and offsets into the original passage, with the end excluded. Neither experiment changes the editor's choices, releases a hold, substitutes another citation or changes the Pinecone and Sprite replay.

## Two precommitted tests

For each question, show the published reply with a competing passage, then remove the reply and show two competitors. A competing passage can answer the question. A published reply can be incomplete. Each row below combines both presentations on the **same questions**. The second sample is new and uses the original comparison reader again. Do not compare the two filters directly across samples.

| Frozen project labels | Correct / suggested | Correct / answerable | Suggested on clear gaps | Correct requests / requests | Indirect answers recovered |
|---|---:|---:|---:|---:|---:|
| First 85 questions, previous | 57/75 (76.0%) | 57/84 (67.9%) | 10/77 | 39/45 | 8/18 |
| First 85, subject and detail check | 55/69 (79.7%) | 55/84 (65.5%) | 7/77 | 39/45 | 8/18 |
| Next 70 questions, previous | 51/67 (76.1%) | 51/75 (68.0%) | 9/58 | 32/39 | 11/17 |
| Next 70, competing evidence check | 50/64 (78.1%) | 50/75 (66.7%) | 8/58 | 32/39 | 11/17 |

A correct suggestion needs a sufficient passage. Uncertain selections count against precision. A clear gap has only insufficient passages. An incorrect suggestion can also occur when a different passage answers the question. Withholding a suggestion earns no credit for asking for evidence. The two tests found 39/77 and 32/58 clear gaps through explicit requests. Removing one site at a time gave candidate precision of 77.0–82.3% and 76.8–82.5%, with recall of 63.6–68.4% and 60.3–71.2% respectively.

### Why the answer can look better than it is

| Passages available | First test, previous → filter | Follow-up, previous → filter |
|---|---:|---:|
| Published reply and one rival, correct / suggested | 54/61 → 52/57 | 46/50 → 45/48 |
| Two rivals after withdrawal, correct / suggested | 3/14 → 3/12 | 5/17 → 5/16 |
| After withdrawal, suggestions on clear gaps | 9/75 → 7/75 | 8/57 → 7/57 |
| All three together, correct / suggested, separate check | 53/58 → 52/56 | 40/43 → 39/42 |

The largest remaining error appears when every candidate is weak. After withdrawal the second version retained 11 suggestions without clear support. Seven were on clear gaps. These experiments can only remove existing candidates, so they cannot recover a missed answer.

### Which choices changed?

- The first check withheld four insufficient and two sufficient passages across the paired settings. It interpreted a [fee purpose](https://www.discoversarasotatours.com/faq/) as a price request and missed an [accessible vehicle confirmation](https://www.airport-pickups-london.com/faq) that explained how to arrange one. On separate fiction it missed the connection between assistance and a staff escort in `N16`.
- The second check requires evidence of a competing subject, a referral in place of a fact or a value tied to another subject. It kept the staff escort. On the new sites it withheld two insufficient choices, one about restrooms when asked about access and one about charters when asked about eating. It also withheld a correct [amenities list](https://gowindstar.com/about-us/faq) because the word charter suggested a group booking. The three-passage check repeated one lost answer in each test.
- The first filter located candidate clauses in 20/69 suggestions. The full passage was sufficient in 17 of those 20. The second located clauses in 19/64 with 14 sufficient passages. **These are passage judgments.** A clause about a fee may omit the tax condition elsewhere in the answer. The offsets are checked for bounds and order stability. They do not establish that the isolated words are enough.

## Label review after scoring

The original keys and scores remain unchanged. I missed a wheelchair restriction near the end of a long [children's policy](https://www.discoversarasotatours.com/faq/) in the first test. The [separate recount](../tools/fact_audit.py) credits this answer (`sara` 1, passage 2) and tests three additional judgment calls. It credits advance booking advice for an executive car (`heath` 6, 2), marks corporate-only advice uncertain (`heath` 6, 3) and credits an insurance benefit (`bank` 3, 3). Indices start at one in the saved triples.

With those changes the first comparison goes from 58/75 to 56/69 correct suggestions (77.3% to 81.2%), recall from 58/86 to 56/86 and suggestions on clear gaps from 9/75 to 6/75. The follow-up's paired totals are unchanged. Both still fail. These judgments come from the project and need independent review.

## Reproduce the evidence

- [First plan](fact-plan.md) · [ten sites and fingerprints](../data/fact-sources.json) · [labels](../data/fact-key.json) · [decisions](../data/fact-scores.json)
- [Follow-up plan](conflict-plan.md) · [eight sites and fingerprints](../data/conflict-sources.json) · [labels](../data/conflict-key.json) · [decisions](../data/conflict-scores.json)

Both rules were fixed before selecting their respective sites. Each set of passage judgments was committed before running the five local CPU signals. The first 522 questions were development data. The first 85 new questions also informed the second design and were excluded from its test. The selection screens earlier sites, question wording and near repeats. There were zero exact question or passage matches against the preceding six and seven recorded batches respectively. This tests newly collected English FAQs under simulated withdrawals. It cannot rule out exposure during pretraining, similar wording or correlated operators.

```sh
python -B tools/fact_audit.py
python -B tools/fact_eval.py
python -B tools/conflict_eval.py
```

The first command verifies fingerprints, original totals, changed decisions, alternate labels and release conditions offline. The other two list changes and site omissions. Add `--online` to either evaluation to reconstruct the texts from the source sites and replay saved signals in both ID orders. Add `--models PATH` with a local model directory to recompute the signals too. Changed pages can prevent reconstruction. Original HTML and model files stay out of Git.
