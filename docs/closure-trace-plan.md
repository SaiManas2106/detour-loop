# Which step loses an outage code?

Freeze the [same reader](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and the [211-passage evaluation](https://github.com/SaiManas2106/detour-loop/commit/5164804). No scoring threshold, training example, model, input adapter, reference, or first reading changes. The [Rouen misses](rouen-plan.md) are known. This is a retrospective investigation with a prospective diagnostic design. Neither the retest nor the constructed examples extend the new-operator passenger score.

## Trace the actual wording

1. Verify the four saved Rouen inputs and both original releases. Keep the assistance schedule as a negative control. For each of the three codes in an outage heading, check the exact occurrence in the original text, its shape under the relation reader’s ID rule, the presence of a closure cue in the heading and in the body, the mention with its original span, document bindings and the final affected and passenger IDs. A code in a heading is evidence of how the notice labels the closure. Its physical asset identity is unverified.
2. Compare the same four incidents in both saved service feeds. Match by incident number, never by order. Report whether the original printed code survives. Never count the second feed as another operator, an independent event or a new test passage. The processed version was already known to differ. Check the passenger endpoints separately.
3. On the full frozen panel retain every passage with an affected-ID reference, including explicit empty lists. Exclude missing labels, including the 151 Boston passages with passenger-only labels. Count exact links and show each source group separately. Partition misses into those with an exact code proposed by either the relation or document probe and those with neither. Count both earlier and current affected links lost or gained. A hit anywhere in a passage cannot demonstrate correct binding. The two probes do not cover the entire reader.

## Vary one thing at a time

Construct a fixed French grid with IDs `47`, `BX47`, `1ABC7`, `1CMR5`, `EK653` and `1CMR4`. Cross each ID with four forms (immediately after the noun, in parentheses after the noun, after a fictional location in parentheses, after a fictional location without parentheses) and three suffixes (HS, hors service, indisponible). Use the same singular noun and fictional place throughout. Separately test the order used in the original heading, with the code following HS. Repeat each ID in one plain English closure and in an explicit French passenger instruction. Do not select a best prompt or rewrite an original notice. Treat a short or partial ID as a different prediction.

## Follow through to the editor

Use the actual private desk inspection function for each original Rouen outage with the printed code in two constructed drafts, one French and one English. Add the same pair with the unrelated number `82` as controls. Score the exact draft ID, a specific warning against it, a general hold and an unavailable comparison separately. A missing comparison cannot earn credit as a warning or be interpreted as permission to publish. A different number is never a verified route. Keep raw notices outside Git.

## Passenger target

Recheck all eligible operators and every omission using the [existing decision rule](operator-holdout.md). New candidates must be first-party transit outage instructions naming an alternate or intermediate lift. A lift out of service, an exit number, a station guide or a replacement bus line cannot fill that role. Keep any qualifying new references separate and commit them before inference. No new operator with a positive means no new evidence of recall.
