# Can an editor reuse the old paragraph?

At Porter in September 2019, the MBTA suggested Elevator 985 while 982 was unavailable. In October it was 985 that was unavailable. If an editor combines October's header with September's directions, every lift number in the draft is in the new source. The draft still sends people to the closed lift.

Run `python -B tools/carryover.py` from the repository root and open `artifacts/Carryover.html`. Choose **Open the comparison**. At Porter, switch **Reuse earlier wording** to **Keep current wording**. Then change **Draft format** to **Paragraph only**. The first change resolves a contradiction. The second removes the closure header and brings the editor back in.

![Porter notices with a reused direction to the unavailable lift, plus results for all 18 stations](carryover.png)

## What changes in the work queue?

The [selection plan](carryover-plan.md) produced 18 stations from the [196 historical records](../data/real-boston.json). Each station contributes a stale paragraph and a matching one. Each draft format reuses the same pairs. A catch requires a hold naming the unavailable elevator. An unresolved review earns no exact-decision credit. The table counts false conflicts and unresolved checks on the 18 matching drafts separately.

| Proposed copy | Method | Caught of 18 | False flags of 18 | Other reviews of 18 | Exact of 36 |
|---|---|---:|---:|---:|---:|
| Paragraph only | Look for the header lift number in the proposal | 18 | 0 | 0 | 36 |
| Paragraph only | Detour Loop | 18 | 0 | 18 | 18 |
| Complete notice | Look for the header lift number in the proposal | 18 | 18 | 0 | 18 |
| Complete notice | Skip an identical header first* | 18 | 0 | 0 | 36 |
| Complete notice | Detour Loop | 18 | 0 | 0 | 36 |
| Invented warning plus paragraph | Both header checks | 18 | 18 | 0 | 18 |
| Invented warning plus paragraph | Detour Loop | 18 | 0 | 18 | 18 |

\* We added the identical-header check after seeing the results. It also ties the header check for paragraphs alone. A fourth method flags numbers missing from the source. It catches zero of the 18 conflicts in each format, with zero false flags and zero referrals. [Paragraph results](../data/assistance-reuse.json) · [Other two formats](../data/assistance-reuse-extended.json) · [Comparison code](../tools/carryover.py)

**Give the editor both the headline and the directions.** On this selected workload, keeping the complete bulletin reduced unresolved checks on matching text from 18 to zero. A simple parser also solved this exact format. With an invented warning, the desk avoided 18 wrong conflict labels but still requested all 18 reviews. That changes the reason for the review without reducing its volume. These are counts of simulated decisions. The archive does not show that an editor made these mistakes or that anyone saved time.

As a separate check, two archived Kent Station instructions reverse lifts 1 and 2. Reusing the opposite direction triggered both specific warnings. The two unchanged controls triggered neither. Looking for the number alone missed both changes. See [the four decisions](../data/assistance-passages-first.json) and [the older source list](../data/assistance-regions.json). The two records do not establish simultaneous outages.

## What a human can test

**No volunteer results yet.** The offline exercise asks whether a paragraph explicitly directs people to the unavailable lift in a headline. It isolates one editing decision. The [six-notice public questionnaire](volunteer.md) asks which lifts a notice recommends. The two exercises answer different questions. Never combine their results.

1. Use **Read the instructions** before the walkthrough with a first-time English-reading adult who chooses to take part. Each person completes one form. Assign A, B, C and D in rotation. Avoid coaching or displaying solutions.
2. Each form presents 12 different stations. Six decisions include the actual desk suggestion and six do not. Each half has three conflicting and three matching paragraphs. The assistance uses the full bulletin in the background. The person sees the header and proposed paragraph. An assisted result tests that whole workflow.
3. If the person volunteers the summary, compare correct decisions out of six within that session. Keep misses, false alarms, uncertainty, visible-time medians and the number of usable times for each condition. Count uncertainty as incorrect. Exclude timing when the page was hidden. No score, timing or identifier is transmitted by the page. A person can stop and clear the session.
4. Ask which wording was confusing and whether a suggestion changed the decision. Record disputed labels separately with consent. Do not silently relabel. Report consented paired results only in aggregate. Report how many people completed each form. A faster time with more errors does not establish a benefit.

The local file contains the scoring key. It is suitable for a supervised pilot and cannot authenticate respondents. Run `node tools/check_reuse.cjs` with Playwright and Chrome for 216 offline draft views and four scripted runs. No participant data is created by those tests.

Historical data provided by MassDOT through [MBTA LAMP](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). Dates are UTC record creation dates. This is a publishing exercise, unsuitable for travel planning. [See how the reader handled new operators](passages.md).
