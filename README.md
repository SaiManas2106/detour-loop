# Detour Loop

**Would you publish a detour that sends someone back to the broken elevator?**

At Boston’s Maverick station, elevator 965’s outage notice sent passengers to 966. The second sent them back. Detour Loop is a personal agent for transit bulletin editors. It compares overlapping alerts, flags draft lines and reopens decisions when notices change. Editors choose what to publish.

[**Try the interactive demo →**](https://saimanas2106.github.io/detour-loop/demo/) · [Verify the numbers](docs/entry-evidence.md) · [Explore 13 languages](https://saimanas2106.github.io/detour-loop/demo/#languages) · [Compare updates](https://saimanas2106.github.io/detour-loop/changes/) · [Sprite run](docs/verification.md)

## Try the decision in one minute

[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/) without signing in. Edits stay local.

1. **Catch the loop.** Select **05:02**, then **05:05**. Choose **Review the 2 flagged lines**. One names a lift. The other names an entrance. Select **Mark reviewed**. Both holds remain.
2. **Recheck the decision.** Select **Advance to 08:00**. Neither notice changed, but the estimates expired. Your earlier mark stays with 05:05. At **10:15** both notices mention a shuttle. Reload to clear the practice marks.
3. **See what the connector adds.** In [Evidence](https://saimanas2106.github.io/detour-loop/demo/#evidence), choose **Add Pinecone ranks**. A third line deserves a look. The two holds stay put.
4. **Make the call.** [Would you reuse lift 858?](https://saimanas2106.github.io/detour-loop/demo/#heading) Choose what to do with one draft line. Reveal the missing heading and check how many warnings depend on it.

**Why check at 08:00?** At Maverick both estimates expired at 07:02:24. The first edit came at 10:13:55. [See the three-hour gap](docs/review-clock.md). Across **12,348 Boston alerts**, a local replay kept all **885 time-triggered checks** and avoided **358 obsolete reminders** compared with keeping every announced deadline. [Compare the three policies by year](https://saimanas2106.github.io/detour-loop/demo/#timing) · [Try the queue offline](docs/review-clock.md#try-a-local-stream).

Explore [Busan’s simulated failures](https://saimanas2106.github.io/detour-loop/demo/#busan) · [Edit a direction](https://saimanas2106.github.io/detour-loop/demo/#edit) · [Try an unnumbered lift](https://saimanas2106.github.io/detour-loop/demo/#location) · [Compare search results](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Simulate editor capacity](https://saimanas2106.github.io/detour-loop/window/)

[![Maverick’s two conflicting directions and the editor’s decision](docs/guided-review.png)](https://saimanas2106.github.io/detour-loop/demo/)

## What the agent changes

| An editor’s question | Measured result | Explore |
|---|---|---|
| What should I open first? | **22 → 12 sentences** across five fictional drafts. All 12 relevant lines retained, matching a simple rule. | [Inspect each sentence](https://saimanas2106.github.io/detour-loop/demo/#impact) |
| Why check again without a new alert? | **5 of 15 changes** followed expiring estimates alone. In a local desk test, 20 matching marks survived reopening. The desk rejected 30 older marks applied to newer versions. | [Inspect the five cases](docs/review-marks.md) · Selected historical incidents |
| What does Pinecone add? | **47 vs 43 of 52** answerable questions had every fact in the first two lines compared with local word search. Another 33 had no answer in the fictional draft. | [Try Glen and Forge](https://saimanas2106.github.io/detour-loop/demo/#decision) · [See both wins and losses](docs/editor-briefing.md) |
| Can two readings of one alert disagree? | **8 of 14 alerts** flagged across 77 language views. At South Station the reader treated 901 as both an alternative and a closure. | [Try lift 901](https://saimanas2106.github.io/detour-loop/briefing/) · [Methods and missed cases](docs/editor-briefing.md#when-should-the-editor-stop-and-verify) |
| What happens when search fails? | **12 holds and 22 rechecks** survived both offline failure tests. Two ambiguous descriptions left the conflict shortlist. All 22 retries restored the recorded results. | [Check what an editor would miss](docs/search-recovery.md) |
| What if the editor copies only the body? | **100 specific warnings with the heading, 4 without it** in constructed drafts based on 110 historical Boston revisions. All 51 passenger links survived. | [Try lift 858](https://saimanas2106.github.io/detour-loop/demo/#heading) · [See the counts](docs/field-loss.md) |
| Did the lift change or did its row move? | **13 apparent status changes by row, 1 after matching** the passenger lift ID within its line and station. The queue retains 16 continuing stops. | [Inspect two Buenos Aires reports](docs/board-review.md) · Local tool, historical data |
| What does the next shift inherit? | **16 flagged references in 12 station notes** despite zero status changes in the next comparison. All 99 further route checks stay visible. | [Inspect the handoff](docs/shift-review.md) · [Read the sample brief](docs/shift-brief.txt) |
| What if there’s only a landmark? | **2 → 28 of 28** controlled edits explained across nine languages. Zero false changes on 14 controls. | [Try the edits](https://saimanas2106.github.io/detour-loop/demo/#location) · [Separate field check](docs/wayfinding-confirmation.md) |
| Closed lift in the draft? | **0 → 24 of 24** conflicts explained in controlled drafts. No reuse warning on 24 different IDs. | [Switch drafts](https://saimanas2106.github.io/detour-loop/demo/#closure) · [Ferry field check](docs/closure-results.md) |
| Could a backup fail during maintenance? | **84 reciprocal pairs** across 74 station names in 932 Busan records. Real plans, simulated failures. | [Busan](https://saimanas2106.github.io/detour-loop/demo/#busan) · [Buffalo](docs/street-review.md) |
| Which languages did you test? | **268 passages in 13 languages** across 16 rounds. Three-field agreement rose from 128 to 226 on replay. | [Compare individual readings](https://saimanas2106.github.io/detour-loop/demo/#languages) |
| How fast are rechecks? | **119.86 → 4.76 seconds** median engine time on one laptop. Reusing readings gave identical results at all 8,664 hourly checks. | [Inspect six timing pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) |

Boston · [124/124 links](docs/lamp-wording.md) and [51/51 in updates](docs/update-audit.md). [95%+ precision at 65 widths](docs/reflow.md) on familiar wording. AI-assisted labels. [Unseen operators unverified](docs/numbered-validation.md) · [Salvador misses](docs/cabin-trial.md) · [Workload](docs/impact.md) · [Timing study](docs/timed-review.md). Staff savings remain unmeasured.

## Where it runs

A private **Fly Sprite** checks alerts available at each point in time and keeps review decisions in SQLite. The **Pinecone Sprites connector** ranks draft references by words and meaning. The notices determine whether a conflict exists.

In [20 observations](data/sprite-trace.json) the agent searched 11 times, reused three rankings and skipped six searches. A [private rerun](docs/verification.md) reproduced all 62 candidate ranks and scores. The demo replays these results locally. [Compare both methods](docs/second-look.md) across 85 fictional questions.

## Reproduce the work

- With Python 3.11+, run `python -B tools/entry_check.py` from the repository root to verify the judge guide offline. A clean checkout needs no credentials.
- Build the tour with `python -B tools/showcase.py`. Open `artifacts/Detour-Loop-showcase.html` offline.
- Compare [two lift reports](docs/board-review.md) using `python -B tools/board_review.py`. Open `artifacts/Lift-report-review.html`, expand the row comparison and choose **By lift ID**. Try your own reports in the same tab.
- [Check a draft line by line](docs/staged-review.md) with `python -B tools/staged_review.py`. Open `artifacts/Evidence-desk.html`. Try the two lifts at Forge, then the missing fare. Private text stays in the tab unless you download a note.
- Run `python app.py` for the [private desk](http://127.0.0.1:8765/). Keep write access private.
- Check offline with `python -B tools/verify.py`. Recount results with `python -B tools/reach.py`. Check demo freshness with `python -B tools/showcase.py --check`.
- [Connector configuration](docs/connector.md) · [Implementation](RESEARCH.md#implementation) · [Development history](docs/progress.md) · [Independent review protocol](docs/field-panel.md)

**Historical editorial assistance only.** [The evaluations](RESEARCH.md) document errors on unseen operators and unfamiliar wording. Data provided by [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) and [Busan Transportation Corporation](https://www.data.go.kr/data/15151579/fileData.do). No agency endorsement, live travel advice or equipment guarantee.
