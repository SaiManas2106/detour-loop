# Detour Loop in one minute

Detour Loop is a personal agent for transit bulletin editors that spots when one broken elevator’s detour sends passengers to another broken elevator. It runs on a Fly Sprite and uses the Pinecone Sprites connector to find draft lines for an editor to check before publication.

[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/) · [Code](https://github.com/SaiManas2106/detour-loop) · [Private run evidence](verification.md)

1. **Boston** · Compare 05:02 with 05:05. Hold the two directions that point from 965 to 966 and back. Advance to 08:00. An expired estimate does not confirm that service resumed.
2. **Busan** · Select **Both lifts**. These are real contingency plans tested with simulated failures. The source contains 84 reciprocal pairs across 74 station names in 932 records.
3. **Try an edit** · Rewrite a direction as a warning. The loop disappears, but one direction still needs review.
4. **Evidence** · Add the recorded Pinecone ranks. A search result can suggest another line to inspect. The notices determine whether the instructions conflict.
5. **Impact** · Across 5 fictional drafts, the first reading list went from 22 lines to 12. It retained all 12 originally labeled lines. A simple rule tied. Stricter labels leave 9 clear lines and 3 extra lines.

## What was measured?

| Question | Evidence | Interpretation |
|---|---|---|
| Did the connector run? | [Trace](../data/sprite-trace.json) · 20 observations, 11 searches, 3 reuses, 6 skips. The private rerun matched 62 ranks and scores. | The public demo replays these results locally. |
| Why preserve the alert heading? | [Reveal the missing heading](field-loss.md) · In 110 historical revisions, body-only copies preserved all 51 passenger links but lost 96 of 100 specific draft warnings. | Controlled copying experiment at one familiar operator. The original source and the draft both matter. |
| Does the demo cover other languages? | [Language replay](https://saimanas2106.github.io/detour-loop/demo/#languages) · 268 passages in 13 languages over 16 rounds. Agreement on three labels went from 128 to 226. | Retrospective comparison with AI-assisted labels. |
| Did processing get faster? | [Six pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) · median 119.86 to 4.76 seconds on one laptop. All 8,664 hourly checks matched. | Engine runtime only. Staff time saved is unmeasured. |
| Should an editor open more lines in pairs? | [Simulation](staged-review.md) · On 85 fictional questions, opening pairs exposed 512 lines in 171 expansions. Opening the rest at the first gap exposed 550 lines in 38 expansions. | Both assume perfect gap recognition. Fewer lines required more actions. |
| Which previous directions disappeared? | [Revision check](revision-check.md) · 36 of 39 removed recommendations identified across comparable pairs. 4 identity changes reviewed separately. | [Try the separate exercise](https://saimanas2106.github.io/detour-loop/changes/). Historical IDs prompt review and never establish current status. |
| Did the lift change or did its row move? | [Buenos Aires](board-review.md) · 69 of 115 lifts moved rows. Comparing by position suggested 13 status changes. Matching printed IDs within stations found 1. | Two historical reports. The local comparison keeps 16 continuing stops visible. No reopening is inferred. |
| Is an empty change list a clear desk? | [Next shift](shift-review.md) · In the next pair, 12 apparent changes by row became 0 by ID. Editors still had 16 flagged references in 12 station notes and 99 further route checks. | A third download from the same operator. These are counts for example drafts. Every reference stays under review. |
| Can it transfer? | [Transfer check](numbered-validation.md) · Original 205 passages in 14 languages plus two Charlotte and four Rouen alerts. Across all three groups, 12 eligible passages at 6 unfamiliar operators. None named a replacement lift. | 95% precision at unchanged recall on unseen agencies is unproven. The reader also missed all three printed closure codes in Rouen. |

The [Boston revision sample](revision-check-plan.md) contains 276 versions of 130 alerts. Both releases found 167 of 170 passenger links. All positive descriptions overlapped prior material. Keep this sample separate from the language replay and the operator panel.

[Try an editorial decision](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Explore 85 practice questions](second-look.md) · [Simulate editor capacity](https://saimanas2106.github.io/detour-loop/window/) · [Verify the claims](../tools/entry_check.py)

These historical cases support editorial review. No live routing, equipment guarantee or automated publication.
