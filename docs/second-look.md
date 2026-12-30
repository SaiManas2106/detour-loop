# When would an editor need one more line?

## Decision before running the comparison

Start with the [existing evidence](review-depth.md) and [the published demo](https://github.com/SaiManas2106/detour-loop/commit/0bbfd49). Both batches of questions and their earlier scores are familiar. This is a retrospective test of a reading rule on recorded searches, with no training or live calls. Freeze this choice before calculating its results.

1. Open the first two Pinecone lines. If local BM25 and Pinecone selected different **sets** of two, include only Pinecone’s third line. A reverse ordering of the same two lines does not trigger expansion. Only the rankings can affect this decision.
2. Run the mirror rule with local BM25 as the primary list and the same trigger. Compare to always opening two or three from each method, the union of both pairs and opening every line. Keep all 40 earlier and 45 follow-up questions separate. Each concerns one twelve-line fictional draft.
3. Count total lines, required lines recovered, complete answers and extra lines including every line shown on unsupported questions. Identify each required line lost and each complete answer lost relative to always showing the primary three. Describe the rule as a narrower option only when both groups keep every previously found required line and both show fewer lines. Show the difference in the two methods at equal reading budgets. Keep all failures.
4. Also count each distinct line opened under an idealized follow-up. Read the other lines whenever the first list lacks a required fact or the entire draft lacks an answer. Contrast this with always reading everything. Neither calculation measures editor time or an actual editor’s ability to identify a gap.
5. Give a reader a way to test an editorial decision before revealing the search method and answer. Include a question where Pinecone helps, a case where BM25 helps, a miss by both and a question with no answer. Keep decisions local. Exclude all interactions with this example from the separate [pilot](volunteer.md).

A retrieved line is a lead. Neither engine verifies service or grants permission to publish.
