# Can an editor catch a change of route in Norwegian?

[Why we tested this](detour-controls.md#follow-up-before-gathering-more-data) · [Reader freeze](https://github.com/SaiManas2106/detour-loop/commit/a5cf6f9) · [Registration](https://github.com/SaiManas2106/detour-loop/commit/ba2bede) · [Sources](travel-sources.md) · [Preserved predictions](../data/assistance-travel-results.json)

**The extra rule helped with two entrances. It added no new correct holds on the three transport passages.** On the earlier Oslo reports, the improvement appears much larger. That is a development result.

The new local rule looks for a stated passenger need together with an action in the same sentence. In **Test notices** try this invented example in the local desk.

> Dersom du trenger heis, kan du gå via hagen.

The editor sees *trenger heis* and *kan du gå via*. Someone needing a lift **can** go via the garden. Changing the wording to **must** would change the advice. A travel action alone does not give a new lift ID. The reader does not establish that the route is usable.

## Eleven new passages

| Source type | Instructions | Useful holds before → now | Reached with prompts before → now | Unnecessary checks before → now |
|---|---:|---:|---:|---:|
| Passenger transport | 2 of 3 | 0 → 0 | 2 → 2 | 1 → 1 |
| Equipment manual | 0 of 1 | 0 → 0 | 0 → 0 | 0 → 0 |
| Venue guidance | 4 of 7 | 0 → 2 | 3 → 4 | 2 → 2 |

- **Transport.** Fløibanen explains boarding and Ulriksbanen describes an approach. Both still depend on optional prompts. The rule can miss advice where the action precedes the passenger group or is expressed indirectly. Svipper describes equipment and still gets a prompt. Tide’s manual did not trigger a check.
- **Venues.** The clinic’s rear entrance was previously missed. The temporary community hall entrance moved from a prompt to a hold. The student venue and gallery still need prompts. Sentralen stayed clear. The festival descriptions from Kamfest and Vårscenefest still prompted an editor.
- **Tradeoff.** Across this mixed set, one additional check reached a useful passage. No previously captured instruction was lost. Five descriptions include three unnecessary prompts and no false holds. No extra lift IDs or closure warnings appeared. Removing one venue publisher leaves one or two new holds, but removing the clinic erases the entire increase in useful referrals.
- **Limits.** Labels are provisional. This is a targeted sample with only two positive transport passages, both from Bergen. It supplies no evidence about precision for numbered alternatives or measured human time saved. The earlier [12-source Norwegian comparison](priority-results.md) used a different frozen change.

## Earlier examples

The first reading of the [five quoted Oslo passages](detour-controls.md) gave zero automatic holds and one useful optional prompt. After development all five produced a hold, including the four misses. They describe one network. Keep the four misses in the original score. Across eight prior packets, including related material, all 130 passages kept their existing equipment decisions and previously surfaced instructions. The Albany closure warning remains missed.

```text
python -B tools/priority_check.py --travel
python -B tools/transfer_summary.py
```

The public tests use the published labels and predictions. On the study laptop, add `--captures artifacts` to the first command for inference. Add `--development` as well for the 130 earlier passages. The [private paired review](field-panel.md) lets two readers judge these eleven passages separately, without access to the first answers.

The next useful test is a new operator’s instruction where the action comes first, plus a matched description of the same facility without a directive. Keep disputed labels visible. Continue to require separate evidence of the closure, the replacement and the direction to use it before scoring a numbered substitution.
