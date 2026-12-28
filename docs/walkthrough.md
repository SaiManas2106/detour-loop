# Detour Loop | 76-second walkthrough

This silent demonstration follows a bulletin editor using the local review desk. The notices are historical. The draft bulletin and three-lift test are invented. The search counts come from a recorded private Fly.io Sprite run.

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). Independent editorial review only. No live travel guidance.

Section headings give elapsed video times. Times inside the replay are local to Boston.

## 00:00 · Maverick · Boston · Feb 6, 2026

Two notices. One circular detour. Would you publish this step-free detour? Each notice points to the other unavailable lift.

At 05:05, the diagram shows two arrows pointing in opposite directions between lifts 965 and 966. Both are listed as unavailable.

## 00:05 · Maverick · 05:05

Read the two exit instructions. The first points to lift 966. The second sends you back to 965.

The desk highlights 966 in notice #695483 and 965 in notice #695484.

## 00:09 · Maverick · draft review

Hold the two affected lines. Catch “Lewis Courtyard” as well as lift 965. Leave the Blue Line sentence alone.

The editor reveals unmatched lines. The sentence about the Blue Line appears between two holds, one matched by place and the other by lift ID.

## 00:14 · Maverick · editor action

Mark it reviewed. The decision applies only to this version.

The button changes from **Mark reviewed** to **Undo review**. The decision stays on the local desk. Nothing is published.

## 00:17 · Maverick · 08:00

The estimates expire. Has service resumed? The notices can’t tell us. Review reopens.

Both time windows have elapsed. The arrows disappear and the diagram asks for evidence.

## 00:21 · Maverick · 10:15

The notices add a shuttle. Both revised notices mention Wood Island. The agent quotes the update for a human to check.

The source panel quotes the revised text and lists both notice IDs so the editor can check the evidence before reusing it.

## 00:26 · Wonderland · separate incident

What about lift 702? This third option stays visible. Its availability remains unverified.

Lifts 701 and 703 point to each other. The diagram asks the editor to check lift 702 separately.

## 00:30 · Test notices · before

Try a three-lift loop. Lift 403 points back to 401. Try editing that instruction.

The sample wording “To exit, use elevator 401.” completes the cycle 401 → 402 → 403 → 401.

## 00:34 · Test notices · after

A warning breaks the loop. “Do not use” removes one link. Two other instructions still need review.

The new wording “Do not use elevator 401.” removes 403 → 401. The remaining links are 401 → 402 and 402 → 403.

## 00:39 · Fly.io Sprite · recorded run

11 searches on a private Sprite. The Pinecone connector ranks draft lines for review. Only the notices can establish a conflict.

Across five stations, the [recorded trace](../data/sprite-trace.json) shows 20 observations, with 11 searches, three cache hits and six idle observations.

## 00:45 · 2023 archive · first run

24 of 25 links. No extra flags. A simple number search with time checks tied the agent. Both missed the same instruction.

The [original results](../data/confirmation-results.json) cover 32 selected pairs from 2023 labeled in a separate AI pass. Lift numbers alone produced 15 extra flags. Both time-aware methods produced zero.

## 00:52 · Kendall/MIT · same case retested

The clue was in the heading. The fix finds lift 757. In Test notices, you can inspect and correct each detected reference.

On a rerun of Y23-24, the heading of notice #516535 supplies the missing 756 → 757 reference. Timing remains unresolved. At 00:56 the editor opens **Review detected IDs** to inspect the two links.

## 00:59 · Pinecone rankings · two sample drafts

The two leading hits repeated lines the editor could already match. The unnumbered descriptions of the courtyard lift at Maverick and the paid lobby at Assembly fell from second to third place. The original shortlist surfaced ten of twelve lines labeled for review.

## 01:04 · Revised shortlist

Keep one unnumbered lift description in view when both leading results duplicate existing matches and the sources conflict. The revised list surfaces all twelve relevant lines from twenty-two invented sentences at five stations. A simple local rule ties this result. A suggestion asks a question. It cannot authorize a hold. Choose Impact to challenge three ambiguous labels.

## 01:10 · Hourly archive replay

Reusing the text reading while recomputing the time windows produced the same output at all 8,664 hourly checks. In six paired laptop runs, median engine time fell from 119.86 to 4.76 seconds. It took 619 fresh parses for 479,383 eligible readings. Editor time and cost savings remain unmeasured.

## Optional 21-second search walkthrough

Run `node tools/film.cjs --search` to create `artifacts/Detour-Loop-search.mp4` separately. It uses the same local setup as the main walkthrough. The [screen captures](station-search.png) show actual recorded rankings and the [editing exercise](draft-trial.png) works offline.

| Time | What to notice |
|---|---|
| 00:00 | The first result at the fictional Summit station mentions the right platform but describes a closed lift. |
| 00:05 | The revised filter now finds the ramp in this known example. |
| 00:10 | On 45 new questions, filtering kept 19 of 36 relevant lines. The first two results contained 34 and included 56 unrelated lines. |
| 00:16 | Entering `covered ramp beside the bakery` brings the ramp up in the local word search. An editor can still review the other lines. |

Both clips are silent. No video or public submission is required to reproduce the [underlying measurement](unfamiliar-drafts.md).
