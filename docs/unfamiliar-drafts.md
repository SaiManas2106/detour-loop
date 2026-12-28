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
