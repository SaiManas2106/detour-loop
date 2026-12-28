# A second holdout from the 2025 archive

The [frozen cases](../data/new_sample.json) contain **42 pairs** of elevator notices from 42 distinct UTC dates, spanning all 12 months and 26 station names. Their 84 alert IDs never repeat between cases. There are 151 visible revision rows. In 16 cases the reader must choose between multiple revisions of at least one alert.

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). Independent historical editorial study. No endorsement, guarantee of accessibility or service information for travel. The [MassDOT developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) applies to the source records. See the [archive field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts).

## What was held out

An AI review pass selected these records and read the descriptions and timing fields before producing new predictions. It was aware of the project and prior examples. It did not use the review engine, model outputs or an earlier scored fixture to generate these labels. All alerts mentioning Chinatown, Downtown Crossing or DTX in a heading or description were excluded to separate the cases from the 2025 development replay. No agency, human expert or rider adjudicated the examples.

The first run on this file constitutes the holdout measurement. Any corrections prompted by it turn subsequent evaluations into regression checks. Report the first result alongside any retest. Use a fresh, separately labeled set to evaluate further generalization. Real station names, wording and templates can recur between years.

## What counts

Read only the latest revision of each alert available at the selected instant. Use the archive modification timestamp as a proxy for publication. Count a directed edge from lift A to lift B once if a current instruction in the A notice names B as either a required step or an option, and both closure notices are in their applicable windows. Multiple mentions of B in the same notice yield one edge. Even a single direction may matter to the editor. Exclude warnings that B is out of service.

The start is inclusive and the end exclusive. An expired estimate, a future start or a closed notice cannot support the scored edge. An open end counts as a lead for human review and cannot establish a bounded conflict. Real closure, restoration and passenger harm cannot be inferred. No label clears a route.

| Label characteristic | Frozen count |
|---|---:|
| Pairs with no expected edge | 20 |
| Pairs with one directed edge | 11 |
| Pairs with both directions | 11 |
| Directed references across these pairs | 33 |
| References with two explicit bounds | 2 |
| References with at least one open end | 31 |

Count unique edges per case and report false positives, missed edges and exact pair decisions separately. Evaluate bounded evidence on its own. Only one pair, Y25-16 at Quincy Adams, has two explicit ends and positive labels. A claim about bounded performance across the system would exceed this evidence.

### Cases worth inspecting

- **Y25-09 and Y25-25** occur precisely at a window end. Text pointing to a lift can remain after the timing evidence lapses.
- **Y25-18 and Y25-21** include open-ended notices older than 24 hours. The label treats these as still deserving a look. A watch that quarantines old records can differ by design. Report that separately.
- **Y25-33** contains closure language about the source lift followed by directions naming another lift. Both directions count.
- **Y25-37** has two incomplete Lynn sentences. Each names a nearby elevator with the verb omitted. Both are labeled for review. A sensitivity analysis can omit this pair, leaving 41 cases and 31 expected edges.
- **Y25-41** has an earlier instruction superseded by a warning. The other notice still directs readers to the opposing elevator. Only one direction counts.

## Selection procedure

Use the [reproduction script](../tools/new_sample.py) for exact dates, quotas and tie-breaking. The starting frame is all alerts created in calendar 2025 UTC with an elevator-closure revision during 2025. Keep revisions through December 31. Deduplicating on the selected source fields produced 5,313 rows across 2,179 IDs. Retain only IDs with one revision projection per timestamp, one facility, one consistent elevator effect and a singular numbered heading that agrees with the structured facility number. Apply the geographic exclusions to all revisions. This left 2,000 IDs.

Form same-station pairs with different lift numbers. For screening efficiency skip pairs where the later first publication is over an hour after the earlier final observed revision. This can exclude long-running notices. For each pair, inspect publication, start, end and closure boundaries from the later first publication through year-end. Keep the earliest instant per screening group. A candidate may appear in multiple pools. A plain number in the text is only a way to find cases to read.

| Screening pool in allocation order | Candidate instants | Selected pairs |
|---|---:|---:|
| Matching number and warning vocabulary | 2 | 2 |
| Named lift just reached an explicit end | 2 | 2 |
| A prior revision named the other lift | 4 | 3 |
| Named lift has a future start | 23 | 4 |
| Named lift was recently withdrawn | 62 | 4 |
| Same location with no current or earlier numeric cross-reference | 103 | 7 |
| One description names the other number | 42 | 10 |
| Both descriptions name the other number | 82 | 10 |

Within each pool exclude alerts already picked. For the first draw of each numeric reference pool favor two explicit ends when available. Then favor dates and stations with fewer previous draws, distinct stations within the pool and underrepresented months. Break ties with a fixed digest of the two alert IDs and timestamp. This spreads the sample across events while limiting the effect of a large simultaneous publication batch in February. Pools are deliberately enriched for rare cases. Their sizes and scores cannot estimate prevalence, operational precision or editor workload.

Every JSON case has a chronological identifier, UTC epoch second, all visible projected revisions of its two alerts, a list of expected directional lift pairs and a short rationale. Never pass the rationale or expected edges to the product. The frozen labels are keyed to the selected IDs in the reproduction script.

## Reproduce the file

The input was the December 28, 2026 [public export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet), SHA-256 `d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24`. The catalog replaces its export. The script refuses a different source. The checked-in sample remains available to test the agent without the full archive or DuckDB.

With Python 3.11+ and DuckDB 2.0.1, run the following command from the project directory.

```sh
python tools/new_sample.py /local/alerts.parquet
```

By default it compares the reconstruction with the stored cases. Use `--out` with an unused path to produce a separate copy. The frozen JSON is UTF-8 with LF newlines. Its SHA-256 is `627cff7c3bf67d586a490252f9e373e76db7a0a34fbe416c614f2fbb8d8f1277`.
