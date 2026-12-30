# Detour Loop

**Would you publish a detour that sends someone back to the broken elevator?**

At Boston’s Maverick station, an alert for elevator 965 directed passengers to 966. The alert for 966 sent them straight back. Detour Loop is a personal agent for transit bulletin editors. It checks which notices apply together, finds the draft lines to hold and reopens the decision when the evidence changes. The editor decides what to publish.

[**Try the interactive demo →**](https://saimanas2106.github.io/detour-loop/demo/) · [Verify the Sprite run](docs/verification.md) · [See the evidence and limitations](RESEARCH.md)

## Try the decision in one minute

[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/) without signing in. The page uses recorded evidence. Edits stay in your browser.

1. **Boston** — Switch from 05:02 to 05:05. Read the original directions, see why two lines need a hold and check what happens when the estimate expires.
2. **Busan** — Select **Both lifts**. Two contingency instructions become a loop in a simulated closure.
3. **Try an edit** — Change a direction to a warning. The loop disappears. One conflict remains.
4. **Evidence** — Add the recorded Pinecone ranks. Inspect the indirect reference and the question where word search did better.

[![Maverick’s two conflicting directions and the editor’s decision](docs/guided-review.png)](https://saimanas2106.github.io/detour-loop/demo/)

## What the agent changes

| Editorial task | Result | Boundary |
|---|---|---|
| Find at-risk draft sentences | [12 of 22 lines shown](docs/impact.md), including all 12 marked relevant | Five fictional drafts. A simple local rule tied this result. No measured time savings. |
| Check contingency plans before maintenance | [84 reciprocal lift pairs at 74 station names](docs/busan.md) in 932 records | Real Busan plans, simulated failures. Two pairs need line-label review. |
| Check a rewrite | [120 date swaps flagged](docs/phases-results.md) with the same lift numbers | Generated examples. The latest independent-source comparison missed all seven affected IDs. |

## Where it runs

A private **Fly Sprite** checks time-visible alerts and keeps versioned review decisions in SQLite. The **Pinecone Sprites connector** ranks possible draft references by words and meaning. Search can surface a question. Only the notice evidence establishes a conflict.

The [saved run](data/sprite-trace.json) covers 20 observations, 11 searches, three reused rankings and six observations without a search. A [fresh private check](docs/verification.md) reproduced all 62 candidate ranks and scores and rebuilt the same public page. The guided review replays this evidence and runs the editable check locally. The [search comparison](docs/review-depth.md) includes misses, irrelevant results and local baselines.

## Reproduce the work

- Build the guided review offline with `python -B tools/showcase.py` from the repository root and open `artifacts/Detour-Loop-showcase.html`. Python 3.11 or newer is sufficient.
- Start the private desk with `python app.py` and open [localhost](http://127.0.0.1:8765/). Keep the writable desk private.
- Run `python -B tools/verify.py` for offline checks. Run `python -B tools/showcase.py --check` to detect an outdated demo.
- [Connector configuration](docs/connector.md) · [Implementation](RESEARCH.md#implementation) · [Development history](docs/progress.md) · [Independent review protocol](docs/field-panel.md)

**Historical editorial assistance only.** Unseen operators, unusual wording and missing times can defeat the reader. Independent editor outcomes and 95% precision at unchanged recall on new operators remain unverified. Data provided by [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) and [Busan Transportation Corporation](https://www.data.go.kr/data/15151579/fileData.do). No agency endorsement, live travel advice or equipment guarantee.
