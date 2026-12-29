# How much evidence should the editor open first?

[Plan](review-depth-plan.md) · [Every result and missing line](../data/review-depth.json) · [Recorded searches](unfamiliar-drafts.md) · [Phone layout](review-depth-mobile.png)

An editor at the fictional Forge station must explain how to reach platform 4. The first suggestion takes a passenger from Canal Road to the ticket hall by lift C. The second sends them back towards the entrance. **The instruction for lift D is third.** Copying the first two results leaves someone in the hall.

Run `python -B tools/replay.py`, open `artifacts/Detour-Loop.html` and choose **Quick tour → Find the missing step**. Press **Show a third line**. Then switch **First review** to **Combine both pairs**. Finally select **Try a missing fact**. No line in the draft supplies the adult fare. A human must ask for it.

Before treating 23 fewer suggestions as a gain, open **What if I open the rest?** The [follow-up comparison](evidence-trial.md) includes lines read when an answer is incomplete or missing. A separate private exercise measures whether a reader recognizes the gap.

![The first two search results at Forge omit lift D, which the recorded search ranked third](review-depth.png)

## What changes in the queue?

On the 45 follow-up questions, opening a third line every time brings in two missing facts and 43 unrelated results. Combining the first two Pinecone results and the first two local word matches recovered the same two facts with 22 extra lines. It opened **112 instead of 135 lines** for the same coverage, a 17% reduction in lines initially presented. The editor would still need to verify the result and could open the full text.

A simpler comparison matters. Take the combined list length for each question and open that many results in the original Pinecone order. This **tied the combined list on both sets**, including which questions were complete, despite selecting different lines on 12 questions per set. The evidence supports varying the amount opened on these examples. It does not establish a ranking advantage from blending search engines.

### Follow-up questions at nine stations

Of 45 questions, 27 have an answer and 18 do not. Complete means every required line appears in the list. Other lines include all results returned for questions with no answer.

| First review | Total lines | Required | Other | Complete | Partial | Missed | Lines for 18 unanswered |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pinecone, two | 90 | 34 | 56 | 25 | 2 | 0 | 36 |
| Local BM25, two | 90 | 33 | 57 | 24 | 3 | 0 | 36 |
| Pinecone, three | 135 | 36 | 99 | 27 | 0 | 0 | 54 |
| Both pairs, duplicates removed | 112 | 36 | 76 | 27 | 0 | 0 | 43 |
| Pinecone, same size per question | 112 | 36 | 76 | 27 | 0 | 0 | 43 |
| All twelve | 540 | 36 | 504 | 27 | 0 | 0 | 216 |

### Earlier questions at five originally reserved stations

Of 40 questions, 25 have an answer and 15 do not. **Two answers are still incomplete** with three results, the combined list or its control. At Glen the instruction about the last departures from 21:00 ranks sixth. At Pier the second required line about fares ranks fourth. The full text remains available from each example.

| First review | Total lines | Required | Other | Complete | Partial | Missed | Lines for 15 unanswered |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pinecone, two | 80 | 32 | 48 | 22 | 3 | 0 | 30 |
| Local BM25, two | 80 | 29 | 51 | 19 | 5 | 1 | 30 |
| Pinecone, three | 120 | 33 | 87 | 23 | 2 | 0 | 45 |
| Both pairs, duplicates removed | 97 | 33 | 64 | 23 | 2 | 0 | 38 |
| Pinecone, same size per question | 97 | 33 | 64 | 23 | 2 | 0 | 38 |
| All twelve | 480 | 35 | 445 | 25 | 0 | 0 | 180 |

## What this measures

These are fictional editor tasks with recorded Pinecone connector rankings. The [earlier](../data/wide-test.json) and [follow-up](../data/hold9.json) questions and results were already known. The sets share station documents. Each station has twelve lines. The 32 development questions are excluded.

[Reproduce the counts](../tools/review_depth.py) with `python -B tools/review_depth.py`. The script checks the earlier scores, recomputes BM25 with the original tie order, and builds each list before scoring it against the reference key. One or two lines may be required. The demonstration reveals omitted answers from the key so the viewer can audit the ranking. The live editor has no answer key. Neither the absence of a match nor a high rank authorizes a travel instruction.

No volunteer timing or decision quality follows from these counts. Measure those separately by comparing full-text review and assisted review on different, balanced tasks. Record correct holds, unnecessary holds, overlooked conflicts and active time per correct decision. Keep unanswered questions in that exercise. A shorter list is only useful if editors can still catch mistakes.
