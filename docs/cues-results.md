# How much work does a second prompt add?

[Plan](advice-results.md#next-check-fixed-before-collection) · [Frozen prompt](https://github.com/SaiManas2106/detour-loop/commit/b0c38ff) · [Registration](https://github.com/SaiManas2106/detour-loop/commit/48fc716) · [Sources](cues-sources.md) · [Observations](../data/assistance-cues-results.json)

**Eight more prompts surfaced three additional instructions and five facility descriptions.** A volunteer or editor still needs the source. These passages are independent of the previous 20 publishers and have provisional labels.

| Method | Referred out of 19 | Useful out of 11 | Missed | Unnecessary out of 8 |
|---|---:|---:|---:|---:|
| Previous reader | 3 | 3 | 8 | 0 |
| Condition hold | 3 | 3 | 8 | 0 |
| Hold or optional prompt | 11 | 6 | 5 | 5 |
| Any passenger keyword | 11 | 6 | 5 | 5 |
| Check all | 19 | 11 | 0 | 8 |

**The broader queue matched keyword search.** Its value here is showing which three cases have specific evidence for a hold. The remaining eight prompts need judgment. Withholding any one publisher leaves two or three additional useful prompts. The optional checks surfaced [AG EMS](https://www.ag-ems.de/planen-service/barrierfreies-reisen), [SNAV](https://www.snav.it/informazioni-utili) and [Tea Gardens Ferry](https://theoriginalteagardensferry.com.au/wp-content/uploads/sites/7557/2026/02/AccessabilityStatement.docx_.pdf). Five descriptions of accessible buses, stops and vessel spaces would cost an editor another look. The optional prompt changes no hold, lift, restriction or closure decision.

All five misses were in Swedish and Danish. Of the seven sources in these languages, two were controls. The other 12 publishers include six instructions. All six were surfaced, three by a hold and three through the optional prompt. This breakdown explains a limitation after the fact. The two language groups differ in content too.

The comparison on the [previous 20](advice-results.md) motivated this feature. Its broader queue prompted ten additional checks, seven useful. That exploratory result did not carry over in full. No precision target, staffing savings, safety outcome or independent human agreement follows from this sample.

Run `python -B tools/cues_check.py --fresh` to audit the public readings. With original local captures add `--captures artifacts` to re-run the frozen versions. Omit `--fresh` for the earlier development comparison.

## Next check

Keep these two evaluations and their predictions intact. Develop a separate rule on invented Swedish, Norwegian and Danish examples. Require an assistance need, an action and evidence that it concerns advance arrangements. Reject unrelated reservations and negated requirements. Leave equipment predictions alone. Lock the change before collecting a new group of at least ten transport publishers. Include Norwegian, both instructions and descriptions, and at least one control for each language if available. Compare condition holds, an audience search, and the optional second check separately. Report gains by language and with any one publisher removed. Do not select or edit sources based on predictions.
