# Which copies still depend on that entrance?

[Follow the sentence in the Boston demo](https://saimanas2106.github.io/detour-loop/demo/#shift) · [Frozen test plan](https://github.com/SaiManas2106/detour-loop/blob/87b53be444015e8a6f4868a307a6b1d1b91e5502/docs/shift-query-plan.md) · [All recorded rankings](../data/shift-run.json)

An editor finds a direction for a wheelchair user. A second editor has already copied it onto an entrance poster and into the helpline script. **Who needs a warning if the direction changes?** The search results, the alert and the editor’s record of reuse answer three different questions.

## Try it in four steps

1. **Find the wording.** N49 asks about entering without steps and getting fare help. The Pinecone full-text clause returns the fare desk alone. Choose **Compare meaning**. The second suggestion mentions step-free entry at Lewis Courtyard. Local BM25 also got both on this question.
2. **Check the alert.** In the [recorded 05:05 Boston case](../data/sprite-trace.json), the heading of alert 695484 connects Lewis Courtyard to the unavailable lift 966. A local rule puts the sentence on hold. The editor keeps control. Finding the right wording does not make the entrance usable.
3. **Withdraw entrance line.** The poster and helpline reopen. The bus card and platform reminder have no new review from this event. Choose **Restore the same text**. Both reviews stay open. Try the fare desk instead. No copy cites that line, so none reopens.
4. **See 60 results.** At Summit (N36), compare local BM25 with Pinecone meaning. The question uses *bulky stroller* and *day pass*. The draft talks about folding a pushchair and scanning a barcode. Local BM25 misses both lines. Meaning finds both. Try **Miss 1**, **Miss 2** and **Unsupported** before judging the result.

The notices are historical. The draft, questions, copy links and withdrawals are fictional. The December 30 watchlist and December 31 search run share the same six Maverick sentences. [The build](../tools/shift_demo.py) checks their text, IDs and the original hold before joining them. The exercise gives no current travel guidance.

## Did a different search help?

For each question, show the first two results at the same station. Count a success only if **every required line** appears. Of 60 new questions, 20 need one line, 20 need two and 20 request a fact that is absent. The last group contributes to reading load but cannot count as a complete retrieval. All figures below use one set of responses.

| Method | One line / 20 | Both lines / 20 | Complete / 40 | Required lines found / 60 | Lines shown | Of those, on unsupported questions |
|---|---:|---:|---:|---:|---:|---:|
| Local BM25 | 15 | 8 | 23 | 42 | 120 | 40 |
| Pinecone full text | 15 | 12 | 27 | 47 | 119 | 40 |
| **Pinecone meaning** | **20** | **18** | **38** | **58** | **120** | **40** |
| Pinecone hybrid | 18 | 15 | 33 | 53 | 120 | 40 |
| Hybrid including ties at position two | 18 | 15 | 33 | 53 | 124 | 43 |

Meaning covered all 23 questions completed by local BM25 and 15 more. Ten gains came on requests for two facts. The measured difference was **37.5 percentage points** at equal reading depth. Full text had only one match for N49. Keeping hybrid ties added four lines without completing another question. These comparisons leave the application’s ranking policy unchanged.

**What the 95% measures.** It is complete evidence coverage on 38/40 answerable questions. Counting individual lines instead, 58/60 required lines surfaced. Only 58/120 suggestions (48.3%) were in the key when counting the full panel, including extra lines and the unsupported requests. This test cannot establish answer accuracy, editor time saved, lift detection precision or transfer to new operators.

### Where a careful editor still matters

- **N01, Orchard.** The meaning pair includes the boarding point but leaves out the voucher expiry at the end of the service day (orchard08).
- **N04, Larch.** It retrieves the ramp request and misses the yellow-line instruction (larch12). Full text and hybrid retrieve the pair.
- **N59, Maverick.** Finding an elevator sentence cannot establish whether a power chair and companion can fit side by side. All 20 unsupported questions returned semantic suggestions. The demo knows which questions lack evidence from the frozen key. A live search does not have that key.

### Check the distribution

Each row has four answerable questions and two unsupported questions. Scores count complete results on the four answerable ones. No results were dropped.

| Draft | Local BM25 | Full text | Meaning | Hybrid | Including ties |
|---|---:|---:|---:|---:|---:|
| Canal | 1 | 1 | 4 | 3 | 3 |
| Elm | 2 | 3 | 4 | 4 | 4 |
| Forge | 2 | 3 | 4 | 3 | 3 |
| Glen | 2 | 2 | 4 | 2 | 2 |
| Larch | 2 | 3 | 3 | 3 | 3 |
| Marsh | 2 | 3 | 4 | 4 | 4 |
| Maverick | 4 | 3 | 4 | 4 | 4 |
| Orchard | 2 | 2 | 3 | 3 | 3 |
| Pier | 3 | 4 | 4 | 4 | 4 |
| Summit | 3 | 3 | 4 | 3 | 3 |

## What if a question needs a fact the draft lacks?

The [local evidence check](evidence-check.md) now asks an editor to verify specific details before citing a result. On these familiar examples it flagged 18 of 20 missing facts and pointed to three extra lines for the two incomplete results. The table above keeps the original two-slot comparison. A [separate FAQ comparison](evidence-check.md#does-it-travel-to-other-wording) shows why the system still needs human review.

## What survives the restart?

The private Fly.io Sprite made one station- and edition-filtered search per question through the existing search-only Pinecone connector. Each response supplied the full-text and semantic ranks and the hybrid order. The [capture](../tools/shift_capture.py) saved 684 candidate positions across 60 queries in a temporary SQLite database, followed by four scripted editorial citation choices. Those choices never entered ranking. A second program process on the same Sprite read all 60 results with search disabled. This tested an application restart on one machine.

Six separate scenarios started from that same saved state. A poster cites m01 and m02, the helpline m01 and m05, the bus card m03, and the platform reminder m04 and m02.

| Withdrawn source | Copies reopened and still pending after restoration | Outdated saves blocked |
|---|---|---:|
| m01 · Entrance | Poster, helpline | 2 |
| m02 · Blue Line | Poster, platform reminder | 2 |
| m03 · Busway exit | Bus card | 1 |
| m04 · Platform edge | Platform reminder | 1 |
| m05 · Courtyard lift | Helpline | 1 |
| m06 · Fare desk | None | 0 |

A blanket recheck would open four reviews for each of six events. The saved links reopened **7 of 24 possible reviews**, leaving 17 unchanged. Duplicate events added none. Restoring identical text did not authorize an outdated save. A complete manually maintained citation register could achieve the same targeting. Missing links could leave real copies unchecked. Treat this as a test of workflow behavior, with no measured labor or monetary savings.

## How to reproduce it

The [questions](../data/shift-questions.json), [key](../data/shift-key.json), capture and scoring code were [committed before querying](https://github.com/SaiManas2106/detour-loop/commit/87b53be444015e8a6f4868a307a6b1d1b91e5502). Questions were AI-assisted and written with knowledge of the familiar drafts. They had no normalized text duplicates among 262 earlier prompts. All 20 required two-line combinations were new. Individual facts and concepts can recur. The search ran without access to the key. Scores stayed separate from the [earlier 85-question exercise](citations.md). This is a forward test of questions with no independent human labeling.

From the repository root, run any check offline. No credentials, index writes or paid services are required.

```sh
node tools/recount_shift.cjs
python -B tools/shift_audit.py
python -B tools/showcase.py
python -B tools/entry_check.py
```

The [standalone Node check](../tools/recount_shift.cjs) uses built-in modules. It reconstructs local BM25 from the public station drafts, reads the raw ranks and scores, and checks the four reuse links against the six recorded trials. The [Python check](../tools/shift_audit.py) also checks the split and reruns the review logic offline. Both use the same disclosed key. They verify the arithmetic and replay consistency. The public record cannot independently authenticate private cloud execution.

For the optional browser checks, run `node tools/check_boston_shift.cjs` after building the showcase in an environment with Playwright and Chromium. It checks all 300 method and question combinations at each of five viewport widths, all six withdrawals, restorations and keyboard return to the original review.
