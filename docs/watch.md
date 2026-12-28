# Review a station or elevator outside the demo

The [offline watch](../tools/watch.py) checks a local MassDOT LAMP export at one chosen instant. It writes one JSON report to standard output. It does not poll, publish a bulletin, call a hosted provider or certify a journey.

Data provided by **MassDOT** via the [MBTA LAMP catalog](https://performancedata.mbta.com/). Independent analysis, with no endorsement or guarantee. Retain the attribution when sharing reports. See the [license](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) and [source notes](sources.md).

## Run a review

Use Python 3.11+ with DuckDB installed in a separate environment. Save the [alerts export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet) locally outside the repository. Replace the example file path in these commands. The tool takes Unix seconds in UTC. Choose one lift ID or one station name.

```sh
python -m pip install duckdb==2.0.1
python tools/watch.py /local/alerts.parquet --at 1760521800 --lift 891
python tools/watch.py /local/alerts.parquet --at 1798196400 --station "South Station"
python tools/watch.py /local/alerts.parquet --at 1798196400 --lift 901
```

Station names are literal, case-insensitive phrases immediately before “Elevator” or “Elevators” in the English heading, allowing an intervening “Station”. For unambiguous targeting prefer the exact structured facility ID. Names can collide or differ across messages. A missing match gives `unknown`.

The [saved lift 901 report](../data/south-station.json) was captured at 06:00 Boston time on December 25, 2026 using the final command. Two December notices, 1052733 and 1052734, directed readers between lifts 901 and 918. Both lacked end times. The engine found three mentions each way, marked the overlap possible and set aside an older open notice from June. This separate example was selected to illustrate incomplete timing. It is outside the five Sprite watches and all scored comparisons.

## Track changes on successive runs

Use one local state file per watch. Without `--state` the command writes no review history.

```sh
python tools/watch.py /local/alerts.parquet --station Maverick --at 1770372300 --state .state/maverick.json
python tools/watch.py /local/alerts.parquet --station Maverick --at 1770382800 --state .state/maverick.json
python tools/watch.py /local/alerts.parquet --station Maverick --at 1770390900 --state .state/maverick.json
```

On the 28 December 2026 export the three commands produced `loop`, `unknown` and `review`. At the first instant the two directions of travel produced four clause-level flags between alerts 695483 and 695484. At the second, both estimates had expired. At the third, the notices contained the revised shuttle wording. Open-ended notice 351444 from 2020 stayed separate as `stale_open` throughout. An unchanged rerun one second after the first produced `changed: false`.

The state file stores scope, review time, alert IDs and digests, excluding bulletin text. Run one writer per state file in chronological order. Changing the watch or replaying an earlier instant requires a new state file. The `delta` fields show added, revised and departed records. A record can leave the review when a dependency changes or an alert is withdrawn. Neither event proves service resumed.

## Read the evidence

| Field | How to use it |
|---|---|
| `matched_ids` | IDs directly selected by the watch. |
| `notices` | Selected notices plus any other station's notices connected by a flagged reference. Read their original text, dates, certainty and disposition. |
| `conflicts` | Specific references between two applicable messages with explicit time bounds. The source text offset and length locate the exact ID. A reciprocal pair yields status `loop`. |
| `possible` | Leads where at least one side has an unknown end. Investigate before editing. The same directed reference can occur in several clauses. |
| `needs_refresh` | A link involving one fresh notice and one older open notice. Recheck the listed alert ID before acting. Repeated links and links already covered by current notices are omitted. Two stale inputs alone do not open a task. |
| `unverified` | Other named lifts in the selected messages without qualifying conflicting evidence. Preserve alternatives for checking. Never assume they work. |
| `status` | The highest priority reason for review. `review` means there is bounded source text to read, and `unknown` covers gaps and insufficient evidence. No status certifies access. |

Two useful checks beyond the Maverick example are the incoming exit reference from Chinatown lift 876 to Downtown Crossing 891 at 1760521800 and the reciprocal **possible** references between South Station 901 and 918 at 1798196400. A two-way reference can coexist with other options. For example, the Wonderland watch on 701 at 1769251500 retains 702 as unverified.

## Boundaries

The query takes the latest published revision per alert ID at or before the requested second before filtering out withdrawn records and other effects. It deduplicates repeated entity rows. The engine checks the network before the watch scopes the output, preserving incoming and outgoing references across station boundaries. This is a one-hop audit of directly related instructions.

An unbounded notice becomes `stale_open` 24 hours after the later of its start or last revision. This is an editorial triage choice, **not an agency expiry rule**. It can set aside genuine long-running incidents. Stale, elapsed, ambiguous, scheduled and mismatched records cannot establish a conflict. They remain visible when directly selected. Read them separately if relevant. Tied rows with different projected fields require individual review.

Publication time is approximated by the archive modification time. The export can be incomplete, replaced, or older than the requested instant. A legacy active period may differ from actual service impact. The watch can miss unnumbered references, negation, unusual wording and equipment represented by different IDs. Use it to decide which wording needs inspection. Review original sources before publication.

After the archived evaluations, a separate follow-up list was added. On the same material this brought three 2025 and six 2023 directed links back to the editor's attention for a freshness check. They remain outside both scored conflict categories. For evidence offsets use the `text` field unless the reference explicitly specifies `field: header`.

Run `python -m unittest tests.test_watch` to exercise the watch. The optional DuckDB test constructs a small temporary Parquet export to check withdrawal, repetition, type changes and exclusion of future revisions.
