# Testing unfamiliar wording and equipment identifiers

Recorded before inspecting the language test sets. The reference baseline is the Python reader in a0eaed4. Preserve all first scores, including failures.

The unit is the set of other elevator IDs explicitly offered to a rider in one piece of advice. Ignore the source lift itself. Include required and optional instructions, exclude warnings, descriptions and fallback suggestions that depend on a future reopening. Use uppercase IDs and ignore spaces or a dash between an equipment prefix and its digits for comparison. Never strip a meaningful prefix, suffix or leading zeros. Preserve exact original offsets for display.

- Compare the original numeric reader, a basic literal identifier search and the upgraded reader. Count exact messages, true, extra and missed links, precision, recall and false alerts on negative controls. Publish every disagreement.
- Develop using only the labeled development examples, the Boston regressions, and public documentation. Freeze the upgraded reader before opening any test prompts or labels. Use an independently written challenge in English. If enough real data can be obtained, evaluate a separate held-out set of external agency instructions. State how an agency's data were sampled and whether the source is a bulletin or a static alternative. Do not invent simultaneous outages.
- Target at least 90% link recall and 95% precision on each new set. A set without positives cannot demonstrate recall. No adaptation on test rows counts as unseen success. Keep the 98 Boston pairs and recorded Sprite decisions reproducible or disclose any changes. Verify agreement between browser and Python for every tested instruction.
- Measure forecast quality separately on subsequent time periods. A forecast may help choose which source an editor should revisit first. It cannot certify restoration, harm or the status of physical equipment.

All thresholds are project goals. No selection criterion from the competition is implied.

## Second freeze

The first reader missed the English targets. Keep the results from 751dda0 and the original grammar verbatim. Treat the 48 previously hidden English messages as regressions from now on. Improve separation of rider directions from maintenance, signs, proposals, revoked directions and meeting points. Preserve the distinction between a downward journey and an outage, as well as IDs with meaningful prefixes and suffixes.

Before opening a fresh independent 48-message English set, freeze the revised grammar and original labels. Score the same measures. The first 24 are ordinary and the last 24 are deliberately difficult. Neither group measures real-world incidence. The new reader is for editorial triage only. Compare the same literal and numeric baselines and keep all disagreements.

## Final evaluation protocol

The second freeze recovered 30 of 33 references but added ten, again below the precision target. Preserve those results. Treat the second 48 as development material. The next reader requires a passenger direction, a destination or a compact sign. It also checks for past tense, speculation and staff-only actions. A list of suppressed IDs lets the editor audit the decision.

Freeze this reader once, before access to the separately authored final 80 notices. Evaluate the original numeric reader, format-aware literal match and revised reader. Include ordinary and difficult halves. End iteration here regardless of the result. These challenges come from independent AI authoring passes, without a human reference standard. Returned links are suggestions for a reviewer.
