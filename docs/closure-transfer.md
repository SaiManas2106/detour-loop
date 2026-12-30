# Can an editor tell which lift is closed and which entrance to use?

## Decision before implementation

Start at [757539e](https://github.com/SaiManas2106/detour-loop/commit/757539e). Treat every earlier excerpt, including the two [affected ID misses](wayfinding-results.md) and two [entrance descriptions](wayfinding-confirmation.md), as familiar. Preserve the earlier endpoints, saved coordinates, passenger model and weights. Add narrowly scoped evidence for explicit unavailable equipment and passenger directions. The editor must still review every recommendation.

**Risks.** A track, exit, floor or time next to an outage could become a spurious equipment ID. A second lift could inherit the first lift's closure. A reopening, hypothetical condition, inventory listing or negative could look like a restriction. The side of an entrance, a destination floor and an instruction for goods could look interchangeable.

**Tests before looking for outside data.** Vary equipment IDs, suffixes, punctuation, clause order, destinations and sides without looking up agencies. Exercise the actual editor on proposed drafts. Require exact original offsets, successful detection of reuse of a restricted ID and no new blockage of an unrelated option. Compare every earlier archived reading for lost passenger links, new restrictions, lost conditions and place evidence. Report every change. An improvement on this set counts only as a retest.

**First readings after the freeze.** Search official operator and public authority sources, then separate venue and other controls. Look for actual closures with explicit replacement numbers, including other operators and languages. If a number names a failed unit only, count it only in the affected field. Separate new publishers, repeated operators, indirect sources and different document roles. Screen hosts, known aliases, exact and normalized repeats, masked templates and text embedded in a longer source in either direction. Lock original-language fingerprints and AI-assisted labels in version control before prediction. Include every locked case and preserve misses. Never adjust the reader on this confirmation group.

For each endpoint count correct, extra and missed passenger links and affected links separately, including any lost correct link. No precision without predicted links and no recall without labeled links. Count an exact place only if both the distinguishing occurrence and its instruction are found, with false prompts on controls reported separately. Use the same [operator protocol](operator-holdout.md). A small or targeted group cannot prove population accuracy.

**Business and human evidence.** Demonstrate the decision with a wrong draft paired with an unrelated control. Distinguish problems the desk explains from observed human time savings. Keep the existing participant exercises, codes and recruitment permissions separate.

## Development and stability

The [reader](../closure_evidence.py) pairs a printed equipment code with a local restriction. It allows certain German track descriptions between the lift and its status, and explicit Italian statements with the restriction before or after a named unit. It can preserve a spaced prefix or leading zero. The [entrance reader](../lift_locations.py) also checks short Japanese directions, such as a lift by a gate leading to another floor. Names of agencies and stations are not used in matching.

| Development check | Before | Revised |
|---|---:|---:|
| Explicit warning when an English draft reused the closed lift | 0/24 | 24/24 |
| Same warning on a different ID | 0/24 | 0/24 |
| Previously missed affected units, familiar retest | 0/2 | 2/2 |
| Previously missed Japanese entrance locations, familiar retest | 0/2 | 2/2 |

The [draft exercise](../tools/closure_edits.py) crosses four fictional German and Italian constructions with six codes. A second English draft names a different unit each time. The editor must still verify both drafts. A simple hold gets no credit. Controls test whether the same specific warning appears for the unrelated ID. Examples are deliberately constructed around this feature.

On all 1,388 earlier archived texts, four outputs changed. Two gained the correct affected lift, two gained an entrance location and one of those gained a missing instruction highlight. No previous recommendation, restriction, condition or place disappeared. These four texts informed development. They cannot establish performance on another operator.

Run `python -B tools/closure_edits.py` and `python -B -m unittest discover -s tests -p test_closure_evidence.py`. Add `--captures artifacts` to the first command for the private archive comparison. The [first location scores](wayfinding-results.md) and [second group](wayfinding-confirmation.md) remain frozen.

[First outside readings](closure-results.md) cover three ferry outage passages from two operators, followed by separate guides, controls and related networks.
