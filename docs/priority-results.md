# Norwegian instructions and the cost of an extra prompt

[Protocol](priority-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/1e066d9) · [Labels registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/f78ccfb) · [Sources](priority-sources.md) · [First readings](../data/assistance-priority-results.json)

**The revised reader moved three instructions into the priority queue. One unnecessary check disappeared.** With optional prompts included, both versions brought six out of six instructions to an editor. The main remaining cost is the five facility descriptions still flagged for a look. This small, deliberately balanced sample cannot establish 95% precision.

## New Norwegian guidance

We selected one passage per publisher after freezing the reader. These are first readings of six instructions and six descriptions. Labels are provisional and were prepared with AI assistance. The local software looks for evidence of booking, signalling or securement near a passenger need. A hold asks an editor to verify the wording. A prompt just asks them to look. Neither authorizes travel advice.

| Policy | Useful holds | Useful prompts | Unnecessary checks | Instructions missed | Checks requested |
|---|---:|---:|---:|---:|---:|
| Previous, holds alone | 0 | – | 0 | 6 | 0 |
| Revised, holds alone | 3 | – | 0 | 3 | 3 |
| Previous, with prompts | 0 | 6 | 6 | 0 | 12 |
| Revised, with prompts | 3 | 3 | 5 | 0 | 11 |
| Review everything | – | – | 6 | 0 | 12 |

“Unnecessary” here means no labeled passenger condition in the selected passage. In a real workflow the editor still reads the source. There is no measured saving in time or cost.

- **Where the gain came from.** AtB, Norwegian Air Shuttle and SAS moved from optional checks to holds. Each hold landed on a positive passage. Passage-level agreement does not prove that the right action, deadline or audience was fully captured.
- **Where the reader still needs help.** FlixBus, NOR-WAY Bussekspress and Rødne required optional checks. Vy moved out of the queue. FRAM, Agder, OSL-ekspressen, Kolumbus and Skyss still triggered prompts. Terms about boarding, reserved space and equipment duties can also occur in passenger instructions. We kept both the errors and the original rules.
- **Excluding airlines.** On ten bus, rail and ferry sources the new reader held one of four instructions. Prompts recovered three. Total workload fell from ten to nine, including the same five false prompts.
- **Sensitivity.** Dropping one publisher leaves two or three additional useful holds. Dropping Vy erases the entire reduction in unnecessary prompts. The number of useful referrals gained and lost with prompts is zero under every single removal.
- **Precision and recall.** With prompts, six of eleven referrals were useful (54.5%, previously 50%) and all six instructions surfaced. The three automatic holds were all useful, with recall of 3/6. The prior version made no holds, so prior hold precision is undefined. Counting only the three successful holds would hide half the work.

Try **Quick tour → Review five drafts → What changed for Norwegian editors?** and switch the publisher mix. The [two-reader procedure](field-panel.md#focused-norwegian-session) uses a separate offline form that hides the labels and both readers’ predictions. Independent human agreement is pending.

## Numbered lift outages

**No eligible new transit operator directly supplied a numbered replacement direction in this round.** There is no transit precision or recall estimate. We retained eight different publishers in separate groups, plus one related challenge, to show where the current software fails.

| Source group | Passenger replacements found | Affected IDs warned | Limitation |
|---|---:|---:|---|
| Five building notices | 0/2 | 1/6 | Both replacements came from the same hotel notice. The only warning came from Banff. |
| One building work specification | 0/1 | 0/2 | Distinguish parking users from kitchen deliveries. |
| Two public footbridge sources | No reference IDs | 0/3 | One municipal schedule and one reprint. Neither gives a numbered substitute. |
| Related, indexed footbridge directions | Excluded | Excluded | The same lift can be closed on one date and an alternative on another. |

Both readers returned the same equipment decisions. Neither suggested a passenger ID on the eight new passages. Precision on those suggestions is undefined. They missed the two [hotel alternatives](https://hotel-hewitt.com/assets/pdf/hw-oshirase251102.pdf#page=1) and the [parking alternative](https://www.hokkaido-kyosai.jp/ckfinder/userfiles/files/2shiyosho-00.pdf#page=1). Both readers also missed all four labeled access conditions in these passages. They require manual review.

On the related indexed bridge text both readers output 1 and 2, without closure warnings. The original scorer rejected the overlap between unavailable and replacement cars. We kept its disjoint-role check and the original first readings, then added a separate diagnostic for this one excluded passage. A set of two numbers gives no evidence that the reader assigned the right car to each work period. The [city bulletin](https://www.city.chofu.lg.jp/documents/16683/s20260205_00.pdf#page=4) confirms the works only. See [source limitations](priority-sources.md).

## Earlier passages used in development

| Across 95 prior passages | Previous | Revised |
|---|---:|---:|
| Useful holds, out of 57 | 37 | 42 |
| Useful optional prompts | 14 | 11 |
| Unnecessary prompts, out of 38 descriptions | 20 | 5 |
| Incorrect holds | 0 | 0 |
| Total useful referrals | 51 | 53 |
| Instructions missed | 6 | 4 |
| Total checks requested | 71 | 58 |

No previously surfaced instruction disappeared. The two recovered passages were Bane NOR and Snelandia. The software checks every previous hold and condition span as well as equipment predictions. These 95 passages informed development. Their large reduction in false prompts did not repeat on new material. Do not combine the two comparisons.

## Reproduction and next test

```text
python -B tools/priority_check.py
python -B tools/transfer_summary.py
```

These public commands read saved predictions, check the pairing, separate the source groups and repeat the publisher sensitivity analysis. With the original local captures, run `python -B tools/priority_check.py --captures artifacts` to repeat inference and `python -B tools/priority_check.py --development --captures artifacts` for the older comparison. Private passages and volunteer files are excluded from GitHub.

For the next round, preserve these failures as development examples. Test separate closure periods and alternatives in one notice, including cases where the same lift changes role. Require evidence for each direction and period before giving credit. Keep passenger guidance and facility notices out of the direct transit score. Require a new publisher and a fresh template after freezing any repair.
