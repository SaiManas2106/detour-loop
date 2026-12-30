# Detour Loop

**Would you publish a detour that sends someone back to the broken elevator?**

At Boston’s Maverick station, elevator 965’s outage notice sent passengers to 966. Its notice sent them back. Detour Loop is a personal agent for transit bulletin editors. It compares overlapping alerts, flags draft lines and reopens decisions when notices change. Editors choose what to publish.

[**Try the interactive demo →**](https://saimanas2106.github.io/detour-loop/demo/) · [Try the editor exercise](https://saimanas2106.github.io/detour-loop/demo/#decision) · [Explore 13 languages](https://saimanas2106.github.io/detour-loop/demo/#languages) · [Verify the Sprite run](docs/verification.md) · [Research](RESEARCH.md)

## Try the decision in one minute

[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/) without signing in. Edits stay in your browser.

1. **Boston** — Select 05:02, then 05:05. Read the original directions. Which lines would you hold?
2. **Busan** — Select **Both lifts**. Two contingency instructions become a loop in a simulated closure.
3. **Try an edit** — Change a direction to a warning. The loop disappears. One conflict remains. [Try an unnumbered lift](https://saimanas2106.github.io/detour-loop/demo/#location).
4. **Evidence** — Add the recorded Pinecone ranks. Try [an editor’s decision](https://saimanas2106.github.io/detour-loop/demo/#decision). Which list explains both the route and the fare?
5. **Impact** — Open the shortlist. Switch from a Japanese lift repair to a Swedish travel instruction.

[![Maverick’s two conflicting directions and the editor’s decision](docs/guided-review.png)](https://saimanas2106.github.io/detour-loop/demo/)

## What the agent changes

| An editor’s question | Measured result | Explore |
|---|---|---|
| What should I open first? | **22 → 12 sentences** across five fictional drafts. The shortlist kept all 12 originally marked relevant and matched a simple local rule. | [Inspect each sentence](https://saimanas2106.github.io/detour-loop/demo/#impact) |
| What if the only clue is a landmark? | **2 → 28 of 28** controlled edits explained across nine languages. Zero false changes on 14 controls. | [Try the edits](https://saimanas2106.github.io/detour-loop/demo/#location) · [Separate field check](docs/wayfinding-confirmation.md) |
| Could a backup fail during maintenance? | **84 reciprocal pairs** across 74 station names in 932 Busan records. Real plans, simulated failures. | [Try both lifts](https://saimanas2106.github.io/detour-loop/demo/#busan) |
| How does the reader handle other languages? | **268 passages in 13 languages** across 16 rounds. Agreement on all three fields rose from 128 to 226 passages when we replayed earlier examples. | [Compare individual readings](https://saimanas2106.github.io/detour-loop/demo/#languages) |
| Can it keep checking when little changes? | **119.86 → 4.76 seconds** median engine time on one laptop. Reusing readings gave identical results at all 8,664 hourly checks. | [Inspect six timing pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) |

The [language replay](docs/field-panel.md#what-changed-across-the-268-passages) checks lift IDs, restrictions and conditions against AI-assisted labels on familiar examples. The [workload study](docs/impact.md) measures lines shown and computation. Editor time savings remain unmeasured.

## Where it runs

A private **Fly Sprite** checks alerts available at each point in time and keeps review decisions in SQLite. The **Pinecone Sprites connector** ranks draft references by words and meaning. The notices determine whether a conflict exists.

Across [20 observations](data/sprite-trace.json) the agent searched 11 times, reused three rankings and skipped six searches. A [private rerun](docs/verification.md) reproduced all 62 candidate ranks and scores. The public demo replays these results locally. [Compare both methods](docs/second-look.md) across 85 fictional questions.

## Reproduce the work

- With Python 3.11+, run `python -B tools/showcase.py` from the repository root. Open `artifacts/Detour-Loop-showcase.html` offline.
- Run `python app.py` for the [private desk](http://127.0.0.1:8765/). Keep write access private.
- Run `python -B tools/verify.py` for offline checks. Recount the published results with `python -B tools/reach.py`. Check demo freshness with `python -B tools/showcase.py --check`.
- [Connector configuration](docs/connector.md) · [Implementation](RESEARCH.md#implementation) · [Development history](docs/progress.md) · [Independent review protocol](docs/field-panel.md)

**Historical editorial assistance only.** [The evaluations](RESEARCH.md) document errors on unseen operators and unfamiliar wording. Data provided by [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) and [Busan Transportation Corporation](https://www.data.go.kr/data/15151579/fileData.do). No agency endorsement, live travel advice or equipment guarantee.
