# Which passenger lifts never reached the final suggestion?

[First municipal reading](cabin-trial.md) · [Reader comparison](../tools/reader_coverage.py) · [Candidate IDs by source digest](../data/relations/candidate-audit.json) · [Blind adjudication](operator-panel.md)

An empty suggestion can mean the notice names no lift, the reader missed the number entirely, or it found a number and left it out of the passenger instruction. A transit editor needs the original notice in all three situations.

## Frozen comparison on 181 original passages

We reran both releases on the same inputs and required the archived outputs to match before counting. For each expected passenger ID missing from the final output, check whether the relation extractor or the document binding routine can produce that identifier anywhere in the passage. Probe both independently, including candidate roles that would be rejected. A match can belong to another sentence or role. This diagnostic can locate a gap, but cannot prove why a particular candidate was rejected.

| Evidence | Notices | Correct / expected passenger links | Extra | Missed with ID present in either probe | Missed with ID absent from both |
|---|---:|---:|---:|---:|---:|
| [New municipal operator in Salvador](cabin-trial.md) | 2 | 0 / 2 | 0 | 0 | 2 |
| [New c2c and HTM operators](frozen-operators.md) | 2 | 0 / 0 | 0 | 0 | 0 |
| Other cases in that batch, including a campus instruction | 10 | 0 / 2 | 0 | 2 | 0 |
| [Earlier mixed development retest](relations-field.md) | 16 | 11 / 12 | 0 | 1 | 0 |
| [Familiar Boston archive](lamp-wording.md) | 151 | 124 / 124 | 0 | 0 | 0 |

Each count identifies a distinct (passage, ID) pair. Keep the samples separate. No numbered alternative appeared in the two new primary operator notices. Salvador contributed a single positive municipal event. The passenger precision target for unfamiliar operators remains open. The labels are project judgments. The public survey measures editorial decisions on different examples.

## What to test next

- **Can the reader find the equipment?** Both Salvador IDs were absent from both probes. Test equipment named by context, including numbered cabins linked to a named public elevator. Contrast these with numbered train cars, rail platforms and counts of operating units. An isolated word for cabin is ambiguous.
- **Can the reader determine who should use it?** Both IDs from the campus procedure and the single ID in the indexed club repair were present in the probes. The final suggestions left them out. Test conditional and fallback directions separately from equipment identification.
- **Would a change discard working behavior?** Three correct Boston links were absent from both probes. The rest of the system can still find them. A filter that requires either probe before prediction would discard those correct links.

This is a diagnostic of the frozen release. No training, changes to thresholds, translation or input repairs were applied. Retain all exposed passages for regression testing. Compare a future revision on new operators and templates under the [existing decision rule](operator-holdout.md).

Run `python -B tools/reader_coverage.py` to recount the saved IDs. Add `--captures artifacts` with the full private sources to reproduce both versions and the two probes. This check reads only the registered source packets. It never loads human answers.
