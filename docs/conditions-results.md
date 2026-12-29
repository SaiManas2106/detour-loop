# Can the reader hold an instruction without a lift ID?

[Plan](conditions-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/2ccd255) · [Registered sources](conditions-sources.md) · [First readings](../data/assistance-conditions-results.json) · [Independent review sheet](field-review.md)

**The revision helped familiar examples. It made no difference on the 16 newly collected passages.** Neither reader met the evidence target for unseen operators naming a numbered replacement. A separate [Busan exercise](busan.md) uses operator-labelled contingency records and an explicit field type.

## What changed

The earlier screen often waited for a passenger lift ID before looking for a condition. A direction to book assistance or to use another entrance can matter without any ID. The [local reader](../access_instructions.py) now pairs a specific passenger need or approach with an action, keeps parallel travel modes in separate sections and displays the actual passage to an editor. It also checks two explicit ride constructions with Korean or Japanese equipment suffixes. It uses no agency names, fit updates or new training data.

We kept the [shipped safeguards](instruction-results.md) in the baseline. The 22 previous passages were development inputs, including the two provisional letter IDs. The revision recovered two additional IDs with no extras (12/16 to 14/16), completed nine of ten positive lists instead of seven, and caught 13 of 14 conditions instead of two. It caught all seven conditions with no expected lift ID. Both readers missed two provisional closure warnings. The [development retest](../data/assistance-conditions-retest.json) is separate from the field comparison.

On 1,039 earlier texts the new code changed 28 readings while retaining every passenger ID, warning, recorded restriction and staff or freight exclusion. On the 186 distinct older passages with condition labels, both versions caught 59 of 63 conditions and made one false hold. These overlap earlier tests. The Boston comparison stayed at 188 correct and 132 warnings.

## First reading on additional publishers

We [registered the labels](https://github.com/SaiManas2106/detour-loop/commit/a58d6f0) before scoring. Both readers produced identical observations. A conditional hold needs an actual marked excerpt and a review decision. Reference labels are AI-assisted project judgments. Use the independent review sheet before showing a reader this report.

| Group | Passages | Passenger IDs found | Extra | Conditions held | False holds |
|---|---:|---:|---:|---:|---:|
| Unfamiliar publishers | 10 | 5/9 | 0 | 1/7 | 0 |
| Direct pages | 6 | 3/5 | 0 | 1/3 | 0 |
| Search excerpts | 4 | 2/4 | 0 | 0/4 | 0 |
| Without target IDs | 7 | — | 0 | 1/5 | 0 |
| With target IDs | 3 | 5/9 | 0 | 0/2 | 0 |
| New operator outage announcements | 2 | — | 0 | 1/2 | 0 |
| Related or previous sources excluded from new publishers | 6 | 1/1 | 0 | 1/4 | 0 |

Only the first and last rows are disjoint totals. The middle rows break down the first in several ways. Five correct suggestions out of five give an observed 100% precision, with 55.6% recall and one complete list out of three. All positive IDs came from venue directions. This small, selected sample gives no precision or recall estimate on numbered transit outage alternatives.

- [JR Shikoku](https://www.jr-shikoku.co.jp/03_news/20240912/) triggered a hold for stair lift arrangements for wheelchair users. The platform numbers stayed separate. Both versions missed the [Medellín Metro](https://www.metrodemedellin.gov.co/al-dia/noticias/el-metro-modernizar%C3%A1-cinco-de-sus-ascensores-para-prestar-un-mejor-servicio) directions that depend on the platform and passenger need. The alternative lifts are described by location.
- [P&D Solution](https://www.pndacademy.kr/index?s1=way) returned 4 and 9 but missed 7 and 8. The [Hanam clinic guide](https://www.kkeutclinic-hanam.co.kr/about/directions) returned 1 and 2 but missed 5 and 10 for another exit. Both need a reviewer to check the whole set and which entrance it belongs to.
- The other missed conditions concerned the Solana Beach track contingency, wheelchair assistance in Hyderabad and a temporary parking entrance change at Weiwuying. These three were indexed excerpts. Verify the source before treating a missed condition as an unambiguous annotation.
- The excluded Korean university announcement returned the replacement ID but missed the unavailable ID. The same building appeared under a different domain in an earlier round. The result remains excluded.

## Reproduce

Run `python -B tools/conditions_check.py` and `python -B tools/conditions_check.py --fresh` to rescore the saved observations. Full re-reading requires the private source captures with matching hashes. The public registry identifies each source. A changed web page cannot stand in for the original passage without a new label. The next comparison needs independent readers and different operators. Treat every passage here as seen from this point forward.
