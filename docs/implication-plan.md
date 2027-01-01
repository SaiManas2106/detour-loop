# When an instruction answers a question indirectly

## Why another test?

The [booking study plan](booking-plan.md) concerned detail cues. On the [locked set](https://github.com/SaiManas2106/detour-loop/commit/6330a68), the candidate retired four false prompts on 105 clear pairs, from 22 to 18 with 63 useful warnings preserved. On 67 booking pairs, false prompts fell from 18 to 14. It passed the optional check. The 95% target was missed.

On the 22 indirect answers specified before scoring, the result was flat. With all three passages shown, 11 still triggered warnings. Nine of those warnings recommended comparing another line. The first study is finished and its record is preserved. Its sample is now development material.

## Separate decision

A selection can be sufficient even when another line ranks higher. For example, an instruction to select the passenger count can tell an editor that several passengers may be booked together. The [additional check](../implication_review.py) looks for an instruction or an alternative transaction on the selected line. It may keep an alternative as visible context without prompting a change. It cannot remove a scope conflict or select a citation. One of the two frozen CPU models must give a nonnegative score. A positive match is a cue for the editor, never an approval.

- Freeze the check before sourcing eight more English-language passenger transport or ticketing FAQ sites. Use the same [booking sampler](../tools/booking_panel.py), eight-entry and four-match minimum, exclusions, passage order, [sufficiency rubric](booking-plan.md) and attribution policy. Exclude 1,759 previous normalized questions and all previous study domains. Use the first eligible eight sites in the chosen search batch order. No repeat until success.
- Commit source hashes, key and scorer before inference. As before, mark indirect D answers before inference. A stated alternative or an instruction that implies the requested decision qualifies. A literal yes or no giving the policy directly is not indirect. Include both useful and insufficient selections and all excluded cases.
- Compare the first booking check with the additional rule. Measure false prompts on the premarked indirect selections with all three passages available. Count how many of those answers received the new evidence label and how often that label also matched insufficient or uncertain selections. The standalone label is diagnostic only. Never count the same selection in multiple settings as different evidence.
- Keep the 95% target and precision comparison on all clear published versus nearest pairs. Report the two alternatives and the three-passage setting separately. Test both ID orders. Release the additional check only if it reduces false prompts on the premarked indirect answers in the three-passage setting, loses no useful warning, creates no new false or uncertain prompt, preserves or improves overall clear-pair precision and recall and passes practice and development checks. Otherwise keep it outside the editor. Do not combine the two studies or tune on the result.
