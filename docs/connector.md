# Pinecone on Sprites 2

**December 31 · [Find the ferry, then withdraw the cited line](https://saimanas2106.github.io/detour-loop/citations/).** Five fresh hybrid searches used the existing search-only endpoint. A second process reused all five results, reopened two answers and rejected their old reviews. [How to reproduce the example](citations.md) · [Run record](../data/citation-run.json)

The connector ranks an editor's own draft sentences for review. A sentence may say “Lewis Courtyard” without naming elevator 966. Lexical and semantic rankings can disagree. Review the separate ranks and test whether the combined ranking improves recall over IDs, known aliases and text search. Only the time-filtered advisory records establish conflicts. A missing search result can never clear a route.

**Verified on December 28, 2026.** On a private Sprite the connector accepted 22 example lines. Searches returned the expected known ID at all five stations. After setup the policy allowed just the document search path and a list request returned HTTP 403. A suspended Sprite woke for the comparison. The [full run](../data/sprite-trace.json) includes 11 new hybrid searches, three cache hits and six idle observations. See the [verification record](verification.md) for boundaries. Offline gateway tests use mocks. The local demo needs no account.

## What goes through the gateway

- The original five-station seed input is [the example drafts](../data/bulletins.json). Every row must contain exactly a unique `id`, a supported `station` and `text`. No agency revisions, future answers, editor decisions or evaluation labels belong in this file. Keep the text public and reviewable. The module limits the example to 64 rows and 1,500 characters per row.
- A query should be constructed from the current public record and reviewed facility names. Never pass private text, credentials, whole histories or user-supplied URLs. The module sends the query, station and a version tag derived from the exact drafts. Restricting the time available to the query builder is the caller's responsibility.
- The [Fly connector](https://fly.io/sprites/ecosystem/) injects the Pinecone key outside the Sprite. The module uses [connector discovery](https://docs.fly.io/sprites/sprites-2/connectors) and accepts one connected Sprites 2 Pinecone gateway on `sprite.internal`. There is no provider key setting or direct-host fallback. Each returned hit must match a local draft, including station, version and text. Only IDs, scores and optional ranks leave the adapter.
- With `DETOUR_PINECONE` unset the adapter is disabled. Choose `bm25` for full-text search alone or `hybrid` for [integrated embeddings](https://docs.pinecone.io/guides/search/integrated-embedding) and [reciprocal rank fusion](https://docs.pinecone.io/guides/search/reciprocal-rank-fusion). Hybrid uses the hosted `llama-text-embed-v2` model at 512 dimensions. Its score measures rank order. A null individual rank means the clause did not return that sentence in its window.

## Nine additional fictional stations

For a separate [transfer study](unfamiliar-drafts.md), the existing private Sprite received 48 and 60 fictional drafts from two pinned batches. The 108 IDs are disjoint from the original 22. Only the exact document upsert path was temporarily added alongside search. The gateway confirmed both counts. We read back the original search-only policy before the 32 development, 40 held-out and 45 follow-up searches. No second index or namespace was required. The extra rows have separate source digests and station filters. A shared index can still affect keyword statistics.

The public files include AI reference answers for offline scoring. To reproduce the label-free inputs locally, run `python -B tools/wide_capture.py prepare` and `python -B tools/followup.py --prepare`. The capture programs use only the generated input copies in `artifacts/`. The upsert payload contains draft ID, source, station and text. Search sends question text and filters. Later replay on the Sprite also uses public reference labels for display and offline verification. No labels, volunteer responses or editor input go to Pinecone.

Use `python -B tools/wide_eval.py` and `python -B tools/followup.py` to verify the recorded results without remote access. The review UI has no upload action. The editable search trial matches words locally in a temporary copy.

The desk retries a read-only search once if the connection drops within its first second. It waits 200 milliseconds and uses the same station and source filters. HTTP errors, malformed replies, timeouts, empty results and write operations do not trigger this retry. A failed search leaves manual review available. The private batch check stops on empty or unavailable results.

## Before any cloud use

Only proceed with authorization for the accounts, resources, data and operations involved. Confirm the [Fly no-card balance and expiry](https://docs.fly.io/about/free-plan), [Sprite limits](https://docs.fly.io/sprites/sprites-2/spend-limits) and an isolated Pinecone **Starter** project. Never add a card, enable a paid tier or start a trial to make this work. Stop if the available permissions or free allowance are insufficient. The API cannot verify a billing plan for you.

[Starter pricing](https://www.pinecone.io/pricing/) lists AWS us-east-1, 2 GB of storage, 1 million read units, 2 million write units, 1 GB of egress and 5 million monthly tokens for this model before promotional increases. Budget both ranking clauses separately. Count both seed and query embedding usage. Do not retry on quota errors. [Starter keys](https://docs.pinecone.io/admin/projects/manage-api-keys) can access the entire project, so use a project with no other data.

Configure only the Pinecone connector in Fly's private dashboard. Disable broad Sprite access. Restrict by a unique name prefix and a label that match only the intended Sprite. Use [endpoint policies](https://docs.fly.io/sprites/concepts/connectors) and keep administration private. Before seeding, check the provider's usage snippet in the dashboard. The document route combines Fly's index prefix with Pinecone's [document search](https://docs.pinecone.io/reference/api/2026-10/data-plane/search_documents) and [upsert](https://docs.pinecone.io/reference/api/2026-10/data-plane/upsert_documents) paths. Verify that the gateway accepts this combination and the `X-Pinecone-Api-Version: 2026-10` header. Merely connecting lists indexes.

| Path relative to the gateway | Purpose | Access period |
|---|---|---|
| `/indexes` | List and create the dedicated index if absent | Initial setup |
| `/indexes/detour-loop-bulletins-v1` | Verify ready state, schema and deployment | Setup and seed |
| `/indexes/detour-loop-bulletins-v1/namespaces/bulletins/documents/upsert` | Replace matching draft IDs | Seed only |
| `/indexes/detour-loop-bulletins-v1/namespaces/bulletins/documents/search` | Retrieve candidates | Review |

## Private integration test

Run from the repository root in an authorized Sprite shell. The commands below are separate deliberate steps. Only `create` and `seed` write. The first inspects the index list before requesting [on-demand creation](https://docs.pinecone.io/guides/indexes/create-an-index). The second requires a matching, ready index and replaces existing drafts with matching IDs. Do not expose these commands through a web endpoint.

1. Set `export DETOUR_PINECONE=hybrid` in the private session if the project and gateway support integrated search. Otherwise select `export DETOUR_PINECONE=bm25` before creation. Keep the same mode for seeding. An index created with BM25 alone cannot gain embedding fields in place.
2. With creation approved, run `python3 pinecone_gateway.py create --confirm`. Check readiness in the console. Stop on any mismatched or unrelated index.
3. With the example data approved, run `python3 pinecone_gateway.py seed --confirm`. Compare the accepted count with the file. Allow about a minute for indexing. No automatic polling occurs.
4. Remove all setup paths, leaving only the exact search path. Run `python3 pinecone_gateway.py verify`. It queries a known draft from each represented station and requires that specific ID in the results. This proves access and corpus consistency for those hits. It measures no retrieval quality.
5. Run `python3 pinecone_gateway.py probe`. This repeats positive searches and expects a 403 on a harmless attempt to list indexes. Inspect the policy privately to confirm the cause. A 403 alone does not establish which layer denied access.
6. For a fresh, complete run, use `python3 app.py --sprite --batch --state /tmp/fresh-review.sqlite` with an unused path. Omitting `--batch` starts the private desk. The batch requires a fresh result and rejects unavailable or empty searches. The desk falls back to local checking if search is unavailable. Preserve only the sanitized decision records, timestamps and ranks. Never record the key, connection URL, raw discovery output, private logs or dashboard.

On a hybrid index, repeat the same held-out queries with `DETOUR_PINECONE=bm25` for the text-only comparison. Use the same candidate limit and corpus. No re-seeding is needed. If the gateway rejects document search, treat the integration as unverified. Do not substitute a direct provider request or pass off local results as connected.

For offline regression tests run `python -B -m unittest discover -s tests -p test_gateway.py -v` from the repository root. Python 3.11 or newer is sufficient.

For a single public example on the private Sprite, run `python3 tools/editor_search.py --lookup maverick` with the hybrid connector enabled. The question is sent to Pinecone. Use only public example text and leave personal details out. Check both the suggested lines and the original ranking. A missing suggestion can reflect a filtering error. A returned sentence cannot establish service status. See the [query experiments](search-quality.md) for the frozen results and offline replay.
