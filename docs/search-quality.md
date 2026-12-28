# Can search find the sentence an editor meant?

**Keep search as a list of candidates.** On harder paraphrases, the hybrid ranking placed a relevant sentence first on eight questions, compared with seven for full text. Both methods found at least one relevant sentence in the first two positions on eight of ten questions. A high rank cannot establish that the collection answers the question.

## Two tests, one unchanged collection

A separate AI-assisted author saw only the [22 example drafts](../data/bulletins.json) when preparing [20 initial questions](../data/editor-queries.json). A [second set](../data/editor-challenge.json) used the same drafts and prior question wording to avoid duplication. The author had no access to the rankings or scoring logic. The prompts are new. The station-specific collections and subject matter are familiar.

On December 28, 2026 a private Fly Sprite issued 40 separate queries through the Pinecone connector. Each request contained only a question, station and collection identifier. The saved results include clause ranks and combined order from the same hybrid request. The two clauses were full-text BM25 and integrated embeddings. The connector combined them with reciprocal rank fusion. This comparison uses each clause's returned ranks. It does not measure three separate end-to-end systems.

| Questions | Full text | Embeddings | Hybrid |
|---|---:|---:|---:|
| Initial, relevant first | 15/15 | 15/15 | 15/15 |
| Of those, no number in question | 10/10 | 10/10 | 10/10 |
| Initial, unsupported but a result appeared | 3/5 | 5/5 | 5/5 |
| Harder paraphrases, relevant first | 7/10 | 8/10 | 8/10 |
| Harder paraphrases, relevant within two | 8/10 | 8/10 | 8/10 |
| Harder, unsupported but a result appeared | 8/10 | 10/10 | 10/10 |

Success means at least one selected sentence matched the label. Some questions have two relevant lines. A hit does not require finding both. A returned result on a negative control measures the risk of displaying unsupported material as an answer. The engine does not endorse any suggested sentence.

## Inspect the disagreements

- **Quincy Adams.** A payment question asks about a kiosk and buying a ticket. The matching line mentions fare machines accepting cards. Hybrid retrieved it first. Full text returned no result.
- **Assembly.** A paraphrase about crossing a fare boundary should surface paid or unpaid lobby directions. Full text found a labeled sentence in second place. Hybrid missed both in the first two.
- **Chinatown.** A question about the return transfer defeated both top-two lists.
- **Wonderland.** A question about garage height may retrieve an entrance instruction. That instruction contains no height limit. See **Evidence & tests** and inspect the first recorded question.

The [predeclared stricter filter](confirmation-plan.md) retained a relevant candidate on just one of ten supported paraphrases and still surfaced suggestions on five of ten controls. It would have removed too much useful material. It remains in the evaluation only. The product shows the candidate wording, separates search suggestions from holds and leaves the decision to the editor. It never uses a rank as evidence of equipment status.

## Reproduce

Run `python -B tools/editor_search.py` and `python -B tools/editor_search.py --hard`. Each recalculates the result using the returned ranks, fixed query digest and draft digest. Inspect [the initial record](../data/search-transfer.json) and [the challenge record](../data/search-challenge.json). To repeat a study in an authorized private Sprite, use the [connector guide](connector.md) and add `--live`. Each set sends 20 queries. Do not submit the returned text as a factual answer.

An editor on that private Sprite can run `python3 tools/editor_search.py --lookup maverick` to try a public question over the same examples. The entered question goes to Pinecone. Never enter private or identifying text. Browser edits in **Test notices** stay offline.

These are deliberately small, AI-authored studies. They do not measure performance on a new transit network, real editorial copy, arbitrary passenger questions or operational impact. The original [automatic draft comparison](retrieval.md) asked a different question and remains unchanged.

## Independent filter test

The [first new selector](https://github.com/SaiManas2106/detour-loop/commit/e88907f172fe138263071a161f81fd9612b6db21) required matching all non-context terms across at most two returned lines. It matched every target on the prior 40 questions. The [30 new questions](../data/fresh-search.json) exposed severe overfitting. A private Sprite performed 30 [new hybrid searches](../data/fresh-hits.json) on the same station-specific corpus. [Original measurements](../data/lookup-results.json) retain the before and after decisions.

| On 30 new questions | Correct lines | Extra | Missed | Answerable with any hit | Unsupported with a suggestion |
|---|---:|---:|---:|---:|---:|
| Raw hybrid top two | 23 | 37 | 2 | 15/15 | 15/15 |
| First filter | 2 | 1 | 23 | 2/15 | 1/15 |

The filter wrongly required editorial filler and paraphrases to appear in the documents. It also suggested a sentence naming a street when the question requested the side of the street. Removing questionable results alone is a poor trade when useful lines disappear. One question requests three lines, exceeding the two-line limit. Preserve a manual path to all original results. Test a revised selector on a further 20 independent prompts after the revised logic is frozen. Treat the 30 questions above as development data from here on.
