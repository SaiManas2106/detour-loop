# A missing step can hide in a correct list of numbers

**Test notices → Inspect one notice with the local AI → Three lifts, no lift numbers.** The source takes the reader down, up and down again. The draft skips the upward trip. Both have an empty list of lift IDs. Try changing the platforms while leaving all three movements alone.

![The invented bulletin omits the middle movement. The editor sees the first difference and a hold.](lift-steps.png)

The local desk compares explicit English instructions in one journey. The arrows show the order in the text. Repeated movements can make the original omission ambiguous, so the desk identifies the first visible difference. A warning, condition or missing direction can require manual comparison. A match never certifies the journey. Verify access, times, destinations and assistance with the operator.

## What the real passages test

[Plan](attention-plan.md) · [Locked source labels](../data/steps-sources.json) · [First readings](../data/steps-first.json) · [Controlled edits](../data/steps-trial.json)

Two first-party notices came from [Thameslink at London Blackfriars](https://www.thameslinkrailway.com/service-updates/service-updates/reduced-lift-access-at-london-blackfriars) and [Taiwan Railway at Tanzi](https://www.railway.gov.tw/tra-tip-web/tip/tip00H/tipH41/viewStaInfo/3250). The latter is the maintenance announcement dated November 28, 2026 in the station listings. The other seven passages include four lift outages and one escalator item from the [Thameslink service page](https://www.thameslinkrailway.com/service-updates/service-updates?uq=639148824001700000), [Greater Anglia’s Liverpool Street advice](https://www.greateranglia.co.uk/about-us/news-desk/news-articles/london-liverpool-street-lift-refurbishment-improve-reliability) and indexed [Luas status text](https://www.luas.ie/travel-update). The station feed covers multiple operators. Liverpool Street is a shared station. The Luas status was only visible in indexed text. Counts stay separate.

The initial standalone reader suggested **zero lift IDs across the nine passages**. None specified a numbered replacement. Precision and recall for that task are undefined. The full Blackfriars article also produced no ordered paths in the older reader. The directional instructions there give platforms and movements instead of equipment numbers.

On the two Blackfriars journeys the new rule located the first different movement for all **six simulated reversals and six omissions**. The two unchanged and two whitespace-only controls matched. These are development edits of one article. The local reader saw one journey at a time. The 1,600-character interactive field is designed for short passages. The full article went through the offline scorer for the ID test.

## Would the same check work elsewhere?

The [second study](attention-plan.md#follow-up-after-the-blackfriars-exercise) used the boarding and exit instructions from ten Sound Transit results. These are indexed historical operator passages. The live links returned errors or a changing status list. The [manifest](../data/steps-west.json) preserves the source URLs and passage digests. The same operator appeared in an [earlier study](cross-agency.md). The labels are AI-assisted and have no independent human confirmation.

| Movement comparison | Passages | First exact | Retest exact | First movements found | Retest movements found |
|---|---:|---:|---:|---:|---:|
| All passages | 20 | 12 | 20 | 16/26 | 26/26 |
| One per normalized wording | 13 | 9 | 13 | 13/19 | 19/19 |
| Distinct wording absent as a substring from the prior 62 texts | 11 | 8 | 11 | 12/16 | 16/16 |

On the [first attempt](../data/steps-west-first.json), eight passages went to manual review. All ten missed movements count. In six passages a separate sentence mentioned an adjacent elevator. Two more placed a landmark between the elevator and the movement. The [retest](../data/steps-west-retest.json) accounts for both constructions. No run added an extra movement or assigned a lift ID to any of the twenty passages. Normalization removes punctuation, whitespace and case. This cannot exclude related templates.

A separate equipment check on 62 familiar archived notices recovered **55/55 recommendations with zero extras** before and after the movement repair. These use earlier labels including letter-prefixed IDs. These controls demonstrate retention on known inputs. The independent 95% precision goal at additional operators with numbered alternatives remains open.

## Reproduce

~~~sh
python -B tools/steps_audit.py
python -B tools/step_transfer.py
python -B tools/step_transfer.py --current
~~~

The offline checks validate the saved predictions and recompute scores. Original captions and articles stay local. With those local captures, append `--captures artifacts` to the first and third commands to rerun the current reader. For the original movement output use [the frozen version](https://github.com/SaiManas2106/detour-loop/commit/34c0302) with the second command and the same captures. To test fresh wording run `python -B app.py` and open the local desk. No release makes a live routing decision.
