# Detour Loop

**Would you publish a detour that sends someone back to the broken elevator?**

At Boston’s Maverick station, elevator 965’s outage notice sent passengers to 966. Its notice sent them back. Detour Loop is a personal agent for transit bulletin editors. It compares overlapping alerts, flags draft lines and reopens decisions when notices change. Editors choose what to publish.

[**Try the interactive demo →**](https://saimanas2106.github.io/detour-loop/demo/) · [Try the editor exercise](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Explore 13 languages](https://saimanas2106.github.io/detour-loop/demo/#languages) · [Verify the Sprite run](docs/verification.md) · [Research](RESEARCH.md)

## Try the decision in one minute

[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/) without signing in. Edits stay local.

1. **Boston** — Compare 05:02 with 05:05. Which directions would you hold?
2. **Busan** — Select **Both lifts**. Simulated closures turn backup instructions into a loop.
3. **Try an edit** — Turn a direction into a warning. One conflict remains. [Try an unnumbered lift](https://saimanas2106.github.io/detour-loop/demo/#location).
4. **Evidence** — Add the recorded Pinecone ranks. Try [an editor’s decision](https://saimanas2106.github.io/detour-loop/demo/#decision). Which list explains both the route and the fare?
5. **Impact** — [Test 123 simulated errors](https://saimanas2106.github.io/detour-loop/demo/#copy). [Can one editor finish in time?](https://saimanas2106.github.io/detour-loop/window/) · [After revisions](docs/current-review.md)

[![Maverick’s two conflicting directions and the editor’s decision](docs/guided-review.png)](https://saimanas2106.github.io/detour-loop/demo/)

## What the agent changes

| An editor’s question | Measured result | Explore |
|---|---|---|
| What should I open first? | **22 → 12 sentences** across five fictional drafts. All 12 relevant lines retained, matching a simple rule. | [Inspect each sentence](https://saimanas2106.github.io/detour-loop/demo/#impact) |
| What if there’s only a landmark? | **2 → 28 of 28** controlled edits explained across nine languages. Zero false changes on 14 controls. | [Try the edits](https://saimanas2106.github.io/detour-loop/demo/#location) · [Separate field check](docs/wayfinding-confirmation.md) |
| Closed lift in the draft? | **0 → 24 of 24** conflicts explained in controlled drafts. No reuse warning on 24 different IDs. | [Switch drafts](https://saimanas2106.github.io/detour-loop/demo/#closure) · [Ferry field check](docs/closure-results.md) |
| Could a backup fail during maintenance? | **84 reciprocal pairs** across 74 station names in 932 Busan records. Real plans, simulated failures. | [Busan](https://saimanas2106.github.io/detour-loop/demo/#busan) · [Buffalo](docs/street-review.md) |
| Which languages did you test? | **268 passages in 13 languages** across 16 rounds. Three-field agreement rose from 128 to 226 on replay. | [Compare individual readings](https://saimanas2106.github.io/detour-loop/demo/#languages) |
| How fast are rechecks? | **119.86 → 4.76 seconds** median engine time on one laptop. Reusing readings gave identical results at all 8,664 hourly checks. | [Inspect six timing pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) |

Boston · [124/124 passenger links](docs/lamp-wording.md) and [51/51 in updates](docs/update-audit.md). [95%+ precision across 65 widths](docs/reflow.md), 196 familiar notices. AI-assisted labels. [Unseen operators unverified](docs/numbered-validation.md) · [Salvador misses](docs/cabin-trial.md) · [Workload](docs/impact.md) · [Timing study](docs/timed-review.md). Staff savings remain unmeasured.

## Where it runs

A private **Fly Sprite** checks alerts available at each point in time and keeps review decisions in SQLite. The **Pinecone Sprites connector** ranks draft references by words and meaning. The notices determine whether a conflict exists.

In [20 observations](data/sprite-trace.json) the agent searched 11 times, reused three rankings and skipped six searches. A [private rerun](docs/verification.md) reproduced all 62 candidate ranks and scores. The demo replays these results locally. [Compare both methods](docs/second-look.md) across 85 fictional questions.

## Reproduce the work

- With Python 3.11+, run `python -B tools/showcase.py` from the repository root. Open `artifacts/Detour-Loop-showcase.html` offline.
- Run `python app.py` for the [private desk](http://127.0.0.1:8765/). Keep write access private.
- Check offline with `python -B tools/verify.py`. Recount results with `python -B tools/reach.py`. Check demo freshness with `python -B tools/showcase.py --check`.
- [Connector configuration](docs/connector.md) · [Implementation](RESEARCH.md#implementation) · [Development history](docs/progress.md) · [Independent review protocol](docs/field-panel.md)

**Historical editorial assistance only.** [The evaluations](RESEARCH.md) document errors on unseen operators and unfamiliar wording. Data provided by [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) and [Busan Transportation Corporation](https://www.data.go.kr/data/15151579/fileData.do). No agency endorsement, live travel advice or equipment guarantee.
