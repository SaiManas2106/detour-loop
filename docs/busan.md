# What if the backup lift also fails?

[Official Busan data](https://www.data.go.kr/data/15151579/fileData.do) · [Study plan](busan-plan.md) · [Saved results and record pairs](../data/busan.json) · [Matching audit](../data/busan-review.json) · [Phone layout](busan-mobile.png)

**An editor can check contingency plans before an outage.** At station 95, data row 1 sends riders from the concourse to the street via lift 2 if lift 1 fails. Row 3 sends them to lift 1 if lift 2 fails. Both instructions could be reasonable in isolation. If both lifts fail, copying either line sends a rider to unavailable equipment.

Run `python -B tools/replay.py`, open `artifacts/Detour-Loop.html` and choose **Quick tour → Test two Busan outages**. Switch from **Lift 1 only** to **Both lifts**. Check the planning records, change the passenger journey, and try the other lift on its own. The operator supplies the plans. The failures are simulated locally. The existing [cycle detector](../engine.py) checks the active dependencies. The desk never confirms an alternative or publishes a route.

![At station 95 the reviewer holds two contradictory instructions when both lifts are marked unavailable](busan.png)

## What an editor gets

The [Busan Transportation Corporation catalogue](https://data.humetro.busan.kr/homepage/default/page/subLocation.do?menu_no=1001040401) covers lines 1–4. In the 932-record snapshot, 358 instructions give a single unqualified numbered replacement. We could match 346 to a unique destination unit in the same station, line and ordered journey, including floor levels. Of those, 336 records formed 168 two-way dependencies for specific journeys. Counting a physical equipment pair once across directions gives **84 candidate pairs across 74 station names**. The plans contain no evidence that both lifts failed at the same time.

- **An actionable list.** Ask the operator for an independent contingency for each pair before reusing either instruction during simultaneous maintenance. Use the record numbers to confirm the proposed wording and direction. There is no assumption that the other 574 records are safe to skip.
- **Two pairs need an additional identity check.** The source lists some equipment IDs under several line values. Select **Check 2 pairs with multiple line labels** to inspect stations 125 and 407. The matching rows agree locally. Other rows reuse an ID on another line. A transfer station can serve multiple lines. Twelve records with line values outside 1–4 also need clarification. No values were silently corrected.
- **Twelve unmatched directions.** Seven lack the same ordered journey for the backup unit and five lack an exact line and station match. These are separate counts from the twelve unusual line values. They overlap. All record numbers are preserved in the [audit](../data/busan-review.json).
- **What the extra checks buy.** Joining by line, station and unit alone suggests 85 pairs. Station 241 illustrates the additional candidate. Rows 663 and 667 refer to different starting points. Joining by station name and unit alone suggests 88 pairs, including links across different station numbers. The stricter method leaves four of these candidates for manual investigation. This is a sensitivity check against the same table. It cannot establish that the four links are operationally wrong.

This analysis measures workload and evidence quality. It gives no estimate of incidents prevented, rider outcomes, saved hours or cost savings.

## How well did the local reader transfer?

We [reserved station names](busan-plan.md) before changing the reader, then [froze the field parser](https://github.com/SaiManas2106/detour-loop/commit/f5ca112). No equipment key crosses partitions. The first six rows, common phrases and aggregates were seen before splitting. The parser sees only the Korean route field and its purpose. It never receives the operator's class, station, source unit or availability label. Its rules use explicit unit suffixes and look for additional travel or staff assistance. There is no retraining.

The question for every record is whether to send it for **alternative elevator review**. The reference is the operator's ALT_ELV category. The remaining categories include transfer, return travel, staff assistance and no alternative. A transfer plan can mention an elevator. It must still be reviewed as a journey.

| Evaluation group | Records | Station names | Positive labels | Typed reader correct / extra / missed |
|---|---:|---:|---:|---:|
| Development | 291 | 36 | 157 | 157 / 0 / 0 |
| Reserved | 641 | 72 | 360 | 360 / 0 / 0 |
| Reserved with different wording patterns | 260 | 62 | 14 | 14 / 0 / 0 |

The final row is a subset of the second. It excludes patterns seen in development after normalizing Unicode, digits, punctuation, spacing and case. Station names can still vary within otherwise similar phrases. Only 14 positives remain. Results describe one structured source and one label definition.

| Rule on 641 reserved rows | Correct referrals | Extra referrals | Missed |
|---|---:|---:|---:|
| Refer every row | 360 | 281 | 0 |
| Any numbered unit | 360 | 144 | 0 |
| Numbered unit without the word for train | 360 | 2 | 0 |
| Detour field reader | 360 | 0 | 0 |

The strongest simple rule nearly ties. The two differences, rows 831 and 832, both concern staff guidance at the same station. These are related cases. The new reader kept them out of the simple elevator queue. Neither received a suggested direct edge.

### Check the ID claim separately

The narrow direct-ID check used 278 single-unit directions and 29 no-alternative controls in the reserved partition. The generic prose reader suggested no units here. The field parser and a literal suffix rule both recovered all 278 with zero extra IDs. **All of these instructions follow familiar patterns.** Reference IDs were derived from the printed unit and cross-checked against the class. In the broader mention check, the field parser recovered 636 distinct unit references counted per row, including 178 in the different-pattern subset. It missed two shared-verb references in development. A mention anywhere in a route does not establish a safe replacement at the original station.

The [separate prose test](conditions-results.md) covers unfamiliar publishers. This table cannot establish 95% precision on real incident notices from different operators.

## Reproduce the checks

Python 3.11+ is sufficient. The saved results and interactions work without a network connection. To reproduce extraction, download the original unmodified [CSV snapshot](https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000003515969&fileDetailSn=1) from the [official listing](https://www.data.go.kr/data/15151579/fileData.do) into the ignored artifacts directory. The [registered digest](busan-plan.md) prevents scoring a changed file by mistake. Rows start at 1 after the header.

~~~text
python -B tools/busan.py
python -B tools/busan_integrity.py
python -B tools/busan.py --csv artifacts/busan-15151579.csv --test
python -B tools/busan_integrity.py --csv artifacts/busan-15151579.csv
~~~

The full run checks the scored rows and independently enumerates pairs from literal single-step instructions. [Browser checks](../tools/browser.cjs) exercise all 168 matched journeys under three failure scenarios, including keyboard navigation, line warnings and the original source references.
