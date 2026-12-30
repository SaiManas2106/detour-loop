# Which copying errors would reach an editor?

[Try the four examples](https://saimanas2106.github.io/detour-loop/demo/#copy) · [Recorded decisions](../data/relations/number-edits.json) · [Recount and replay](../tools/number_edits.py)

An editor can copy a number perfectly and still change what it means. At Assembly, 716 identified the closed lift and 719 the suggested lift. At Downtown Crossing, 101 was a street address. In the Tufts Medical Center notice, the original instruction itself pointed to the lift reported unavailable.

Data provided by MassDOT through the [MBTA LAMP archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). [Selection and license](lamp-wording.md). These are historical examples for editors.

## What happened on the desk

| Draft | Cases | What the desk reported | Editorial response |
|---|---:|---|---|
| Copied the heading's lift number into the direction | 117 | 117 blocked lift warnings | Restore and verify the direction. |
| Copied the heading's street number instead | 6 | 6 changed directions, zero blocked lift warnings | Check the ID against the source. |
| Left the historical notice unchanged | 86 | 85 with the same IDs and no number conflict, 1 source contradiction | Escalate alert 1047709 to the operator. |

A check that only asks whether the draft introduced a new three-digit number caught **0 of 123** edits. The desk distinguished a blocked lift from a changed ID on all 123. A simple text comparison would also detect every substitution. The useful distinction is which risk to investigate. The unchanged contradiction survives an exact text comparison.

The six edits involving an address came from two notices. The reader flagged a change. The address interpretation comes from checking the heading. The unchanged controls all still require normal editorial review. The table describes specific warnings, independent of the desk's general review flag. It gives no clearance to publish.

## How to verify

1. Start with the [151 locked Boston cases](../data/relations/lamp-labels.json) and retain all 86 with a named passenger instruction. There are 124 distinct passenger links.
2. Run the entire source as the draft. For each distinct target ID also replace its first standalone occurrence with the first three-digit number in the heading, preserving everything else. Skip only a substitution that would make no change. That one case, 858 in alert 1047709, remains in the unchanged group. The first number in alerts 568332 and 574236 belongs to an address. Verify its role in the heading at replay time.
3. Record the status and the conflicting IDs from the desk's `notice_demo.inspect` prose comparison on the original and modified texts. Use source labels for edit generation. No model selection or training is involved.
4. Run `python -B tools/number_edits.py` to check coverage and recount all 209 decisions. With the original local LAMP capture, add `--captures artifacts` to regenerate the decisions and compare every row. The [guided review](../tools/showcase.py) uses these same decisions.

This is an exploratory stress test of one copying mistake on a familiar operator. The design was checked on this archive before packaging. The edits are simulated, the source notices are real, and multiple drafts share a source. The result cannot estimate the incidence of errors, staff time saved or accuracy on new networks. The [shortlist exercise](impact.md) separately measures the number of lines shown to editors. The [blind review](operator-panel.md) can test whether independent readers agree on which instructions need clarification.
