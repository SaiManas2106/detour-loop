# Which sentences deserve an editor's attention?

At the second snapshot of each historical example, the reviewer read the visible advisory descriptions and labeled the [22 synthetic draft lines](../data/bulletins.json) before computing retrieval scores. A positive means the editor should inspect the sentence. It does not establish that the draft is incorrect or that a route is unavailable.

| Scenario | Review IDs | Rationale |
|---|---|---|
| Maverick | m01, m03, m05 | Lewis Courtyard and the busway are named. The shorter “courtyard lift” reference deserves a check. |
| Wonderland | w01, w03 | Closures name 703 and 701. The sample contains no closure for 702. A general request to keep an entrance clear is unrelated. |
| Assembly | a01, a03, a04 | Revolution Drive and 716 are explicit. The south-end paid-lobby description could refer to the affected path. |
| Quincy Adams | q01, q03 | The garage lift wording could refer to either affected facility. |
| Chinatown | c01, c03 | The Franklin Street exit and 891 are implicated. Boarding via 922 and the Tufts transfer describe a different movement. |

Other IDs are controls. The ambiguous review examples are a04, m05 and q03. Labeling them as candidates favors checking a plausible link when the editor lacks a precise identifier. The [archive extracts](sources.md) are based on data provided by MassDOT. All five scenarios are development examples. This is separate from the held-out advisory assessment.

## Results on December 28, 2026

| Selection method | Found among 12 review lines | Flagged among 10 controls | Missed IDs |
|---|---:|---:|---|
| Literal lift number | 6 | 0 | a01, a04, c01, m01, m05, q03 |
| Number or curated place alias | 10 | 0 | a04, m05 |
| Same rules plus [Pinecone full-text top two](../data/bm25.json) | 10 | 0 | a04, m05 |
| Same rules plus [Pinecone hybrid top two](../data/live.json) | 10 | 0 | a04, m05 |

The curated aliases capture all nine unambiguous positives and one ambiguous one. The two remaining descriptions might also be covered by adding manually verified place aliases. Any gain from semantic search must be weighed against extra review work. These examples share vocabulary with the implementation and cannot establish generalization, field accuracy or time saved.

The two Sprite runs tied the alias baseline on the predefined five queries. They added no correct or incorrect review lines. This is a union with the rules, not a score for Pinecone on its own. The rule and the top-two cutoff stayed fixed after seeing the results.

Across the other observation times, search can still change the queue. At Maverick at 05:02:02 the connector suggested m05, an unnumbered courtyard reference. The only visible outage was for 965. At 05:05 two more explicit examples ranked higher and m05 fell out. At Chinatown the search also surfaced a boarding sentence even though the affected instruction concerned the exit. These observations show why the agent must separate a suggestion from a hold. Neither is additional benchmark evidence.

## Reproduce

Run `python -B tools/retrieve.py` from the repository root. The default checks the [recorded result](../data/retrieval.json) without provider calls, even if a connector is configured. The script pins draft contents and case times. The explicit `--write` flag replaces the offline record. Review any input changes before updating the labels.

After private [connector verification](connector.md) and authorization, use `python3 tools/retrieve.py --live` inside the Sprite. The environment variable `DETOUR_PINECONE` selects `bm25` or `hybrid`. Each run sends five searches using only the contemporaneous active headers. Compare both modes against the same hybrid index without reseeding. The top two ranks overall are added to the deterministic candidates, so a duplicate consumes one rank. Report gained IDs and extra false positives. A search failure aborts the comparison. Live JSON goes to standard output and never changes the offline record.
