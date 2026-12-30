# Does the second lift reach the platform?

At the fictional Forge station, one search result gets a passenger to the ticket hall. The next one points back to the entrance. The third names the lift that finishes the journey. An editor needs to decide when the directions are complete and when to ask for another source.

## Try the decision

Run `python -B tools/staged_review.py` at the repository root and open `artifacts/Evidence-desk.html`. The same tool is available from the [private desk](http://127.0.0.1:8765/evidence) when running `python app.py`. Both versions work without cloud access. The [public guided tour](https://saimanas2106.github.io/detour-loop/demo/#decision) has a separate short exercise.

1. In **Two lifts**, select the direction to the ticket hall. Choose **Next two**, select the second lift and cite both lines. Compare your selection with the reference.
2. Select **Next question**. In **Adult fare**, try to find the price. Even a high-ranked line about a ticket can leave the fare unknown. Open the full draft before recording that evidence is missing. If uncertain, mark the question for a second review. No message is sent.
3. Use **Last bus** to see a fact ranked sixth. Switch the order to compare with local word search and draft order. Changing the question, order or selection clears the previous result.
4. Choose **Use my draft** to check your own copy locally. Enter one instruction per line. The browser uses BM25 word matching, with no live Pinecone call or reference answers. A search with no shared words opens every line in draft order. Blank lines retain their positions in citations. A downloaded note includes the question, draft name, selected text, original line numbers, review decision and number of lines shown. Keep the file private. Editing any input clears the active note. Only a person can judge whether their own citations are sufficient.

![The two top-ranked draft lines at Forge fail to complete the journey](staged-review.png)

## Reading less can mean clicking more

We [fixed the comparison before calculating it](https://github.com/SaiManas2106/detour-loop/commit/b059710). All 85 questions and 108 fictional lines across nine stations were already available. Compare the same [recorded Pinecone rankings](unfamiliar-drafts.md) with local BM25 and original draft order. Each question starts with two lines. A simulated reader recognizes every gap perfectly. They expand until all reference lines are present or until they exhaust the draft. An expansion is one press to expose more lines. The simulation does not count the time to read, decide, cite, scroll or switch questions.

| Initial order and expansion policy | Earlier 40 · lines | Expansions | Follow-up 45 · lines | Expansions |
|---|---:|---:|---:|---:|
| Pinecone, two more at a time | 238 | 79 | 274 | 92 |
| Pinecone, open the rest at a gap | 260 | 18 | 290 | 20 |
| Local BM25, two more at a time | 252 | 86 | 276 | 93 |
| Local BM25, open the rest at a gap | 290 | 21 | 300 | 21 |
| Draft order, two more at a time | 362 | 141 | 438 | 174 |
| Draft order, open the rest at a gap | 440 | 36 | 520 | 43 |
| Always open all twelve initially | 480 | 0 | 540 | 0 |

Across both batches, opening pairs in Pinecone order exposed **38 fewer lines and required 133 more expansions** than opening the rest at the first gap. Under a simple equal-cost-per-line model the advantage disappears when one expansion takes more than 38/133 of the time to read a line. No such time has been measured. The desk offers both controls.

**The main source of work was missing information.** The 33 unanswered questions accounted for 396 of 512 lines in the paired simulation. Stopping at two Pinecone lines would leave five of 52 answerable questions incomplete. Reading every line every time removes the difference between methods. No ranking is allowed to decide what proves a claim.

The [calculation](../tools/staged_review.py) also removes each of the 71 reference lines once from its corresponding question, leaving eleven lines. All 71 constructed withdrawals exhausted the surviving list without recovering the full original references in each ranking. This is a check on the scoring logic. It does not show that an editor would notice the missing evidence. These examples reuse the original labels and ranking order and give no evidence of accuracy on new operators.

Run `python -B tools/staged_review.py --check` to verify the offline export. With Playwright and Chromium, `node tools/check_staged_review.cjs` checks all 255 question and order combinations against the simulated counts. The [separate volunteer experiment](timed-review.md) keeps its original design.
