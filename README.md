# Detour Loop

**Two broken elevators. Each notice sends riders to the other one.**

At Boston’s Maverick station, passengers following the posted directions would go from elevator 965 to 966 and back. Detour Loop helps transit editors pause the affected instructions and catch the moment they need another review. The editor decides what to publish.

[**Watch the 90-second demo**](https://saimanas2106.github.io/detour-loop/demo/#watch) · [**Try the one-minute review →**](https://saimanas2106.github.io/detour-loop/demo/#minute) · [Verify the numbers](https://saimanas2106.github.io/detour-loop/verify/) · [Judge’s guide](docs/entry-evidence.md) · [Sprite run](docs/verification.md)

[![Watch the captioned 90-second demo of the elevator detour at Maverick station](docs/demo-poster.svg)](https://saimanas2106.github.io/detour-loop/demo/#watch)

### Check the film’s results

| In the demo | What we measured | Try it |
|---|---|---|
| 00:39 · Boston | **28.8% fewer reminders**. Rescheduling kept all 885 due checks and removed 358 obsolete reminders in a historical replay. | [Compare schedules](https://saimanas2106.github.io/detour-loop/demo/#timing) |
| 00:51 · Pinecone | Both methods found exit E14. Pinecone also found entrance E12. Across the 40 answerable questions on familiar fictional drafts, Pinecone returned every required line in two results for **38 of 40**, versus **23 of 40** for local word search. Both returned suggestions on the other 20 questions, which lacked answers. | [Inspect Brook Lane](https://saimanas2106.github.io/detour-loop/demo/#brook) |
| 01:07 · Fly.io Sprite | After the program restarted on the same Sprite with search disabled, withdrawing one line reopened **2 of 4 copies**. Restoring the wording left both reviews open. | [Withdraw the entrance line](https://saimanas2106.github.io/detour-loop/demo/#copies) |

## Try the decision in one minute

[Open Maverick at 05:05](https://saimanas2106.github.io/detour-loop/demo/#minute). The notices are historical, the draft is fictional and the browser replays recorded results. No sign-in. Reload to clear your choices.

1. **Draft.** The number search caught elevator 965. Which other sentence would you pause? Choose **Compare with Detour Loop**.
2. **Evidence.** Compare your choices with the agent’s. The alert heading connects Lewis Courtyard to elevator 966 even though the draft omits the number. A separate Pinecone match needs a human check.
3. **Deadline.** Choose **Mark reviewed at 05:05**, then **Advance one second**. At 07:02:24, both estimates expire. The review reopens even though neither notice has changed.
4. **Impact.** Choose **See the 10:15 update**. Both notices now mention a shuttle. Check the route before rewriting the draft. Select **Verify counts** to recompute the comparison.

**Why that second matters.** Both estimates expired at 07:02:24. The first edit came at 10:13:55. If the editor waited for new wording, the warning would come [3 hours, 11 minutes and 31 seconds later](https://saimanas2106.github.io/detour-loop/verify/#boston). Across **12,348 Boston alerts**, a local replay kept all **885 time-triggered checks** and avoided **358 obsolete reminders** compared with keeping every announced deadline. [Compare reminder policies](https://saimanas2106.github.io/detour-loop/demo/#timing) · [Recount by year](https://saimanas2106.github.io/detour-loop/verify/#reminders) · [Check the timing method](docs/review-clock.md).

## Follow a sentence through Pinecone and the Sprite

At the end of the review choose **Pinecone + Sprite · Trace copies**. Withdraw the entrance line. The station poster and helpline need a fresh check. Restore it and both still need review. Reset the exercise and withdraw the fare desk line. None of those four copies cited it, so none reopen.

- **Pinecone finds candidates.** The connector searched the draft for related wording. The notices determine the holds. [Compare full text and meaning](https://saimanas2106.github.io/detour-loop/demo/#shift).
- **The Fly.io Sprite remembers the citations.** After a program restart the agent still knew which copies depended on each line. It rejected stale saves without another search. [Inspect the recorded run](docs/boston-shift.md).
- **The editor checks the facts.** [Remove just the express fare rule](https://saimanas2106.github.io/detour-loop/demo/#split). The answer about local buses still has support.

The one-second transition runs on the [local watch](docs/between-checks.md). [Open the full demo](https://saimanas2106.github.io/detour-loop/demo/) for the four recorded Sprite checkpoints at 05:02, 05:05, 08:00 and 10:15.

## What the agent changes

**What an editor gets.** A list of sentences to pause, the notice behind each one and a reason to check again even when nobody has posted an update. The editor keeps using their existing publishing tools. [Compare the workflows](docs/competition-review.md#questions-a-buyer-should-ask).

| An editor’s question | Measured result | Explore |
|---|---|---|
| What should I open first? | **22 → 12 sentences** across five fictional drafts. All 12 relevant lines retained, matching a simple rule. | [Exclude ambiguous lines](https://saimanas2106.github.io/detour-loop/verify/#drafts) |
| What happened in the separate 85-question study? | **47 vs 43 of 52** answerable questions had every fact in the first two lines compared with local word search. Another 33 had no answer in the fictional draft. | [Change the reading limit](https://saimanas2106.github.io/detour-loop/verify/#search) |
| Which languages did you test? | **268 passages in 13 languages** across 16 rounds. Three-field agreement rose from 128 to 226 on replay. | [Inspect a passage](https://saimanas2106.github.io/detour-loop/verify/#languages) |
| How fast are rechecks? | **119.86 → 4.76 seconds** median engine time on one laptop. Reusing readings gave identical results at all 8,664 hourly checks. | [Recalculate the medians](https://saimanas2106.github.io/detour-loop/verify/#speed) |

These are separate experiments. The language replay revisits known passages with AI-assisted labels. [Unseen operators unverified](docs/numbered-validation.md). [Staff savings remain unmeasured](docs/timed-review.md).

[Try the missing heading at lift 858](https://saimanas2106.github.io/detour-loop/demo/#heading) · [Compare updates](https://saimanas2106.github.io/detour-loop/changes/) · [Explore 13 languages](https://saimanas2106.github.io/detour-loop/demo/#languages) · [See both search wins and losses](docs/editor-briefing.md)

<details>
<summary>Compare retrieval methods, trace copied lines and measure the review queue</summary>

**Who else copied that direction?** At 10:15 in the [one-minute review](https://saimanas2106.github.io/detour-loop/demo/#minute), choose **Pinecone + Sprite · Trace copies**, then **Withdraw entrance line**. The poster and helpline reopen. Two unrelated copies keep their review state. Restoring the words still leaves the decision with the editor. [Follow the recorded search and handoff](https://saimanas2106.github.io/detour-loop/demo/#shift).

On 60 new questions about familiar drafts, Pinecone’s meaning ranking showed every required line for **38 of 40** answerable questions in two slots. Local BM25 covered **23 of 40**. Both suggested lines on all 20 unsupported questions. [Check both misses and all 60 cases](docs/boston-shift.md) or run `node tools/recount_shift.cjs`.

**How much returns to the editor?** [Withdraw the express rule](https://saimanas2106.github.io/detour-loop/demo/#split) and compare the two policies. Across 105 scripted withdrawals, reopening both parts of each affected question would have returned 228 facts for review. The [local queue](docs/changed-context.md) reopened all 120 affected citations, kept 108 companion citations and rejected 120 stale saves. That is **47% fewer fact checks** in this replay. Staff time was not measured.

**Can we find both facts in a new question?** [Try the voucher example](https://saimanas2106.github.io/detour-loop/demo/#split). A rule for local buses leaves the express fare unanswered. On 20 [fresh two-part questions](docs/witness-review.md) about familiar fictional drafts, Pinecone’s semantic search found both lines in **14 of 15** answerable cases, up from **8 of 15** with a single search. The trade-off is two searches for the same two reading slots. The five missing facts still drew candidates. [Try the handoff](docs/witness-review.md#try-the-review) or [inspect the earlier four examples](docs/fact-desk.md).

For a second case, [find the last boat, then withdraw its departure time](https://saimanas2106.github.io/detour-loop/citations/). [Inspect the separate five-query run and 85 fictional questions](docs/citations.md).

**Would a text search be enough?** [Compare the draft with the alert](https://saimanas2106.github.io/detour-loop/demo/#shortlist). “For step-free entry, use the Lewis Courtyard entrance.” That sentence never says *elevator* or *966*. Across five fictional drafts, numbers find 6 of 9 clear references, keywords find 8 and numbers plus local place names find all 9. [Inspect every method and exception](docs/shortlist.md).

</details>

<details>
<summary>Explore missing facts, indirect answers and the latest tests on unfamiliar questions</summary>

**What if the draft lacks the answer?** [Try a rider’s question](https://saimanas2106.github.io/detour-loop/demo/#facts). An elevator number cannot tell you whether a power chair and companion will fit. The local check flagged 18 of 20 missing facts in development. [See how it fared on published transit FAQs](docs/evidence-check.md).

**What if only half the answer survives?** [Try a two-part request](docs/chain-review.md). In 22 constructed exercises using real FAQ questions, the experimental reader recovered 29 of 41 answerable parts after a withdrawal. The previous interface showed 23 useful references including its history. Two of the new reader’s 31 suggestions lacked clear support. The separate test on 70 new questions kept the default editor unchanged. [See the earlier comparison](docs/coverage-review.md).

**Can an editor verify both parts of a question?** [Try the airport coach example](docs/linked-review.md). Withdraw the pickup instruction and check that the pet rule still stands. The optional reader recovered one more indirect answer on three additional sites. On 48 original FAQ questions in two settings, both versions made 23 valid suggestions out of 27. The automatic reader stays unchanged.

**Which passage should an editor inspect first?** [Test the optional manual cross-check](docs/reading-order.md). On 40 new passenger questions presented in two settings, the same score cutoff surfaced 33 valid choices out of 36, up from 28 out of 31. Five extra valid choices included one indirect answer. The original warning stays visible.

**Can an indirect answer survive a stricter check?** [Compare independent passage scores on 53 questions from six new websites](docs/alignment-review.md). Both readers made 42 correct suggestions out of 52 and found 42 of 61 answerable cases. The new verifier remains experimental.

**How did the earlier reader perform?** On [73 new passenger questions from eight websites](docs/complete-review.md), the optional reader recovered four valid suggestions and identified six more gaps across paired tests. It kept the nine earlier indirect successes out of 27 opportunities. It still suggested a line on 13 of 61 clear gaps, so an editor checks the evidence.

</details>

<details>
<summary>Explore earlier experiments on wording, fares, timing and missing answers</summary>

**What if the replacement answers a different question?** Run `python -B tools/replacement_audit.py --example` for three [recorded Glasgow comparisons](docs/replacement-review.md). In a test on 70 new questions, withdrawing the published reply left 58 clear gaps. The optional check reduced unsupported suggestions from 13 to 8, asking for evidence in all five cases. It kept the one correct replacement the earlier reader found out of eight answerable cases. Editors still need to check the sources.

**Does the line answer the exact question?** [Inspect the evidence and replay both trials](docs/fact-review.md). Run `python -B tools/review_parts.py --example N54 --withdraw summit04 --facts` to see which line gives a time and what remains after it disappears. Across two trials with 155 new questions, both experimental filters reduced unsupported suggestions and each also hid useful answers. The comparison is optional. Editors keep their original choices.

**When does a related passage leave the question open?** [Inspect 82 passenger questions from ten new sites](docs/form-review.md). With the posted reply removed, an optional check reduced unsupported suggestions from 18 to 16 on 75 clear gaps. Across both paired settings it kept all 66 correct suggestions. Indirect answers and equivalent wording were unchanged on published questions.

**Can each passage stand on its own?** [Inspect 108 new passenger questions](docs/single-review.md). In 103 simulated withdrawals with no answer left, the experimental check cut unsupported suggestions from 23 to 17 compared with the [compact reader](docs/answer-gap-review.md). It kept all useful suggestions but raised two extra false requests when the published reply was available. The editor keeps its existing behavior.

**What if the editor picks the wrong line?** Run `python -B tools/review_question.py --case L01` to see two local models find a public exit when the first two results describe an evening van and a staff-only lift. On 60 new questions from four operators, the optional check surfaced three more published answers while keeping all 41 earlier hits. [Compare the reading cost, abstentions and mistakes](docs/semantic-review.md).

[Try the same trip at 13:45 and 14:15](docs/trip-conditions.md). The optional condition check points to a different lift after the cutoff and keeps both instructions visible. The test report separates fictional trips from 120 public questions, including the first failed trial.

[Find a discount code, redeem it, then ask how much it saves](docs/detail-review.md). In an eight-site test, the optional editor removed one false prompt and kept all 33 useful warnings across 55 clear, topic-screened pairs. When both alternatives were insufficient, it retained all 51 prior warnings on 162 proposals. [See the earlier trial that lost a warning](docs/fare-review.md).

**Does the answer cover this passenger?** [Compare a child travel question with an unrelated baggage policy](docs/wording-review.md). On 100 clear pairs from 12 more sites, with no shared four-word sequence against 1,184 earlier questions, `--coverage` caught one more gap and retained every earlier warning. Precision was 82.6% and recall was 57%. The single primary gain came from one site.

**What if the answer is missing?** [Try a withdrawal and inspect the evidence](docs/answer-gap-review.md). In an earlier test on 111 questions the compact experiment caught 37 of 103 gaps after removal, up from 24 for the [previous reader](docs/passage-support-review.md). It kept every useful suggestion but left 32 unsupported ones. Across both paired settings its request precision was 80.4%.

**Do I need a reservation? How early can I reserve?** [Try the same driver instruction against both questions](docs/booking-review.md). In a 12-site test the optional `--booking` check reduced false prompts from 22 to 18 across 105 clear pairs and kept all 63 useful warnings. Precision reached 77.8% with 60.0% recall. All four improvements involved familiar phrasing. A separate indirect-answer experiment on eight more sites showed no gain and remains outside the editor.

**What if neither line answers the question?** [Try a bike question with and without a rack policy](docs/support-review.md). In a follow-up on ten fresh sites, an experimental reader caught 78 of 200 unsupported selections, up from 52. On a separate comparison within the same sample it found six more gaps and raised one extra false prompt. The comparison is available offline. The editor keeps its existing behavior.

[Try three questions about one bike surcharge](docs/request-review.md). An explanation can answer “why?” while leaving “how much?” unresolved. On the earlier 80 clear pairs the requested-fact check caught one extra insufficient answer without dropping any previous warning. False prompts stayed at ten.

</details>

<details>
<summary>Compare the workflow with an alert console and inspect two more failure cases</summary>

**Could an existing alert console do this?** Try the [buyer’s comparison](docs/competition-review.md#where-this-fits-in-the-market). A simple [equipment-word rule](docs/number-search.md) held its own on Boston revisions. The test for an editor is whether a second outage brings the affected sentence back for review while there is still time to act. [Questions and worked answers](docs/judge-questions.md).

**What happened between checkpoints?** At 10:13:55 only one notice mentioned the shuttle. The second caught up 14 seconds later. [Try the local watch](docs/between-checks.md) to see a review mark survive an uneventful check and expire when the evidence changes.

**What if there’s no loop and no deadline?** At Back Bay, a new alert made a four-day-old instruction worth checking. [Decide whether to reuse elevator 853](docs/editor-value.md). In a local replay of 571 alerts without end times, 34 links involved 26 earlier notices. A lift-number index found exactly the same pairs. The example shows why the draft still needs review after a notice is withdrawn.

</details>

<details>
<summary>Explore nine more tests, from failed searches to international cases</summary>

| An editor’s question | Measured result | Explore |
|---|---|---|
| Why check again without a new alert? | **5 of 15 changes** followed expiring estimates alone. In a local desk test, 20 matching marks survived reopening. The desk rejected 30 older marks applied to newer versions. | [Inspect the five cases](docs/review-marks.md) · Selected historical incidents |
| Can two readings of one alert disagree? | **8 of 14 alerts** flagged across 77 language views. At South Station the reader treated 901 as both an alternative and a closure. | [Try lift 901](https://saimanas2106.github.io/detour-loop/briefing/) · [Methods and missed cases](docs/editor-briefing.md#when-should-the-editor-stop-and-verify) |
| What happens when search fails? | **12 holds and 22 rechecks** survived both offline failure tests. Two ambiguous descriptions left the conflict shortlist. All 22 retries restored the recorded results. | [Check what an editor would miss](docs/search-recovery.md) |
| What if the editor copies only the body? | **100 specific warnings with the heading, 4 without it** in constructed drafts based on 110 historical Boston revisions. All 51 passenger links survived. | [Try lift 858](https://saimanas2106.github.io/detour-loop/demo/#heading) · [See the counts](docs/field-loss.md) |
| Did the lift change or did its row move? | **13 apparent status changes by row, 1 after matching** the passenger lift ID within its line and station. The queue retains 16 continuing stops. | [Inspect two Buenos Aires reports](docs/board-review.md) · Local tool, historical data |
| What does the next shift inherit? | **16 flagged references in 12 station notes** despite zero status changes in the next comparison. All 99 further route checks stay visible. | [Inspect the handoff](docs/shift-review.md) · [Read the sample brief](docs/shift-brief.txt) |
| What if there’s only a landmark? | **2 → 28 of 28** controlled edits explained across nine languages. Zero false changes on 14 controls. | [Try the edits](https://saimanas2106.github.io/detour-loop/demo/#location) · [Separate field check](docs/wayfinding-confirmation.md) |
| Closed lift in the draft? | **0 → 24 of 24** conflicts explained in controlled drafts. No reuse warning on 24 different IDs. | [Switch drafts](https://saimanas2106.github.io/detour-loop/demo/#closure) · [Ferry field check](docs/closure-results.md) |
| Could a backup fail during maintenance? | **84 reciprocal pairs** across 74 station names in 932 Busan records. Real plans, simulated failures. | [Busan](https://saimanas2106.github.io/detour-loop/demo/#busan) · [Buffalo](docs/street-review.md) |

Explore [Busan’s simulated failures](https://saimanas2106.github.io/detour-loop/demo/#busan) · [Edit a direction](https://saimanas2106.github.io/detour-loop/demo/#edit) · [Try an unnumbered lift](https://saimanas2106.github.io/detour-loop/demo/#location) · [Compare search results](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Simulate editor capacity](https://saimanas2106.github.io/detour-loop/window/)

Boston · [124/124 links](docs/lamp-wording.md) and [51/51 in updates](docs/update-audit.md). [95%+ precision at 65 widths](docs/reflow.md) on familiar wording. [Salvador misses](docs/cabin-trial.md) · [Workload](docs/impact.md).

</details>

## Where it runs

A private **Fly Sprite** checks alerts available at each point in time and keeps review decisions in SQLite. The **Pinecone Sprites connector** ranks draft references by words and meaning. The notices determine whether a conflict exists.

In [20 observations](data/sprite-trace.json) the agent searched 11 times, reused three rankings and skipped six searches. A [private rerun on December 30](docs/verification.md#what-ran-on-the-sprite) reproduced all 62 candidate ranks and scores. The demo replays these results locally. [Compare both methods](docs/second-look.md) across 85 fictional questions.

## Reproduce the work

- With Node 18+, run `node tools/recount.cjs` to check 66 source files and recompute six results offline. Add `--build` for `artifacts/Verify-detour.html`. [Inspect the calculations](web/recount.js). No packages or credentials required.
- With Python 3.11+, run `python -B tools/entry_check.py` from the repository root to verify the judge guide offline. A clean checkout needs no credentials.
- Run `python -B tools/watch_rehearsal.py --practice`. Mark the 05:05 draft reviewed. The practice session reopens a temporary database between checks, including one second before expiry and the instant it expires.
- Run `python -B tools/editor_value.py --try-line` and enter `Use elevator 853.` to test the [Back Bay example](docs/editor-value.md). Use `--list` to see every linked pair.
- Build the tour with `python -B tools/showcase.py`. Open `artifacts/Detour-Loop-showcase.html` offline. The transcript and exercises are included. For local playback, save the [captioned video](https://saimanas2106.github.io/detour-loop/demo/Detour-Loop-Refined.mp4) beside the HTML as `Detour-Loop-Refined.mp4`.
- Compare [two lift reports](docs/board-review.md) using `python -B tools/board_review.py`. Open `artifacts/Lift-report-review.html`, expand the row comparison and choose **By lift ID**. Try your own reports in the same tab.
- [Check a draft line by line](docs/staged-review.md) with `python -B tools/staged_review.py`. Open `artifacts/Evidence-desk.html`. Try the two lifts at Forge, then the missing fare. Private text stays in the tab unless you download a note.
- Run `python app.py` for the [private desk](http://127.0.0.1:8765/). Keep write access private.
- Check offline with `python -B tools/verify.py`. Recount results with `python -B tools/reach.py`. Check demo freshness with `python -B tools/showcase.py --check`.
- [Connector configuration](docs/connector.md) · [Implementation](RESEARCH.md#implementation) · [Development history](docs/progress.md) · [Independent review protocol](docs/field-panel.md)

**Historical editorial assistance only.** [The evaluations](RESEARCH.md) document errors on unseen operators and unfamiliar wording. Data provided by [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) and [Busan Transportation Corporation](https://www.data.go.kr/data/15151579/fileData.do). No agency endorsement, live travel advice or equipment guarantee.
