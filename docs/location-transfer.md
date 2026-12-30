# What if the only way to identify the lift is a place?

## Decision before development

Baseline [348854a](https://github.com/SaiManas2106/detour-loop/commit/348854a). Treat every earlier source including [Taichung](authority-check.md) as familiar. The Taichung reader correctly left the ID blank but failed to flag an instruction to use the opposite lift. Keep both earlier readers available. Freeze the trained weights and the numbered equipment logic.

1. Add location evidence only for passenger instructions. Check negation, destinations reached after the lift ride, numbered platforms and exits, unrelated buildings, staff use and closed alternatives. Retain the original spans. An instruction to use an unnumbered lift never authorizes inferring an ID or a working route.
2. On fictional notices, pair each instruction with a changed place, a removed place and an unchanged instruction. Count explicit location comparisons for the edits. A generic manual hold earns no detection credit. Require exact location evidence on both sides for a changed place and a missing draft location for an omission. Also count false changes on unchanged cases. Stay on manual review even if the location matches. Report the full denominators, including misses. These examples test the feature and cannot measure editor time.
3. Before looking for new publishers, freeze the code and compare all available earlier archived texts for lost recommendations, restrictions, conditions and locations. Keep the 268-passage results separate. No human responses enter training or scoring.
4. Seek real passenger notices from unfamiliar transit operators, including explicit numbered replacements. Use the [prior operator rules](operator-holdout.md). Keep direct, indexed and non-operator material separate. Flag earlier hosts, affiliates, duplicate texts, repeated templates and repeated publishers. Fix source, original-language fingerprints and AI-assisted labels before prediction. Count all preselected eligible material, including failures.
5. The first location comparison measures one instruction per excerpt. A correct positive needs both an instruction highlight and the exact printed distinguishing place. A destination reached afterwards, affected lift or tentative suggestion is insufficient. Report highlight-only results and extra prompts separately. Never include a location in the numbered-ID denominator. Keep first results intact. Any correction after scoring needs a new group.

## Separate human check

The existing six-notice pilot measures agreement on printed numbers. Its answers do not measure where to find an unnamed lift. Prepare a separate offline, untimed exercise with the search methods and expected answers hidden. Use different scenarios for the public walk-through. Measure whether a reader catches a changed or missing location and whether an unchanged line is needlessly escalated for a wording change. Keep answers private and report only verified external responses. No participant results from automated checks.

## Development checks

A shortcut such as “Hold everything” would flag every difficult notice and explain none of the edits. We require an explicit comparison of the printed place in the notice and the revised draft. The local reader still asks an editor to verify the route even if both locations match.

| Fictional edits in nine languages | Earlier | Revised |
|---|---:|---:|
| Flagged a change with both places identified | 1/14 | 14/14 |
| Identified a missing location with the original place intact | 1/14 | 14/14 |
| Recognized the same place in an unchanged line | 1/14 | 14/14 |
| Falsely reported a place change on an unchanged line | 0/14 | 0/14 |

The [42 edits](../tools/where_lift.py) use 14 authored instructions. They exercise nine languages with several shared constructions. We chose the examples to exercise the code. These results cannot establish accuracy on new sources. Check the [contrast cases](../tests/test_lift_locations.py) for freight, staff, negation, exit labels, Unicode offsets and wrong-side instructions.

The [new reader](../lift_locations.py) looks for an instruction, lift noun and bounded location within a sentence. It adds only spans. It never uses an agency name to select a rule or supplies a number from a landmark. It compares normalized printed wording, so paraphrases may need review. A recognized phrase can be incomplete. The desk never certifies that a lift works.

Across 1,368 distinct earlier texts, the first reader added six place spans and three instruction highlights. After the [external check and revision](wayfinding-results.md), the reader adds eleven place spans and three highlights relative to the same baseline. All earlier evidence remained, with no change to the other prediction fields. This is a stability check on familiar examples. The earlier Taichung instruction now has a highlight and a place. Its [first missed result](authority-check.md) stays intact.

Run `python -B tools/where_lift.py` from the repository root. Add `--captures artifacts` with the original private captures for the archive check. The older published results continue to use their original reader.
