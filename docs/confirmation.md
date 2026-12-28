# 2023 confirmation set

The [frozen file](../data/confirmation.json) covers 32 pairs from 32 UTC dates across all 12 months of 2023. It includes 27 station names and 64 distinct alert IDs. Twenty-five pairs have multiple versions of at least one notice. All 250 projected revision rows were visible by their respective observation times.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent historical study. No endorsement, guaranteed access or current travel advice. Preserve the [MassDOT developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) and attribution.

## Why this sample is separate

Use this sample to check a locked decision rule on different historical records. The selector used alerts created and modified in calendar 2023 UTC, with no later source versions. A separate AI review read the applicable headings and descriptions and fixed the labels without consulting the product implementation or its predictions. This review used the same label conventions and selection helpers as the [2025 study](new-sample.md). Familiar station names and copied language can recur across years. Older archived notices are a test of transfer to another period. They cannot establish future performance on a live feed.

For each pair, score only explicit recommendations of the opposing lift in either the current heading or the current description. Count one directed edge per source and target per pair, even for an optional alternative or a repeated reference. Exclude warnings, descriptions with no such instruction and directions superseded by a later source version. The current version has the latest modification at or before the observation instant. Use inclusive starts, exclusive ends and the withdrawal timestamp. An open-ended notice can merit a review flag but cannot support a bounded finding. No inference about physical access follows.

| Independent labels | Count |
|---|---:|
| Pairs with no applicable reference | 16 |
| Pairs with a single direction | 7 |
| Pairs with both directions | 9 |
| Total directed references | 25 |
| References with two explicit bounds | 6 |
| References with at least one open end | 19 |

Send only the projected source rows and time to the product. Keep the case ID, expected edges and rationale inside the evaluator. Report missed and extra edges, exact pair matches and separate scores for explicitly bounded evidence and review leads. A first score is a holdout result only for the implementation fixed in advance. If the results guide a change, subsequent checks on these cases are regressions.

## Reading the hard cases

- **Y23-05 and Y23-31.** An estimate ends at precisely the observed second. Earlier directions alone cannot establish overlap.
- **Y23-06.** The Aquarium notice includes a malformed line break and an optional lift reference. One notice had been open for more than a day.
- **Y23-07.** A lift number also appears as a distance in feet. The lift closure notice was withdrawn.
- **Y23-13.** The Lynn descriptions omit the verb but each asks for the nearby lift by number. Count both for review. A sensitivity analysis excluding this ambiguous pair has 31 cases and 23 expected edges.
- **Y23-22.** Both Medford/Tufts notices recommend the counterpart at a shared start. Their headings describe a brief outage, while the archived windows are much longer. The labels apply at the start only.
- **Y23-24.** The current Kendall/MIT description for 756 is empty. The heading still explicitly recommends 757. The other description recommends 756. Ignoring headings loses an instruction. The older open-ended notice needs independent confirmation.
- **Y23-25.** Repeated revisions account for 129 rows in a single pair. Two dates in successive windows never overlap. Give this pair the same weight as the others.
- **Y23-26.** The Porter headings discuss bus options. The 987 description still recommends 983, whereas the old 983 description has been cleared. Review the surviving direction.

## Reproduce the sample

The archive frame had 6,714 projected revisions across 2,084 candidate alert IDs. The shared eligibility checks excluded ambiguous revisions, inconsistent or missing facility identity, nonmatching headings, changes in effect and references to Chinatown, Downtown Crossing or DTX. This left 1,846 IDs. Only same-station pairs with different lift numbers were eligible. The [selection helper](../tools/new_sample.py) uses a one-hour proximity screen between the later first publication and earlier last modification. This can miss long-running notices. Candidate instants use publication, closure, start and end boundaries capped at the end of 2023.

The [confirmation selector](../tools/confirmation.py) separated numeric matches with two explicit bounds before any draws. It selected the following quotas in order. Pools may share IDs but selected cases never do.

| Screen | Candidates | Selected |
|---|---:|---:|
| Reached an explicit end | 2 | 2 |
| One numeric direction with both windows bounded | 3 | 2 |
| Two numeric directions with both windows bounded | 5 | 2 |
| Earlier revision contained a number that disappeared | 14 | 3 |
| Scheduled window still in the future | 14 | 3 |
| Recently withdrawn notice | 68 | 4 |
| Shared station without numeric cross-references | 116 | 4 |
| One numeric direction with an open end | 30 | 6 |
| Two numeric directions with an open end | 71 | 6 |

The screen looks for a number in a description. Independent reading of the full current notices determines the final labels. No eligible pair entered the shared warning-language pool in this year. Within each quota, the selection favors less represented UTC dates, distinct station names in that pool, less represented months and then less represented stations. A fixed digest of the year-specific seed, IDs and observation time breaks ties. This deliberate sampling favors rare situations and cannot estimate population prevalence or operational error rates.

Use Python 3.11+ and DuckDB 2.0.1 with the [public export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet) captured on December 28, 2026. Its SHA-256 is `d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24`. The catalog periodically replaces the file. The script refuses changed input, and scoring the checked-in JSON needs no archive download.

```sh
python tools/confirmation.py /local/alerts.parquet
```

By default this compares the reconstruction with the stored file. A separate copy can be created with `--out` and an unused path. The frozen UTF-8 JSON with LF line endings has SHA-256 `d406f40df409dd2a6f6f5609bdb837cc785501d1703794ce9bac315583ee8b6a`.
