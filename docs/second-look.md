# When would an editor need one more line?

[Try the editor exercise](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Recorded searches](review-depth.md) · [Scoring code](../tools/second_look.py)

A passenger needs directions to a replacement coach and proof that their ticket covers the fare. Which list gives the editor both facts? Decide before viewing the search methods. Then open the third lines. The first five questions cover different outcomes, including a fact absent from the draft. The selector offers all 85 questions. Your choice stays on the page and disappears as you move on.

[![Two anonymous shortlists for the ticket hall and coach question](decision-review.png)](https://saimanas2106.github.io/detour-loop/demo/#decision)

## Decision before running the comparison

Start with the [existing evidence](review-depth.md) and [the published demo](https://github.com/SaiManas2106/detour-loop/commit/0bbfd49). Both batches of questions and their earlier scores are familiar. This is a retrospective test of a reading rule on recorded searches, with no training or live calls. Freeze this choice before calculating its results.

1. Open the first two Pinecone lines. If local BM25 and Pinecone selected different **sets** of two, include only Pinecone’s third line. A reverse ordering of the same two lines does not trigger expansion. Only the rankings can affect this decision.
2. Run the mirror rule with local BM25 as the primary list and the same trigger. Compare to always opening two or three from each method, the union of both pairs and opening every line. Keep all 40 earlier and 45 follow-up questions separate. Each concerns one twelve-line fictional draft.
3. Count total lines, required lines recovered, complete answers and extra lines including every line shown on unsupported questions. Identify each required line lost and each complete answer lost relative to always showing the primary three. Describe the rule as a narrower option only when both groups keep every previously found required line and both show fewer lines. Show the difference in the two methods at equal reading budgets. Keep all failures.
4. Also count each distinct line opened under an idealized follow-up. Read the other lines whenever the first list lacks a required fact or the entire draft lacks an answer. Contrast this with always reading everything. Neither calculation measures editor time or an actual editor’s ability to identify a gap.
5. Give a reader a way to test an editorial decision before revealing the search method and answer. Include a question where Pinecone helps, a case where BM25 helps, a miss by both and a question with no answer. Keep decisions local. Exclude all interactions with this example from the separate [pilot](volunteer.md).

A retrieved line is a lead. Neither engine verifies service or grants permission to publish.

## Results on familiar drafts

The [decision rule was recorded](https://github.com/SaiManas2106/detour-loop/commit/e573a0f) before these calculations. Run `python -B tools/second_look.py` from the repository root. The [code](../tools/second_look.py) reconstructs local BM25 from the same twelve lines per station and checks the original saved Pinecone ranks. Each question counts once.

| First list | Earlier lines | Complete of 25 | After checking gaps | Follow-up lines | Complete of 27 | After checking gaps |
|---|---:|---:|---:|---:|---:|---:|
| Pinecone, two | 80 | 22 | 260 | 90 | 25 | 290 |
| Word search, two | 80 | 19 | 290 | 90 | 24 | 300 |
| Pinecone, conditional third | 97 | 23 | 258 | 112 | 27 | 285 |
| Word search, conditional third | 97 | 22 | 267 | 112 | 27 | 285 |
| Pinecone, always three | 120 | 23 | 273 | 135 | 27 | 297 |
| Word search, always three | 120 | 22 | 282 | 135 | 27 | 297 |
| Union of the two pairs | 97 | 23 | 258 | 112 | 27 | 285 |
| Read every sentence | 480 | 25 | 480 | 540 | 27 | 540 |

**What changes for an editor?** On the follow-up, the two searches disagreed 22 times in 45 questions. Allowing a third Pinecone line on just those questions recovered both missing facts in the initial pairs. The editor sees 23 fewer sentences than opening three every time. If an editor always spots a gap and opens the rest, the difference falls to 12. Opening the full draft every time removes it.

The same trigger expanded 17 of 40 earlier questions. Each method retained every required line from its own top three in both batches. That includes 33 of 35 required lines for Pinecone versus 32 for BM25 earlier, and 36 of 36 for each later. **Two earlier questions still lacked evidence** in the Pinecone lists. The 15 earlier and 18 later unanswerable questions remain in every workload count.

**Why use both?** The overlap provides a simple signal for when to open another line. In these batches the two pairs always had a line in common. This made the rule equivalent to the [earlier matched-length comparison](review-depth.md) for Pinecone. The new comparison also measures the reverse ordering with word search first. It offers no evidence of a universal advantage or of shorter human review time. Two disjoint pairs would trigger three lines instead of four and could miss a fact. See the [failure test](../tests/test_second_look.py).
