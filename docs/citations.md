# Which answers depended on the 23:10 ferry?

[Try the ferry withdrawal](https://saimanas2106.github.io/detour-loop/citations/) · [Recorded run](../data/citation-run.json) · [Code that ran](https://github.com/SaiManas2106/detour-loop/tree/a687d6883fd13ea107986a9d316dde6f5bed03cb) · [Scoring plan](https://github.com/SaiManas2106/detour-loop/blob/1896fea3f32b36eed3a32661fdb30472ad18b7ed/docs/citation-plan.md)

**An editor asks for the last boat and train to West Island.** The draft calls the boat a *ferry*. The two full-text hits are a train and a bus detour. Pinecone’s meaning search finds the ferry. The combined ranking puts both departure times on the screen. The editor cites the two lines.

**The ferry time is withdrawn.** A new process on the Sprite reopens the two answers that cite it. Two unrelated answers keep their citations. The question about stroller clearance stays unanswered because the draft gives no width. A repeated event sends nothing new to the queue. Restoring the old wording leaves both reviews open.

A passenger information team can reopen the answers linked to a change and see the reason for each review. A missed citation can still cause a missed review. This is a working demonstration with fictional stations, scripted editor choices and simulated withdrawals. No message goes to a passenger.

## What ran where

| Component | Check |
|---|---|
| Pinecone through the Fly Sprites connector | Five fresh searches on December 31. Each queried one twelve-line station using [full text and integrated embeddings in a single request](https://docs.pinecone.io/guides/search/reciprocal-rank-fusion). Inspect the [adapter](../pinecone_gateway.py) and [list selection](../citation_search.py). |
| Private Sprite | The [first process](../tools/citation_run.py) validated station, edition, IDs, text and ranks before storing five results and the citations for four answers. The [second process](../citation_watch.py) read the same SQLite file with search disabled. Both obsolete review attempts failed. It took zero fresh searches to handle the withdrawal and restoration. |
| Read-only replay | The [receipt](../data/citation-run.json) records the source version, per-question result digests and example choices. All 60 candidate positions, scores and clause ranks matched the earlier captures. The [offline check](../tools/citation_page.py) reproduces these comparisons. A local replay cannot authenticate a private execution. |
| Local fault tests | The [tests](../tests/test_citation_watch.py) cover changed draft editions, duplicate or reordered events, two simultaneous readers, missing results, retries after a failure, stale confirmations and related lines at another station. |

The [gateway](https://docs.fly.io/sprites/sprites-2/connectors) supplies the credential outside the program. The policy allowed only the project’s document search path. The private test used 24 already indexed fictional lines at Pier and Forge and five fixed questions, with no labels in the query data. The test database was temporary. This was an application restart on one Sprite. It did not restart or restore the virtual machine. The separate [Boston watchlist](verification.md#what-ran-on-the-sprite) has its own December 30 trace.

## Could word search do the same job?

The test gives each method the same twelve draft lines per station. The first four rows below have the same two-line limit. A complete answer means the list contains **all** the required lines. The two Pinecone clauses and the combined order come from one recorded response per question. Local BM25 runs separately.

| Method | Earlier 25 | Later 27 | Complete of 52 | Required of 71 | Lines opened across 85 questions | Of those, on unsupported questions |
|---|---:|---:|---:|---:|---:|---:|
| Local BM25 | 19 | 24 | 43 | 62 | 170 | 66 |
| Pinecone full text | 19 | 24 | 43 | 62 | 170 | 66 |
| Pinecone meaning | 24 | 27 | **51** | **70** | 170 | 66 |
| Pinecone hybrid | 22 | 25 | 47 | 66 | 170 | 66 |
| Hybrid including cutoff ties | 22 | 26 | 48 | 67 | 177 | 67 |
| Local BM25 at the same depth as the tie rule | 20 | 24 | 44 | 63 | 177 | 67 |
| [Conditional third line](second-look.md) | 23 | 27 | 50 | 69 | 209 | 81 |
| Hybrid first three | 23 | 27 | 50 | 69 | 255 | 99 |

* **Meaning helps.** Compared with hybrid, its first two hits added complete evidence for `pierQ02`, `orchardQ01`, `forgeR01` and `canalR05` and lost none on these questions. The two text methods tied in aggregate and differed on individual questions.
* **A tie hides a lift.** At `forgeR01`, the exit instruction and lift D both score `0.032002047`. Showing the tied group keeps the second lift visible in either order. Over all questions that added seven lines for one more complete answer, with no lost references. Local BM25 already had both lifts.
* **All miss an exception.** For `glenQ06`, all four pairs miss the move to the library stop after 21:00. An editor can still open the full draft. For `pierQ05` none of its twelve lines gives the width of lift P8.

These are the [same two familiar batches](editor-briefing.md), with 33 unsupported questions counted in workload. The 32 development questions are excluded. The count of 51 measures evidence coverage. It says nothing about whether an editor could accurately answer the question from those lines. All four two-line methods returned two suggestions even when there was no answer. This is why a high rank never creates a citation. This comparison cannot validate unseen-agency precision or staff time savings.

## What if a line changes again?

In a separate local simulation, assume an editor cited the full reference set after reading each whole draft. Withdraw each of the 108 lines separately, starting from the same saved book. Seventeen lines had multiple dependent questions, 54 had none. Across all cases the queue reopened **71** dependent decisions and left **9,109** other question states unchanged. All 71 stale saves failed. None of the restored lines cleared a pending check.

This tests bookkeeping against known dependencies. It cannot measure a person’s ability to choose the right citations. A simple database can track known links. Pinecone helps find evidence before the editor decides what to link.

## Reproduce it without accounts

Run these commands from a [source download](https://github.com/SaiManas2106/detour-loop) with Python 3.11 or later. No provider calls are made.

```sh
python -B tools/citation_run.py
python -B tools/citation_audit.py
python -B tools/citation_page.py
python -B tools/citation_desk.py
```

Open `artifacts/Citation-review.html` for a portable replay. With Playwright and Chrome installed, `node tools/check_citation.cjs` compares all five displayed rankings across 85 questions with the original input files.

In the private desk, enter `pierQ07` and cite `pier07 pier08`. Repeat with `pierR02`. Quit, reopen the desk, enter `withdraw pier07` and confirm. Inspect both questions, then try `restore pier07`. Citations persist locally under `.state`. Use `--book` with a fresh file to start another exercise. A different edition requires its own book. The default uses recorded rankings and no credentials. The optional private connector mode requires prepared public inputs and explicit live access.
