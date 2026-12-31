# Would number matching do the same job?

This is a retrospective challenge to the [revision example](revision-check.md). The frozen reader’s results and the JFK/UMass and Haymarket cases are already known. Fix the competing rules and scoring below before calculating their totals. Show ties, losses and the strongest alternative. Nothing in this exercise trains the reader.

## Question

A bulletin editor sees a number in an outage notice. Is it a lift the text directs passengers to use, a lift reported affected, both, or neither? In particular, would excluding an affected ID from the recommendations hide a contradiction?

Use every heading and body in the [locked Boston set](revision-check-plan.md), in the same order. Check the original text against its stored digest. Keep all 276 versions of 130 alerts. Do not look up a facility ID, station name, label or later revision to predict a role. Do not publish raw source text.

## Methods

Compare these deterministic local alternatives with the existing standalone reader’s [saved predictions](../data/relations/change-readings.json). This is separate from the Sprite watch, draft ranking and the timer.

1. **Three digits by field.** Every standalone three-digit number in the heading is affected. Every such number in the body is a passenger direction. Use word boundaries after Unicode compatibility normalization. This simple Boston-specific rule also catches a second ID away from the equipment noun.
2. **Equipment words by field.** Same separation, but require a number immediately after elevator or lift, including plurals, optional No., # or a colon. Allow lists joined by commas, slashes, ampersands, “and” or “or”. Accept IDs of any digit length.
3. **Exclude heading IDs.** Use the three-digit rule, then remove affected IDs from the passenger set. This deliberate stress test asks what happens if a reviewer assumes the two roles cannot overlap.

Count each ID once per role per version. Show correct, extra and missed IDs by role. Compare exact agreement on both sets together, paired wins and losses, and simultaneous passenger and affected IDs against the project labels. Repeat with only the first version per masked wording pattern. At JFK/UMass inspect alert 522207 specifically. Include the Haymarket counterexample where the reader missed 904.

Use no thresholds or rule selection after scoring. An extra ID is a mismatch against the AI-assisted labels. It does not measure a false alarm experienced by a human. The same operator and templates recur. This cannot establish performance at new agencies or time saved. The original source is [MassDOT via MBTA LAMP](https://performancedata.mbta.com/).
