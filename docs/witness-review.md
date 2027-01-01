# Which words support each part of the answer?

A passenger has a voucher because their train was cancelled. Who issues it, and can it pay for the express? Searching both questions at once brings back the issuer and the rule for **local buses**. Searching separately finds the line requiring a different ticket on the **express**. This is W13 in the recorded comparison.

## Try the review

[Open the voucher exercise in the browser](https://saimanas2106.github.io/detour-loop/demo/#split). Select **Split the question**, then **Withdraw express rule**. The first two search lists come from the private run. The withdrawal uses scripted choices on a local replay.

From a clean checkout with Python 3.11 or newer, run these offline. No credentials, model installation or network required.

```sh
python -B tools/witness_review.py W13
python -B tools/witness_review.py W07 --withdraw marsh07
python -B tools/witness_review.py W10
```

- **W13** shows both semantic reading lists. The issuer and express restriction must each have support.
- **W07** asks if a Sunday 10 pm renewal is too late. The draft says renewals continue until midnight. The editor can check that implication. The scripted withdrawal reopens that fact while keeping the separate fare citation. Restoring the line still requires a decision.
- **W10** shows the miss. A weekend boarding location was third for the first part. The first hit gives a timetable instead. The editor can see why more evidence is needed.

The optional reader can also take a new question with at least two lines. Use `python -B tools/witness_review.py --stdin --models artifacts/semantic79` with the [local models and loopback service](complete-review.md#reproduce) already installed. Send one JSON object with `question` and `lines`, a mapping from IDs to text. Only IDs, decisions, checks and offsets are printed. No credential, model download or cloud fallback is built into this path.

## Test 1 · Recorded Pinecone searches on the private Sprite

[Freeze](https://github.com/SaiManas2106/detour-loop/commit/857f4ad) → [questions and key before retrieval](https://github.com/SaiManas2106/detour-loop/commit/4fbceb4) → [recorded ranks](../data/witness-run.json).

We wrote 20 new questions about the ten familiar fictional station drafts. There were 15 fully answerable questions and five with one fact missing. The wording, parts and two-source combinations were checked against 322 previous search questions. Maximum word-set overlap with an older whole question was 0.385. The question writer knew the draft contents. This tests transfer to new wording and combinations within a known collection. No real passenger or unseen agency claim follows from it.

The isolated Sprite used the existing search-only Pinecone connector. Each request searched a single station and edition, collecting text, semantic and fused ranks. It made 20 whole-question searches and 40 fact searches. The local word baseline needed no connector. The Sprite restarted the review program with search disabled, reread all 60 rankings and reproduced every reading list. The scoring key stayed on the laptop. All reviews were still open.

| Ranking | Whole question, first two | One result per part | First hit correct on available facts | Hits on absent facts |
|---|---:|---:|---:|---:|
| Local BM25 | 3/15 | 6/15 | 21/35 | 5/5 |
| Pinecone full text | 3/15 | 6/15 | 23/35 | 4/5 |
| Pinecone fused | 6/15 | 10/15 | 29/35 | 5/5 |
| Pinecone semantic | **8/15** | **14/15** | **34/35** | **5/5** |

Both lists have at most two lines. Duplicates get no replacement slot. Semantic search gained W01, W02, W13, W14, W17 and W18 with no losses. All gains came from three stations. Fused search lost W05 and W19, despite gaining six other pairs. Splitting doubles the requests. A hit is an invitation to inspect text. Counting missing facts, semantic first-hit precision was 34/40 (85%), while 34/35 measures recall on present facts.

### What the local reader actually selected

We supplied the top **two** semantic candidates per fact to each reader, allowing a deeper check than the two-slot retrieval comparison. Both readers made the same decisions. All 24 suggestions matched their fact. Both found 24/35 answerable facts (68.6%), including 8/16 indirect ones. They asked for evidence ten times, four on actual gaps, and deferred six decisions. The 24/24 sample is too small to establish 95% reliability.

We then separately filtered the required line for each of the 35 answerable parts. Both readers explicitly detected 22 gaps, deferred nine and still proposed four unsupported lines. For example, a period of staff escort does not establish whether entering the yard after that period is allowed. These four misses occurred in W04.1, W09.1, W15.2 and W17.1. This stress test inspects the automated reader. The editor's saved citations have a separate safeguard. A withdrawal forces a fresh decision and cannot silently accept the new first hit.

## Test 2 · New public passenger FAQs

[Source and judgment lock](https://github.com/SaiManas2106/detour-loop/commit/5157d16) · [Manifest](../data/witness-sources.json) · [Key](../data/witness-faq-key.json) · [Reading records](../data/witness-reads.json)

We screened 331 earlier sites, 3,014 normalized signatures and 2,360 archived questions. The first four eligible sites provided 34 questions after removing a one-word reply that exactly repeated an earlier passage. The sites were [Staffa Tours](https://staffatours.com/faq/), [Queensland Pioneer Steam Railway](https://qpsr.org/about/faq/), [Alps Holiday Transfers](https://alpsholidaytransfers.com/faqs) and [iMalta Boat Trips](https://www.imaltaboattrips.com/frequently-asked-questions/). All 102 passages and 34 questions were re-fetched and fingerprint-checked. These passages stayed out of Pinecone. The two trials measure different tasks.

The [new comparison](../sentence_witness.py) traces support to character offsets in the original passage, including rules or procedures that can imply a yes or no answer. It checks for missing properties such as an amount or a frequency. It also tried promoting a unique supporting clause when the previous reader deferred. We froze it before collecting these questions. Both readers saw the same passages and local model outputs in both ID orders.

**Decision.** Keep the earlier decisions. Expose clause locations to help an editor inspect a suggestion. The proposed override added a false suggestion and recovered no new valid answers here. It remains available for explicit research comparison only. The default agent has no new automatic clearance, publish action or live search behavior.

| Setting | Earlier valid / shown | Experiment valid / shown | Earlier found / possible | Experiment found / possible |
|---|---:|---:|---:|---:|
| Posted reply and one alternative | 23/24 | 23/24 | 23/31 | 23/31 |
| Two alternatives after removal | 3/11 | 3/12 | 3/3 | 3/3 |
| Paired total | 26/35 | 26/36 | 26/34 | 26/34 |
| Three passages, separate control | 23/24 | 23/24 | 23/31 | 23/31 |

The primary comparison uses 68 related presentations of 34 questions. There were 34 answerable presentations, 30 clear gaps and four uncertain ones. Uncertain suggestions counted against precision. Both readers found 4/9 available indirect answers and made 14 correct requests for evidence in 17 attempts. Across paired presentations, precision slipped from 74.3% to 72.2% with recall unchanged at 76.5%. The extra error appeared only at Staffa. Excluding that site erases the difference. Neither result supports a 95% reliability claim.

**What went wrong?** A passenger asked if landing was always possible. The alternative itinerary listed planned visits and durations. That does not establish whether landing is guaranteed. Once the actual reply was removed, the previous reader deferred. The experiment mistook a related itinerary for proof. The result is preserved in `staffa.4` under `rivals`. Releasing a changed rule on the strength of the development examples would have obscured that mistake.

**What ships?** An editor can inspect the supporting clause where available, see the whole original line and reopen only the affected fact. Fourteen of 24 station suggestions had a local clause marker. That is a count of navigable text locations. Marker quality and staff time savings still require human assessment. The label key reflects project judgments. Independent review is still needed. Exposure during model pretraining is unknown.

## Reproduction and limits

```sh
python -B tools/witness_retrieval.py
python -B tools/witness_audit.py
python -B tools/witness_eval.py --online
```

The first command recounts the search lists and replays the restart from a temporary SQLite book. The second runs offline, recomputes the station decisions using recorded scores and recounts the locked public results. The third fetches only the four public sites and recomputes their decisions from the recorded scores. A changed text fingerprint stops the replay. With all original local snapshots use `--local artifacts` in place of `--online`. Adding `--models artifacts/semantic79` runs the existing pinned local model stack and loopback service again. The model weights, original pages and credentials are excluded from GitHub.

The [plan](witness-plan.md) requires at least 95% precision for both suggestions and requests on both primary tests, fewer unsupported gap suggestions and no losses. The experiment failed that gate. The next test should distinguish what is scheduled from what is guaranteed, keep referents when splitting a question and ask independent reviewers to judge the difficult cases. Use new material for that evaluation.
