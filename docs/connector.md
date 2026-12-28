# Pinecone on Sprites 2

The connector ranks an editor's own draft sentences for review. A sentence may say “Lewis Courtyard” without naming elevator 966. Lexical and semantic rankings can disagree. Review the separate ranks and test whether the combined ranking improves recall over IDs, known aliases and text search. Only the time-filtered advisory records establish conflicts. A missing search result can never clear a route.

**Verification status.** The offline tests use mocked responses. An actual search, a policy denial and a cold wake on the intended Sprite still need verification. The local demo needs no account. Neither importing this module nor running the unit tests creates resources.

## What goes through the gateway

- The only seed input is [the example drafts](../data/bulletins.json). Every row must contain exactly a unique `id`, a supported `station` and `text`. No agency revisions, future answers, editor decisions or evaluation labels belong in this file. Keep the text public and reviewable. The module limits the example to 64 rows and 1,500 characters per row.
- A query should be constructed from the current public record and reviewed facility names. Never pass private text, credentials, whole histories or user-supplied URLs. The module sends the query, station and a version tag derived from the exact drafts. Restricting the time available to the query builder is the caller's responsibility.
- The [Fly connector](https://fly.io/sprites/ecosystem/) injects the Pinecone key outside the Sprite. The module uses [connector discovery](https://docs.fly.io/sprites/sprites-2/connectors) and accepts one connected Sprites 2 Pinecone gateway on `sprite.internal`. There is no provider key setting or direct-host fallback. Each returned hit must match a local draft, including station, version and text. Only IDs, scores and optional ranks leave the adapter.
- With `DETOUR_PINECONE` unset the adapter is disabled. Choose `bm25` for full-text search alone or `hybrid` for [integrated embeddings](https://docs.pinecone.io/guides/search/integrated-embedding) and [reciprocal rank fusion](https://docs.pinecone.io/guides/search/reciprocal-rank-fusion). Hybrid uses the hosted `llama-text-embed-v2` model at 512 dimensions. Its score measures rank order. A null individual rank means the clause did not return that sentence in its window.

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
6. Supply the same non-secret mode to the actual service process, then test a review with a different station and a cold wake. Confirm a denied or unavailable search visibly degrades to manual review. Preserve only redacted outputs, the time, the code revision and the change in the editor's decision. Never record the key, connection URL, raw discovery output, private logs or dashboard.

On a hybrid index, repeat the same held-out queries with `DETOUR_PINECONE=bm25` for the text-only comparison. Use the same candidate limit and corpus. No re-seeding is needed. If the gateway rejects document search, treat the integration as unverified. Do not substitute a direct provider request or pass off local results as connected.

For offline regression tests run `python -B -m unittest discover -s tests -p test_gateway.py -v` from the repository root. Python 3.11 or newer is sufficient.
