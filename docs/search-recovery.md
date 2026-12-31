# What happens if search goes down?

[Open Maverick and choose 05:05](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Add Pinecone ranks](https://saimanas2106.github.io/detour-loop/demo/#evidence) · [See the original search trace](../data/sprite-trace.json)

**The editor still sees both holds.** One line names a lift. Another names the Lewis Courtyard entrance. A third describes the lift at the east end of the platform without giving its number. Without a ranking, the desk stops suggesting that third line. The line remains in the full draft. Check it manually or retry the search before treating the review list as complete.

## What changes in the first reading list?

At each station's conflict, compare the same 22 fictional lines across 5 drafts. The desk checks numbers and places locally. A local rule can bring forward an extra description when the first two search results already match.

| Conflict snapshot | Lines to read first | Clear lines included under stricter labels | Originally labeled lines absent from the list |
|---|---:|---:|---|
| Recorded ranking | 12 | 9 | None |
| Connector error | 10 | 9 | Maverick m05 and Assembly a04 |
| Empty result | 10 | 9 | Maverick m05 and Assembly a04 |
| After retry | 12 | 9 | None |

Both missing lines describe a lift without identifying it. At Assembly the clue is the paid lobby. The [stricter labels](../data/impact.json) treat both as ambiguous. A simple local rule also surfaced both in the [original comparison](impact.md). The value shown here is a visible extra check and a recoverable review. No staff-time or passenger outcomes were measured.

## What survives across the whole watchlist?

Across 20 historical checkpoints, the desk kept **12 holds and 22 rechecks** in both sustained failures. Each decision counts once per draft line and checkpoint. The same line can recur. Each run lost 8 ordinary candidate prompts and 2 supplementary prompts. These totals use all checkpoints, unlike the table above.

* **Normal.** A local substitute returns the recorded response only for the expected station and query. The test compares the full desk result, including all 62 ranked appearances, to the reconstruction. It checks which requests hit the cache or skip search.
* **Sustained.** Each fault starts with a fresh SQLite database. The 11 usual first searches become 14 attempts because the desk never caches a failed or empty result. Check all source changes, evidence, holds, rechecks and deadlines against the baseline. Require all ranks and search prompts to disappear.
* **Interrupted.** At each first lookup in two separate sweeps, inject an error or empty result. Reopen the desk on the same database and retry before advancing. **22 of 22 retries** matched the full result. The desk rejected **22 stale review attempts** made with the earlier version. Reopening the desk again reused the restored ranking without a new lookup or an inherited review mark.

Run `python -B tools/search_recovery.py` from the repository root. The [test plan](platform-plan.md#checks) and [code](../tools/search_recovery.py) describe the fault placement. The test uses local files, simulated errors and archived results. It does not measure network uptime, provider recovery speed or live equipment status. See the [private Sprite verification](verification.md) for what ran on Fly.
