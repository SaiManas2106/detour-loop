# Why check again if no new bulletin arrived?

**An unchanged notice can have a different meaning at the next check.** In a historical Boston sample, 109 estimated time windows ended and 24 scheduled windows began without the agency publishing a new version at that instant. An editor who only refreshes when a new message arrives would have no trigger for those 133 transitions across 111 alert IDs.

The desk already checked time. Now it tells the editor why a decision needs another look. Expiry is a reason to check for evidence. It does not show that an elevator returned to service.

[Protocol](change-plan.md) · [Frozen timing input](../data/revision-census.json) · [First results](../data/revision-results.json) · [Audit code](../tools/revision_audit.py)

## What the archive can verify

| Check | Full eligible cohort | No ID match in prior published data |
|---|---:|---:|
| Alert IDs | 1,804 | 1,791 |
| Instants checked | 16,830 | 16,678 |
| State changes without new publication | 133 | 128 |
| Of those, estimated windows ended | 109 | 104 |
| Disagreements with SQL on which version or state was visible | 0 | 0 |
| Differences when future versions and closure times were withheld | 0 | 0 |
| Incorrect change explanations against SQL field comparisons | 0 | 0 |

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). The [pinned archive](incidence.md) contained 1,808 alert IDs created in 2022 UTC with an elevator closure version before 2023. There were 5,395 distinct revision records. Two IDs had multiple versions at one timestamp. Two more lacked a consistent numeric identity. We excluded all four and report their IDs. The other column removes 13 IDs found as standalone six-digit strings in earlier public JSON, including possible incidental matches. This is a new timing test at a familiar agency. Earlier forecast and text studies used the same archive.

For each eligible ID, take the boundary second and up to one second on either side of every publication, start, end and withdrawal within the period. Count a second once per ID. The offline input retains times, source identifiers and alert-local equality codes for heading and description. Each code distinguishes exact wording changes. These codes carry no meaning across IDs. Later timestamps can determine which instants get tested. They must never change the evidence visible to the editor at those instants.

A separate SQLite query chooses the latest visible version, classifies it from raw fields and compares it with its predecessor. The application sees the same histories, first complete and then cut off at each observation. The audit compares the full exposed fields and the reasons returned by the desk. Automated agreement checks implementation against explicit rules. It does not establish route accessibility, what a rider actually received or time saved by a person.

Of 16,830 instants, 11,364 had no change, 1,804 were first appearances, 1,686 changed the publication timestamp alone among the retained fields, and 1,976 changed another field or state. Counts of reasons can overlap. A description changing does not imply the journey changed. A window opening is not proof of a physical outage. No automated approval follows.

## Reproduce

Run `python -B tools/revision_audit.py` with standard Python. The command recomputes both sides and compares with the first saved results. To check the reduced input against the original archive, use `python -B tools/revision_audit.py --archive PATH` with DuckDB and the exact local December 28 snapshot. A newer upstream export may have a different digest.

This audit measures the timing of review. [Extraction of alternative lift IDs](transit-results.md) and [draft prioritization](impact.md) have separate tests and denominators.
