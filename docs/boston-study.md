# Historical Boston elevator advisories

The study contains **196 English notices** from 2019–2022, each from a different alert. Of these, 110 recommend at least one other numbered lift and 86 have no qualifying recommendation. The 110 positives contain 159 distinct recommendations counted within notices, including 31 notices with multiple lifts. Thirty controls contain numbers. Only two controls name another numbered lift, one as a landmark and one as unavailable.

Data provided by the Massachusetts Department of Transportation (MassDOT). Source is the [MBTA LAMP real-time alerts archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). This is historical research material. It cannot establish current accessibility or whether a suggested lift actually worked.

## Selection

The sampling script uses alert creation and revision dates within 2019–2022, elevator closure records, a numeric facility ID and a nonblank description. It keeps the latest eligible revision per alert, breaking ties by the archive fields in the query. The header must name that single source elevator. Only the notice ID and description from prior files are used for exclusions.

| Selection step | Alerts remaining |
|---|---:|
| Eligible alert IDs | 4,926 |
| Remove IDs or matching descriptions from any eligible revision against five prior files | 2,447 |
| Require an unambiguous numbered source | 2,429 |
| Keep the first alert by ascending ID per normalized description | 262 |
| Remove close matches against prior and retained descriptions | 213 |
| Remove descriptions embedded in longer notices, in either direction | 196 |

Normalization uses Unicode NFKC, case folding and letters only. The close-match cutoff is 0.90 with Python’s `SequenceMatcher`, candidate first and `autojunk=False`. The final pass removes exact containment when the shorter normalized description has at least 20 letters. Shorter phrases such as a generic instruction to use a lift can recur. Both passes compare against the prior files and earlier retained notices.

## Annotation and limits

One independent reviewer read every candidate in the 213-notice pass without access to the extraction code, predictions or prior annotations. Each retained row includes the original description, source facility, header, alert ID, creation and modification timestamps, year, expected IDs and a short rationale. The expected set includes each numbered lift recommended for any rider direction, transfer or optional route, once in first-mention order. It excludes the source, unavailable or pending lifts, landmarks, staff activity, addresses, route numbers and unnamed lifts. The reviewer preserved archive spelling and encoding artifacts.

The final counts by creation year are 102 in 2019, 62 in 2020, 21 in 2021 and 11 in 2022. Ascending ID preference and deduplication favor earlier wording. Station names, route fragments and templates can still recur. This sample measures extraction on distinct descriptions, with limited coverage of misleading lift mentions. The counts do not estimate operational frequency. A second independent AI pass later read a blind projection of only source lift, original text and position, with no predictions or initial labels. Its [saved judgments](../data/second-review.json) use zero-based position in the 196 older records followed by the 19 [recent records](recent-study.md). The two passes agreed on every target set. The second pass marked one ambiguous direction to lift 708 in alert 363046. Both counted it. No human adjudication has occurred. Historical dates also overlap a separate timing study.

## Reproduction

Run `python tools/sample_boston.py LAMP_RT_ALERTS.parquet --check` from the project root using the archived snapshot and the same five exclusion files. The check compares all source fields and checks annotation structure. The judgments are manual. The public archive may change. The verification used Python 3.14.6 and DuckDB 2.0.1.

| File | SHA-256 |
|---|---|
| Archive snapshot | `d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24` |
| `data/real-boston.json` with LF line endings | `449524338aa58ea11547730bbdbd3ca9e1963ea8a8b04526cc6a38c4617e8c67` |
