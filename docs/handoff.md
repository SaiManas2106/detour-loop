# Which lift is meant for which reader?

[Plan](handoff-plan.md) · [Frozen candidate](https://github.com/SaiManas2106/detour-loop/commit/ad7df93) · [Registered labels](https://github.com/SaiManas2106/detour-loop/commit/b22705b) · [First readings](../data/assistance-handoff-results.json) · [Sources](handoff-followup.md)

**Four more correct passenger IDs, no correct ID lost, two wrong suggestions still present.** The extra correct IDs came from three Korean visitor guides. All six expected access conditions were missed. The results support keeping an editor responsible for each bulletin.

## The distinction that matters

The [Asia Culture Center](https://www.acc.go.kr/main/exhibition.do?PID=0204&action=Read&bnkey=EM_0000007769) described different approaches to the same exhibition. Walking or arriving by subway led to lift 7. Parking in garage B led to lift 2. The former reader found neither. The new reader found both but lost the relationship between the arrival method and the lift. Offering those two numbers interchangeably would change the advice.

On [Eland's directions](https://www.elandretail.com/m/culture/culture19.do?boardId=181&pageNo=97), a staff restroom is a landmark. Both readers also tagged the two passenger lifts as staff lifts. On [Uta Mall's page](https://utamall.co.kr/page_Glfc50), lift lobbies locate payment machines. Both readers suggested those two lifts to passengers. These are the only extra passenger IDs in this batch.

## Same passages, different readers

The sample spans five languages. The two versions were compared on the same passages, one per publisher. Each distinct intended passenger ID counts once per passage. A complete list requires an exact match on a positive passage. Indexed excerpts are less certain than directly checked originals.

| New publishers | Reader | Correct | Extra | Missed | Precision | Recall | Exact lists |
|---|---|---:|---:|---:|---:|---:|---:|
| All 22 | Previous | 9 | 2 | 8 | 81.8% | 52.9% | 6/11 |
| All 22 | Current | 13 | 2 | 4 | 86.7% | 76.5% | 9/11 |
| 14 originals | Previous | 6 | 2 | 4 | 75.0% | 60.0% | 5/7 |
| 14 originals | Current | 8 | 2 | 2 | 80.0% | 80.0% | 6/7 |
| 8 indexed | Previous | 3 | 0 | 4 | 100% | 42.9% | 1/4 |
| 8 indexed | Current | 5 | 0 | 2 | 100% | 71.4% | 3/4 |

* **All annotated fields.** In an exploratory check, a passage must also match its labelled closures, conditions, freight, staff, availability and places. Positive passages rose from 4/11 to 6/11. Including controls, 8/22 became 10/22. Unlabelled subtleties can still be wrong.
* **Other roles.** Both versions flagged 1/3 closed units and 2/2 freight units. Both missed 6/6 conditions, the one availability statement and the one exact alternative location. Neither correctly handled the two abbreviated Korean lists. There were no true staff-only units in the new subset, so staff recall is unknown.
* **Dependence on individual sources.** Removing one publisher at a time from both sides gave changes from 0 to +6.8 percentage points for precision and +13.3 to +28.6 points for recall. Removing the one source of both extra IDs leaves precision tied. These are sensitivity checks, not confidence intervals. All gains came from one language.
* **Transit gap.** The indexed [Newport](https://qr.tfw.wales/places/stations/newport) and [Strasbourg](https://cts-strasbourg.eu/en/move/infos-trafic/disruption-details/?line=A) notices gave no numbered substitute. [Montréal](https://www.stm.info/guide-reseau/conseils-trajet/ascenseurs-metro) was a contingency guide. Sound Transit's numbered Kent example, Temple University and a possible Mitsui affiliation were excluded from fresh totals. The 95% target for unseen transit operators remains unverified.

Selection was deliberate and labels were AI-assisted. Do not compare percentages across batches as if case mix were fixed. None of these results verifies live elevator service or actual time saved by staff.

## What changed in the local reader

The [section reader](../handoff_reader.py) connects short instructions to audience headings, keeps transfer steps together, separates an origin from a destination, and preserves printed offsets through whitespace and full-width numbers. A new audience, table or blank line can end the scope. A [role constraint](../audience_role.py) checks for supporting evidence before accepting a learned label. Staff assistance and instructions addressed exclusively to staff have different meanings.

On the same 292 authored phrases, each training split excluded an instruction family and every matching combination of model inputs. The previous classifier made 63 errors, with 14 extra passenger labels and 25 missed passenger labels. The constrained version made 30 errors, zero extra passenger labels and 21 misses. A decision tree made 75 errors and was left out of the reader. A hand-written rule could classify all 292. This shows how regular the training examples are. [Classifier comparison](../data/audience-scores.json) · [Tree and rule comparison](../data/audience-tree.json)

The fixed rule and learned selector produced identical field readings on all 25 passages using the same new parser. Replaying with the old selector also matched. Credit the observed field gains to parsing. This batch gives no evidence that the learned selector adds value beyond the rules.

## Try a repeated lift ID

From the repository root in PowerShell, run this invented example.

```powershell
"Staff only: Take lift 08. Then transfer to elevator 4.`nPassengers:`nTake lift 08." | python -B tools/read_outage.py --model copy
```

Look at `staff` for the first 08 and 4. The second 08 is the passenger occurrence in `recommendation_spans`. The report puts 08 in `shared_purpose_ids` and asks for review. The extra reporting fields were added after scoring and do not change predictions.

## Reproduce the comparison

```text
python -B tools/train_audience.py
python -B tools/handoff_check.py
python -B tools/handoff_check.py --fresh
```

The [144 authored cases](../tools/handoff_cases.py) reached 132/132 passenger IDs, 48/48 cargo, 48/48 worker labels, 24/24 conditions and 12/12 closure warnings. The [previous 19 passages](../data/assistance-handoff-retest.json) now yield 23/23 intended passenger IDs, five cargo units and seven conditions. Both are development checks. Five earlier authored suites totaling 824 passages were unchanged. Of 962 earlier texts, only Liverpool Street gained a location. Boston retained 188 correct links and 132 warnings.

Public checks use authored text and saved field readings. Exact replay requires the private captures and `--captures artifacts`. Add `--history artifacts` to the development run to compare the older archive. The next test should require a separate access condition for each approach, check whether a nearby staff or freight landmark actually limits access, and challenge shortened unit suffixes on further unseen publishers.
