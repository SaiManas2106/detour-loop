# Unfamiliar station drafts

The [December 28 baseline](https://github.com/SaiManas2106/detour-loop/commit/c33f8f40fa56fdc9fbe03ca8b78e74b1f842599a) saw 145 different questions about the same 22 lines. The next comparison changes the documents and the stations too. These are fictional English editor drafts. There is no live travel data, human feedback or private correspondence in either batch.

## Before scoring

Two separate authors prepared four development stations and five reserved stations. Each station has twelve lines and eight questions, including three questions about absent information. Three answerable questions need one line each and two need two lines each. These are AI-authored challenges. Check for duplicate text and cross-station labels, isolate the answer keys from ranking and keep all questions, even disputed ones. Freeze the scoring logic before opening the reserved group.

Use the same station-specific candidate pool for all methods within a comparison. Order the twelve lines, keep the full list visible, and propose zero to two lines for inspection. Measure both a plain local BM25 baseline and the existing selector. Report any live Pinecone results separately with the actual saved responses. No method receives the expected IDs, explanations, other stations' drafts or volunteer data as search input.

Measure line precision, recall and false suggestions on unsupported requests. Report the exact questions lost relative to both the raw top two and the previous selector. An empty shortlist counts as a miss for every relevant line it omits. A gain in names, numbers or syntax seen in development does not establish a general gain. If the shortlist loses relevant material, preserve a clear route to the original ranking. Search never supplies evidence that equipment is working or changes an operational decision.

## Frozen inputs

SHA-256 over UTF-8 bytes with LF line endings, including the final newline.

| Split | Drafts | Questions | Relevant lines | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| Development | 48 | 32 | 28 | `d5429a3c9c98bbb56c55cdb48fab8991270ac3b4d3b77f842de7e76f12f7436f` |
| Reserved | 60 | 40 | 35 | `d62d69b3f7f2743ef891c142cf2fd067ce4b13f70d77f35aa7901ec9ba6bcfb1` |

## New real notices

Use original public directions, with a second independent reading when available. Run the existing reader before inspecting errors. Compare explicit recommended lift IDs as in [the earlier plan](precision-plan.md). Keep inventories, wayfinding, unnumbered alternatives and outage prose separate. Publish source links, predictions and hashes for verification. Keep unlicensed underlying texts local.

## Development decision

The [new selector](../station_search.py) weights distinctive shared terms within a station and uses the original rank as a preference. It retains full alphanumeric codes, checks for evidence of the requested detail and looks for complementary information in multipart questions. A single connection between two places needs one line. The decision threshold of 53% is a heuristic on weighted in-vocabulary term coverage, never a calibrated probability.

The [32 development cases](../data/wide-dev-scores.json) had 28 relevant links. Pinecone's first two results found 25 with 39 extras. The earlier selector found 17 with two extras. The revised method found 28 with zero extras after inspecting these examples. Local BM25 plus the same revised method also found all 28. No evidence of a hybrid advantage on this split.

We also tried the new method on the older 145 known questions about 22 much shorter drafts. It found 85 of 125 links with 27 extras, compared with 115 and five extras for the prior selector. Keep the existing selector on the original collection. Expose the new method as a separate experiment for richer collections. No hidden switching based on a question's reference answer. Freeze this choice and both implementations before opening the reserved split.

## First run on five reserved stations

The [frozen method](https://github.com/SaiManas2106/detour-loop/commit/4a81abed5653fbf00d62ad07e62e1cf82a813ab4) saw none of the five stations, 60 drafts or 40 questions during development. The [saved responses](../data/wide-test-hits.json) contain all twelve candidates at the station for every question. The [scoring record](../data/wide-test-scores.json) retains every relevant link gained and lost. Two AI authors wrote separate splits, including their own labels. This is a document transfer test with synthetic material, with no passenger or agency validation.

| Ranking and selection | Correct | Extra | Missed | Precision | Recall | Unsupported questions flagged |
|---|---:|---:|---:|---:|---:|---:|
| BM25 first two | 29 | 51 | 6 | 36.25% | 82.86% | 15/15 |
| BM25, earlier filter | 10 | 3 | 25 | 76.92% | 28.57% | 1/15 |
| BM25, station filter | 20 | 4 | 15 | 83.33% | 57.14% | 3/15 |
| Pinecone hybrid first two | 32 | 48 | 3 | 40% | 91.43% | 15/15 |
| Pinecone, earlier filter | 10 | 3 | 25 | 76.92% | 28.57% | 1/15 |
| Pinecone, station filter | 20 | 5 | 15 | 80% | 57.14% | 4/15 |

Pinecone found three more relevant lines than local BM25 in the first two positions. After filtering the two methods tied on recall, with one fewer extra from BM25. The station filter recovered twelve correct links the previous filter missed but lost two of its correct links, `glen08` and `pier11`. It dropped thirteen of the raw top two's correct links and gained one. Only 18 of 25 answerable queries kept at least one relevant line. By station it found 4/7 at Glen, 3/7 at Summit, 3/7 at Pier, 4/7 at Canal and 6/7 at Orchard. It recommended one closed lift when a usable route was requested. Keep the underlying ranking visible. A returned line is never a route recommendation.

Run `python -B tools/wide_eval.py` for the offline comparison. Local BM25 uses case-folded word tokens, k1 of 1.2 and b of 0.75. Both methods always rank all twelve, including zero lexical scores, before applying identical selectors. The permanent first-run record does not change with later fixes.

## Follow-up plan

Test one further revision on 45 separately authored new questions over the same nine stations. Each station has two single-line requests, one two-line request and two unsupported controls. Preserve the earlier recordings. Compare all selectors on exactly the same new responses, count losses and false leads, and distinguish questions about familiar documents from the harder document transfer test above. The new questions are withheld from development until the revision is committed.

The [follow-up selector](../editor_leads.py) excludes explicit unavailability from direction searches, separates specific requests such as delays and cancellations, and scores candidate pairs together. It reproduces all 72 known labels after revision, including the closed-lift regression. Its closure rules are incomplete. Do not rely on suggestions for travel.

Frozen 45-question file SHA-256 `f511b109aea208330a2ace570b8df8c4902325934faf12124b87911802bcb919`. Search-only input SHA-256 `2eb23e140cd7bb2a365080fe32f024347c7b55e0574bc0dfe9a5f663c3ea1095`. The author received the draft sentences with instructions to avoid reading prior questions. All ratings remain AI-authored.

## Follow-up result and release decision

[Fresh questions](../data/hold9.json) · [recorded ranks](../data/hold9-hits.json) · [full comparison](../data/hold9-scores.json) · [frozen revision](https://github.com/SaiManas2106/detour-loop/commit/cbee83f717cc2f4f3c5628010ef0cb9b3c5644ce)

| Same 45 questions | Correct | Extra | Missed | Precision | Recall | Unsupported questions flagged |
|---|---:|---:|---:|---:|---:|---:|
| BM25 first two | 33 | 57 | 3 | 36.67% | 91.67% | 18/18 |
| Pinecone hybrid first two | 34 | 56 | 2 | 37.78% | 94.44% | 18/18 |
| Pinecone, original filter | 8 | 1 | 28 | 88.89% | 22.22% | 1/18 |
| Pinecone, station filter | 18 | 7 | 18 | 72% | 50% | 4/18 |
| Pinecone, paired filter | 19 | 9 | 17 | 67.86% | 52.78% | 4/18 |

The paired filter gained three correct links over the station filter and lost two. Precision fell by 4.14 percentage points. Neither version met the target. Ordering by local BM25 and then using the paired filter yielded the same counts as using hybrid ranks. The additional hybrid hit before selection is weak evidence on a small sample. Do not claim that embeddings beat lexical search generally.

The first two hybrid results contained at least one relevant line on **27 of 27** answerable questions. The paired filter did so on **15 of 27**. For example, “loose change” needs the coin machine, even though a bank card is also in the question. A response about in-person renewal cannot rely on the online deadline. These failures are retained.

**Product decision.** Show the ranked leads by default with a warning that they can be unrelated. Keep all twelve lines and offer a separate, explicitly experimental comparison. Search cannot approve a route, resolve a conflict or change an editorial decision. Run `python -B tools/followup.py` offline to reproduce the scores. No scoring method sees the answer key. These tests measure draft selection, a different task from extracting lift IDs.
