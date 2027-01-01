# Detour Loop in one minute

Detour Loop helps transit editors catch directions that send riders from one broken elevator to another. It runs on a Fly.io Sprite, finds related draft lines through the Pinecone connector and reopens the review when a repair estimate expires.

[Try the one-minute review](https://saimanas2106.github.io/detour-loop/demo/#minute) · [Watch the 90-second demo](https://saimanas2106.github.io/detour-loop/demo/#watch) · [Verify the numbers](https://saimanas2106.github.io/detour-loop/verify/) · [Code](https://github.com/SaiManas2106/detour-loop) · [Recorded Sprite run](verification.md#what-ran-on-the-sprite)

**You’re editing the next station update.** A rider at Maverick needs a step-free exit. The notice for elevator 965 sends them to 966. The notice for 966 sends them back. The two Boston notices are historical. The draft is fictional. If the link opens the overview, choose **Try the one-minute review**.

| Step | What to do | What to look for |
|---|---|---|
| Draft | Choose any lines to pause, then **Compare with Detour Loop**. | A lift number search catches the busway sentence. It misses Lewis Courtyard. |
| Evidence | Compare your choices with the agent’s, then **Mark reviewed at 05:05**. | The original heading in alert 695484 links Lewis Courtyard to 966. A separate Pinecone match needs a human check. |
| Deadline | **Advance one second** from 07:02:23. | At 07:02:24 the review reopens. Neither alert changed. A repair estimate alone cannot confirm service. |
| Impact | **See the 10:15 update** and choose **Verify counts**. | The first edit appeared at 10:13:55. Waiting for new wording would have delayed the review by 3 h 11 min 31 s. |

**What would change for a transit desk?** Editors see the directions to pause and get another prompt when their evidence expires. Across 12,348 Boston alerts the local replay kept 885 checks and avoided 358 obsolete reminders compared with keeping every deadline. [Compare the methods](competition-review.md#see-the-decision-change-in-one-minute). Staff time saved is unmeasured.

## Follow one sentence across the shift

Choose **Pinecone + Sprite · Trace copies** on the Impact screen. Pinecone retrieved lines for the entrance and fare desk. The Sprite remembered which copies cited them across a program restart.

- **Withdraw entrance line**. The poster and helpline reopen. The transfer card and platform reminder stay unchanged. Choose **Restore the wording**. The editor still needs to check both copies.
- **Reset both lines**, then **Withdraw fare line**. None of the four copies cited the fare desk, so no review reopens. Both outcomes replay recorded citations.

**Why do the two screens show different Pinecone scores?** Each exercise uses a different set of questions about fictional drafts. We count an answerable question as covered when the first two results include every required line.

| Exercise | Pinecone | Local word search | Questions with no answer in the draft |
|---|---:|---:|---:|
| [Trace copies · 60 questions](boston-shift.md) | 38 of 40 | 23 of 40 | 20 |
| [Compare search · 85 questions](https://saimanas2106.github.io/detour-loop/verify/#search) | 47 of 52 | 43 of 52 | 33 |

Search returned suggestions even when the answer was missing. The editor still needs to check the source. Keep these coverage results separate from lift detection precision.

## Explore the evidence at your own pace

**Can we answer a rider’s question?** [Try a missing fact](https://saimanas2106.github.io/detour-loop/demo/#facts). N59 retrieves a busway elevator but gives no cabin dimensions. Choose **Ask the operator for a missing fact**, then use **Next example** to find a voucher expiry elsewhere in the draft. [Check the local rules and published FAQ comparison](evidence-check.md).

**Can we reuse a sentence after the source changes?** [Follow the entrance line](https://saimanas2106.github.io/detour-loop/demo/#shift). Compare full text with meaning, withdraw the line and restore it. The poster and helpline still need review. The Sprite remembered the four copies across a program restart. [Inspect all 60 new questions](boston-shift.md) or run `node tools/recount_shift.cjs` to check the comparison.

**Can a local bus rule answer an express fare question?** [Split the voucher question](https://saimanas2106.github.io/detour-loop/demo/#split), withdraw the express rule and restore it. Only the fare needs another look. On [20 new questions about familiar fictional drafts](witness-review.md), Pinecone’s semantic search found both lines for 14 of 15 fully answerable questions, up from 8 using the whole question. It used two searches instead of one and kept two reading slots. It also offered a line for every missing fact. Run `python -B tools/witness_review.py W07 --withdraw marsh07` to try the handoff.

**What did Pinecone and the Sprite each contribute?** [Try a separate, fictional shift](https://saimanas2106.github.io/detour-loop/citations/). Ask for the last boat. Pinecone’s full-text pair misses the ferry. Meaning and hybrid both find it. Withdraw the departure after a program restart. The two answers that cited it reopen without a new search. [Inspect the five-query run](citations.md).

**Check the evidence yourself.** Run `node tools/recount.cjs` in a clean download. This separate calculation checks 66 public files without importing the app. Add `--build` for the offline viewer. [How to check the records](verification.md#recount-the-results-without-running-the-app).

| What would change your mind? | Check the result in your browser |
|---|---|
| Would a text search be enough? | [Compare a draft with its alert](https://saimanas2106.github.io/detour-loop/demo/#shortlist). Numbers find 6 of 9 clear lines, keywords find 8 and numbers plus local places find all 9. [Check the five cases](shortlist.md). |
| Would waiting for a new alert work? | [Read both exit instructions](https://saimanas2106.github.io/detour-loop/verify/#boston), then [inspect a cancelled reminder](https://saimanas2106.github.io/detour-loop/verify/#reminders). |
| Did search change the decision? | [Exclude ambiguous lines](https://saimanas2106.github.io/detour-loop/verify/#drafts). Then [compare Glen with Forge](https://saimanas2106.github.io/detour-loop/verify/#search) at two, three and nine lines. |
| How far do these results travel? | [Inspect one of 268 revisited passages](https://saimanas2106.github.io/detour-loop/verify/#languages). [Recalculate the engine medians](https://saimanas2106.github.io/detour-loop/verify/#speed) separately from staff time. |

**Would a simpler tool work?** [Try the hardest questions](judge-questions.md). The [local reader comparison](number-search.md) changes direction when repeated Boston revisions are grouped. The reader and equipment-word rule matched both roles on 270 and 267 of 276 versions respectively. They matched every version for 124 and 125 of 130 alerts. This separate experiment uses familiar material.

## Inspect the four recorded Sprite checkpoints

[Open Boston](https://saimanas2106.github.io/detour-loop/demo/#boston). The one-second transition above is a [separate local check](between-checks.md) between the second and third observations. The editor decides what goes out.

| Select in Boston | What the editor sees | What the Sprite did |
|---|---|---|
| **05:02** | One notice sends riders from elevator 965 to 966. Verify that fallback. | Searched Pinecone. |
| **05:05** | The second sends them back. Choose **Review the 2 flagged lines** and **Mark reviewed**. Both holds remain. | Searched again and held two lines. |
| **08:00** | Select **Advance to 08:00**. No alert has changed, yet both estimates have expired. The earlier mark stays with 05:05. | Skipped the search and kept both lines under review. |
| **10:15** | Both revised notices mention a shuttle at Wood Island. Verify that option before rewriting either line. | Reused the ranking and kept the two decisions with the editor. |

Open [Evidence](https://saimanas2106.github.io/detour-loop/demo/#evidence) and choose **Add Pinecone ranks**. A local rule using the recorded ranking surfaces the courtyard reference. The two holds still come from the notices. In [Impact](https://saimanas2106.github.io/detour-loop/demo/#impact), the first reading list fell from 22 to 12 lines across 5 fictional drafts. It retained every originally labeled line. A simple rule tied. Stricter labels leave 9 clear lines and 3 extra lines.

**Let the judge make the next decision.** [Would you reuse lift 858?](https://saimanas2106.github.io/detour-loop/demo/#heading) Choose an action, reveal the original heading, then select **Body only**. Watch what disappears while the number stays the same. This local experiment uses paraphrases of one historical alert and an example draft.

**Optional stress tests.** In [Busan](https://saimanas2106.github.io/detour-loop/demo/#busan), select **Both lifts**. The failures are simulated against real plans with 84 reciprocal pairs across 74 station names in 932 records. In [Try an edit](https://saimanas2106.github.io/detour-loop/demo/#edit), rewrite a direction as a warning. One direction still needs review.

Practice marks are local to the page. Return to 05:05 to check the original mark. Reload to clear it. The [local desk test](review-marks.md) separately checks what the actual database remembers.

**What happened between checkpoints?** [Try the local watch](between-checks.md). The first shuttle update arrived 14 seconds before the second. Across the same 5 selected histories, 4,246 of 4,269 simulated checks had unchanged evidence. The watch retained the mark each time and rejected 18 stale saves. This exercise runs without search. It is separate from the 20 recorded Sprite observations.

**Why check at 08:00?** The [Maverick timeline](review-clock.md) shows a **3 h 11 min 31 s** gap from expiry at 07:02:24 to the first update at 10:13:55. At 08:00 the old estimate can no longer support the draft. The editor still needs confirmation.

At 10:15, select **Compare 12,348 Boston alerts**. [Change the year](https://saimanas2106.github.io/detour-loop/demo/#timing) and compare the same source updates under three reminder policies. The 08:00 checkpoint belongs to the demo. The archive establishes when the estimates expired and the first revision appeared.

## What was measured?

| Question | Evidence | Interpretation |
|---|---|---|
| Did the connector run? | [Trace](../data/sprite-trace.json) · 20 observations, 11 searches, 3 reuses, 6 skips. The private rerun matched 62 ranks and scores. | The public demo replays these results locally. |
| No deadline and no loop? | [Check Back Bay](editor-value.md). In a local replay of 571 alerts without end times, 34 links involved 26 earlier notices. Of these links, 13 went one way. | A lift-number index found exactly the same pairs. A withdrawn alert cannot confirm a working lift. |
| Why revisit an unchanged notice? | [Review marks](review-marks.md) · Publication changes accounted for 10 of 15 transitions. Expiring estimates accounted for the other 5. The desk rejected 30 attempts to save older marks against later versions. | Selected historical incidents. The persistence test used an isolated local database with recorded ranks. |
| Would a reminder work? | [Boston replay](review-clock.md#why-cancel-reminders) · Across 12,348 alerts the queue kept all 885 checks triggered by time alone. Keeping every announced deadline would add 358 obsolete reminders. | A calendar with equivalent cancellation rules could match this. The test measures prompts in a local replay. |
| What does Pinecone add in two lines? | [Compare the same questions](editor-briefing.md) · All facts were visible for 47 of 52 with Pinecone and 43 with local BM25. Only Pinecone covered 5, only BM25 covered 1. | Fictional drafts. Neither pair covered 4. Another 33 had no answer in the draft. |
| What if two readings conflict? | [Try lift 901](https://saimanas2106.github.io/detour-loop/briefing/) · The same alert produced an alternative and a closure for the same ID. The local comparison flagged 8 of 14 source events across 77 language views. | Designed after seeing these errors. It misses shared mistakes. The operator’s wording and the model’s readings are separate. |
| What if search fails? | [Offline recovery test](search-recovery.md) · 12 holds and 22 rechecks survived. All 22 retries restored the results. The desk rejected 22 stale review attempts. | At the five conflicts the shortlist fell from 12 to 10. Two ambiguous descriptions still needed manual review. |
| Why preserve the alert heading? | [Reveal the missing heading](field-loss.md) · In 110 historical revisions, body-only copies preserved all 51 passenger links but lost 96 of 100 specific draft warnings. | Controlled copying experiment at one familiar operator. The original source and the draft both matter. |
| Does the demo cover other languages? | [Language replay](https://saimanas2106.github.io/detour-loop/demo/#languages) · 268 passages in 13 languages over 16 rounds. Agreement on three labels went from 128 to 226. | Retrospective comparison with AI-assisted labels. |
| Did processing get faster? | [Six pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) · median 119.86 to 4.76 seconds on one laptop. All 8,664 hourly checks matched. | Engine runtime only. Staff time saved is unmeasured. |
| Should an editor open more lines in pairs? | [Simulation](staged-review.md) · On 85 fictional questions, opening pairs exposed 512 lines in 171 expansions. Opening the rest at the first gap exposed 550 lines in 38 expansions. | Both assume perfect gap recognition. Fewer lines required more actions. |
| Which previous directions disappeared? | [Revision check](revision-check.md) · 36 of 39 removed recommendations identified across comparable pairs. 4 identity changes reviewed separately. | [Try the separate exercise](https://saimanas2106.github.io/detour-loop/changes/). Historical IDs prompt review and never establish current status. |
| Did the lift change or did its row move? | [Buenos Aires](board-review.md) · 69 of 115 lifts moved rows. Comparing by position suggested 13 status changes. Matching printed IDs within stations found 1. | Two historical reports. The local comparison keeps 16 continuing stops visible. No reopening is inferred. |
| Is an empty change list a clear desk? | [Next shift](shift-review.md) · In the next pair, 12 apparent changes by row became 0 by ID. Editors still had 16 flagged references in 12 station notes and 99 further route checks. | A third download from the same operator. These are counts for example drafts. Every reference stays under review. |
| Can it transfer? | [Transfer check](numbered-validation.md) · Original 205 passages in 14 languages plus two Charlotte alerts, four Rouen alerts, an Aichi schedule and a Naoetsu restriction. Of 213 passages, 14 qualified at 8 unfamiliar operators. None named a replacement lift. | 95% precision at unchanged recall on unseen agencies is unproven. Both readers missed three Rouen closure codes and the Naoetsu staff instruction. |

The [Boston revision sample](revision-check-plan.md) contains 276 versions of 130 alerts. Both releases found 167 of 170 passenger links. All positive descriptions overlapped prior material. Keep this sample separate from the language replay and the operator panel.

[Try an editorial decision](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Explore 85 practice questions](second-look.md) · [Simulate editor capacity](https://saimanas2106.github.io/detour-loop/window/) · [Verify the claims](../tools/entry_check.py)

These historical cases support editorial review. No live routing, equipment guarantee or automated publication.
