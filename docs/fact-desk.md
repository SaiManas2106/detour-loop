# One entrance changes. Which facts still stand?

A passenger wants to know where to enter without stairs and where to ask about a ticket price. The draft says Lewis Courtyard and the customer service desk. If the entrance instruction changes, the fare desk answer still has its own source.

| Editor's use | Shared entrance m01 | Second fact after withdrawal |
|---|---|---|
| Getting in and asking about fares | Review again | Keep the customer service desk, m06 |
| Finding the entrance and waiting for a train | Review again | Keep the platform edge clear, m04 |

**Two facts need another look. Two citations survive.** Restoring the entrance line leaves both checks open. An editor can confirm one use and defer the other. The business value is a smaller, explicit review queue. This exercise counts decisions. It does not estimate minutes saved or forecast how often a real agency would see a change.

## Take the editor's seat

Run the following from the repository root with Python 3.11 or newer. These exercises need no network, accounts, API keys or model installation. They use fictional drafts from a recorded private test.

1. Run `python -B tools/practice_desk.py N49`. The entrance was withdrawn and returned. Enter `m01` to cite it again for the fare question. Reopen the book automatically and see that N53 still needs a decision. Press Enter instead to defer.
2. Run `python -B tools/practice_desk.py N01`. A rider has a cancellation slip. Check the boarding point and the expiry separately. Cite `orchard10`, then press Enter. The answer stays partial. On a fresh run, inspect `orchard08`. The draft calls the slip a voucher and gives an expiry. The experimental reader missed it. You decide if it applies.
3. Run `python -B tools/fact_desk_audit.py` to replay the handoff, or add `--question N04 --withdraw m06` to explore a different withdrawal locally. `python -B tools/fact_desk_reader.py` replays the separate laptop checks.

The practice book is temporary. Each run begins from the recorded edition and deletes practice choices at exit. A citation means the editor chose a reference. There is no publish action or live travel advice.

## What changed in the private run

The [earlier 60-question test](boston-shift.md) had two semantic top-two misses. One result listed where to board but missed the voucher expiry. The other found the ramp request point but missed where to wait. Both instructions competed with other text about the first half of the question.

We [fixed the comparison](fact-desk-plan.md) before this run. We deliberately selected those two known misses and two questions that share an entrance. **This is a repair demonstration on familiar drafts.** Keep the original result of 38/40 unchanged.

| Pinecone channel | Whole question, first two | One result per part | First line assigned to the right part |
|---|---:|---:|---:|
| Full text | 2/4 | 2/4 | 5/8 |
| Fused | 3/4 | 2/4 | 6/8 |
| Semantic | 2/4 | 4/4 | 8/8 |

Each list has at most two lines. A duplicate consumes a slot. Splitting cost two searches per question versus one whole search. The comparison ran both, for 12 searches in total. Fusion regressed on N49 when both parts returned the fare desk. We have no basis for a universal split rule.

| Question | Whole semantic list | Split semantic list |
|---|---|---|
| N01 · board and expiry | orchard10, orchard11 | orchard10, **orchard08** |
| N04 · ramp and waiting | larch11, larch06 | larch11, **larch12** |
| N49 · entrance and fares | m06, m01 | m01, m06 |
| N53 · entrance and platform | m04, m01 | m01, m04 |

**Pinecone** ran full-text and embedding clauses through a search-only Sprites connector. Each search was restricted to the same station and draft edition. The [adapter](../pinecone_gateway.py) checked returned text and identity against the local edition. The [runner](../tools/fact_desk_run.py) validated the complete station ranking. No score threshold makes a sentence an answer.

**The private Sprite** saved the rankings and four scripted citations in a [fact-level review book](../fact_desk.py). A second Python process opened the same SQLite file with search disabled. All 12 rankings were reused. Removing m01 reopened N49.1 and N53.1. A repeated event created no work. Both stale saves failed. Returning m01 left the two decisions pending. This tests program restart inside the Sprite. The temporary book was removed at the end. See the [recorded ranks and restart receipt](../data/fact-desk-run.json).

**The editor’s laptop** separately checked the top two semantic candidates per part with the [local reader](complete-review.md). In a fresh queue it suggested the right line for four of eight parts, asked for evidence on three and deferred one. Even a perfect retrieval list in this example could lose useful evidence downstream. The [recorded local readings](../data/fact-desk-readings.json) have no authority to alter citations. A changed question, candidate list or draft invalidates the saved comparison. An open recheck bypasses suggestions.

**Next validation.** Freeze the approach and compare both lists on new, independently written questions, including missing facts and pronouns that need the whole question. Track search count, coverage of every requested fact and unnecessary rechecks. Time editors only in a separate human study.
