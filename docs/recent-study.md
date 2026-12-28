# December 2026 advisory sample

**Purpose** · Check whether the language reader extracts the other numbered lifts a passenger is directed to use. This is a separate late-period collection, outside both the earlier 2019–2022 extraction sample and the [wording forecast](forecast.md) fit and evaluation periods. It is not a forecast of the availability of equipment.

**Attribution** · Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/) and the [MBTA V3 public alert feed](https://api-v3.mbta.com/alerts). Historical analysis with no agency endorsement, no guarantee of accuracy and no travel guidance. The [MassDOT developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) applies to these original fields. Explanations and labels are separate project annotations.

## Collection and exclusions

1. The [LAMP export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet) described in [source notes](sources.md) contains 219 distinct elevator closure alerts created from December 1 through 27, 2026 UTC. Count only versions modified before December 28 UTC. After collapsing route and stop rows, there were 440 distinct revision projections. Of these alerts, 210 had at least one nonblank description. The earlier incidence scan had already counted December alerts, so this is a fresh extraction test from a known archive.
2. Exclude prior IDs in the advisory replay, 2024 holdout, 2025 and 2023 paired samples, South Station example, incidence witnesses and [older Boston sample](../data/real-boston.json). This removes 20 of the 210 alerts. Exclude normalized descriptions already in the six earlier samples containing source text. For comparison only, treat escaped whitespace as spaces, normalize Unicode with NFKC, case-fold and retain only letters. This drops digits, spaces, punctuation and case differences. The original source strings are preserved in the fixture.
3. Require a unique revision projection and a numeric facility ID also named as an elevator in the original heading. Of the 190 remaining alerts, 26 had at least one eligible revision with a new normalized description. Sort by modification time then ID. Keep the first eligible revision per alert and the first occurrence of each normalized description. This leaves 18 historical records. Three have source timestamps one second out of order. All timestamps remain intact. This study evaluates text only.
4. The V3 snapshot at **14:26:22 UTC on December 28, 2026** contained 88 alerts, 13 of which had the elevator closure effect. Only one of these 13 had an ID absent from the complete source archive. Include it once as a separate observation. Its wording occurred verbatim on 30 earlier archive IDs, including 28 before December. This is a fresh alert and a **reused template**. No continuous monitoring or service prediction was performed.

An independent AI-assisted reviewer read all selected descriptions and labeled other lifts explicitly offered to a rider, including alternative and intermediate lifts. Each lift counts once per description. Exclude the source lift, warnings, landmarks, staff-only actions, hoped-for reopening and non-lift numbers. Preserve unnumbered alternatives in the text but omit them from the target list. No predictions were used for selection or annotation. The reference labels lack independent human adjudication.

## Original sample and overlapping checks

| Group | Messages | Positive messages | Recommended lift links |
|---|---:|---:|---:|
| December archive, `source=lamp` | 18 | 11 | 13 |
| December 28 snapshot, `source=api-v3` | 1 | 1 | 1 |
| Total | 19 | 12 | 14 |
| No near match among earlier labeled descriptions, `near_prior=false` | 10 | 5 | 5 |
| Absent from pre-2024 archive wording, `novel_pre2024=true` | 14 | 7 | 9 |
| Absent from all pre-December 2026 archive wording, `novel_predecember=true` | 6 | 1 | 1 |

The last three rows intersect. Never sum them. The novelty flags compare each normalized description against all elevator closure descriptions in the same archive with creation before the named UTC boundary. This is a conservative vocabulary check, regardless of which earlier records a forecast used. The near-match flag compares against earlier **labeled source descriptions** and marks either containment or a Python `SequenceMatcher` ratio of at least 0.90 with `autojunk=False`. Nine of the 19 messages are near matches despite different normalized descriptions. No selected pair meets that threshold within this sample.

These are deliberately distinct examples from a single agency. The stricter archive novelty group contains only one positive link. Even a perfect observed score would be weak evidence about generalization to entirely new wording. No inference about passenger safety or simultaneous lift outages follows from this test.

## Verification

The [frozen fixture](../data/real-recent.json) stores source IDs as strings, original headings, descriptions and facility IDs, Unix creation and modification seconds, overlap indicators and the independently prepared labels. Run `python -B tools/sample_recent.py` from the project root to verify the sample digest, exclusions and near matches. The [verification script](../tools/sample_recent.py) makes no network requests.

With DuckDB installed, add `--archive /local/LAMP_RT_ALERTS.parquet` to recreate the historical projection, verify the novelty flags and check that the V3 ID did not occur in the archive. The optional `--v3` accepts only the exact original V3 response if independently retained. The rolling API changes, and the complete transient response is outside the release. Its raw SHA-256 was `ccc7845ac168903892d8945c7bd109d6350fd0a8210fb3f5192309f06a194231`. The included projection cannot reconstruct unrelated alerts from that response.

Fixture SHA-256 with UTF-8 and LF line endings · `7b2dc4a57dfe9d0cf4f0447d7338400e00420016a6e229f11113f43070a88dc1`.
