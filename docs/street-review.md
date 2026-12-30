# Can an editor catch a loop without any elevator numbers?

[Two original sources and the test plan](street-plan.md) · [Labels committed before prediction](https://github.com/SaiManas2106/detour-loop/commit/7e7b2d9) · [Saved outputs](../data/relations/street-readings.json) · [Reproduce the check](../tools/street_review.py)

## Buffalo, New York

At Humboldt-Hospital station there are two street lifts. [NFTA's own guide, page 5](https://elements.nfta.com/media/ajeftny5/nfta_metro_rail_alternate_accessibility_options.pdf#page=5), tells passengers to cross Main Street to the opposite lift when one fails. Now imagine receiving a second maintenance notice for the opposite side. **Would you keep either fallback in the bulletin?**

| Simulated street lift outage | What happens to the two instructions? |
|---|---|
| Neither | Neither fallback is triggered. |
| West only | The west entry points east. No contradiction within this pair. |
| East only | The east entry points west. No contradiction within this pair. |
| Both | West points east and east points west. Hold both directions for review. |

The two [frozen readers](street-plan.md) both highlighted **2 of 2** destination phrases exactly. Neither highlighted the earlier crossing as the lift location or added an equipment number. These are mirrored instructions from one plan. The result is a tie between releases.

The evaluator supplied the station, section boundaries and originating side from each heading. The test read the highlighted words from each original passage, matched them to the two supplied side names and ran the existing [cycle check](../engine.py). All four outcomes matched a separate mapping from the locked labels. A missing or ambiguous highlight leaves the mapping unresolved. This tests a specific pair with editorial input. The outages are simulated. No claim is made that either lift was actually unavailable or that another route was accessible.

## Detroit, Michigan

The [Detroit People Mover advisory](https://www.thepeoplemover.com/schedule) dated December 18, 2026 closed Millender Center station while the building elevators were unavailable. Its two substitutes were stations. Both releases correctly returned no passenger or affected equipment IDs and no alternative-lift prompt. This is a new first-party **negative control**. A station closure remains important even without a numbered lift.

## What counts toward generalization

Both operator names and source hosts were new in the project registry. We checked all three passages against 1,584 earlier private passages for digit-masked templates and text containment. No match was found. Neither source supplies a numbered replacement. Detroit adds one eligible outage with zero true or predicted passenger IDs. Buffalo is a separate contingency exercise. The [unfamiliar-operator precision and recall requirement](operator-holdout.md) therefore remains open. The [Salvador misses](cabin-trial.md) remain in the record. All reference interpretations here are AI-assisted and await independent review.

## Verify

- Run `python -B tools/street_review.py` to validate the saved coordinates, counts and label-based scenarios. No network or private input is needed.
- With `pypdf` available, download the [NFTA guide](https://elements.nfta.com/media/ajeftny5/nfta_metro_rail_alternate_accessibility_options.pdf) and run `python -B tools/street_review.py --guide PATH_TO_PDF`. The program checks the document digest and both extracted passages before replaying the frozen readers and testing the extracted destinations. The source PDF has two invalid cross-reference pointers that pypdf ignores. We checked the rendered page against the text.
- On the collection computer, use `python -B tools/street_review.py --captures artifacts` to include the Detroit snapshot and the previous archive. The Detroit page can change. A different version must be treated as a different case.
- For independent review, give two eligible readers the [blind form](operator-panel.md) and original passages before they see this page. Keep their judgments private. A direction question asks which side to use and allows no replacement, another location or uncertainty.
