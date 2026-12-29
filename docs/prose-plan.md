# Can an editor compare two complete notices?

29 December 2026 · Freeze [95e4623](https://github.com/SaiManas2106/detour-loop/commit/95e4623) before the new readings. The previous tool compares a list of IDs entered by hand and some specific draft features. This study tests a proposed automatic comparison of two pieces of prose.

## Source transfer

Run the current standalone reader on [seven labeled passages](../data/prose-sources.json). Keep these tasks separate.

* Two Lisbon Metro refurbishment programs list the units included in the work. Neither tells a passenger to take a particular alternative. Record all numbers under work separately. A list of works is insufficient evidence of an outage.
* A Seoul venue temporarily restricted a passage toward Jayang station. A separate New York notice concerns access to the Oculus and PATH. Both specify other lifts. Keep both outside the rail outage metric. The New York bulletin relays instructions from a previously seen authority.
* One municipal inclined lift outage in Busan is available as indexed official wording. The Denver RTD alternative appeared before in English. Compare English and simplified Chinese indexed versions of that same instruction as a language test. Never count them as separate incidents or new operators.

Keep exact source text private. Strip link wrappers and blank lines. Include titles and article text through the stated project cost for Lisbon, the notice through the sign-off for Seoul, the access paragraphs through the equipment directions in New York and the announcement body for Busan. Use the complete two-sentence alert segments for RTD. One AI reader assigned the reference IDs. Do not claim independent human verification.

## Recommendation changed while the printed numbers stayed the same

Use the original Boston labels and wording in real-boston, real-whole and real-recent in that order. Use the heading and description. Keep the first record per alert with a single numeric facility, an unavailable heading naming it, and at least one separately labeled numeric recommendation in the body. Exclude self-recommendations, missing or ambiguous identity, absent expected numbers and inputs exceeding 1,600 characters. Record exclusion counts.

1. Keep the original as a control. Compare it with a simulated draft that exchanges the affected ID with the first recommended ID in the entire notice. A second draft replaces only the recommendation with the unavailable lift. Preserve every other word. These are controlled copying errors on familiar text. Never present them as published mistakes.
2. Count the exact recommendations detected in each version. Compare a printed-number set, a direct comparison of the two frozen reader outputs and the final desk decision. Score changed drafts separately from original controls. A manual deferral earns no detection credit. Record every error before changing the reader. A matching list still needs editorial review.
3. Record one notice per distinct normalized wording with digits masked and repeated whitespace removed, in addition to the complete set. Never claim operator generalization from a retest. Check every retained positive link for loss against the frozen reader.
4. Reject apparent certainty when either reading is empty or contradictory. An explicit recommendation of a lift the source says is unavailable warrants a hold. Keep incompatible dates, warnings or conditions visible for an editor. The comparison cannot verify live service or route safety. Do not change any original release or the human testing forms.

## Follow-up after the unchanged controls

The original controls compare a notice with itself. To test harmless edits, freeze [8030ab1](https://github.com/SaiManas2106/detour-loop/commit/8030ab1) and use every one of the same 132 Boston eligible notices. Run three separate rewrites. Change every whole word “elevator” to “lift” including plural forms, change the first whole word “unavailable” in the heading to “out of service”, then combine the two edits. Matching is case insensitive. Require at least one substitution, identical printed numbers and the same expected unavailable and recommended IDs.

Count exact role readings, explicit conflicts or differences, manual deferrals and ID matches separately. Count an ID match as successful only if both roles are correct. A missing outage or unrecognized alternative is a loss even if no conflict was raised. Preserve all first outcomes, including errors. This is a stress test of two controlled substitutions on known text. It cannot establish how often editors write those phrases, agency transfer or human accuracy.
