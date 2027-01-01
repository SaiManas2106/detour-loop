# Which passage should the editor inspect first?

The [six-site study](alignment-review.md) saw no decision gains. It exposed a distinction between the choice to request evidence and the order in which an editor can investigate. Multiple plausible passages can still disagree. A request to review the alternatives must not dismiss a warning.

Freeze [the optional cross-check](../reading_order.py) before selecting any new sites. Keep the two existing independent scorers, the [earlier fit](../passage_support.py) and the [alignment fit](../aligned_evidence.py), unchanged. Use the same fixed log(3) score threshold for each, without optimizing on earlier results. Order by independent score, resolving ties by content fingerprint. No Llama voting or operator requests in this second comparison. It is a separate CPU ranking study, not a second test of the decision override.

Use the first four further eligible passenger FAQ sites with the earlier rules. Exclude all preceding searches and fingerprints, including the six most recent sites. Fix passage sufficiency and indirect labels before scoring. Check reversed order, every single withdrawal and all three texts. Compare at the same one-passage budget. Primary settings are the posted response with one competitor and the two competitors alone.

Report how often the first text is sufficient when any answer exists, and how often the first choice itself is marked indirect among cases containing indirect evidence. Count unsupported first choices separately on clear gaps. Also measure each scorer if only a top choice at or above the shared threshold is shown, including all cases in recall. Count all individual losses, gains and changes with and without each site. A high score is not a probability. A ranking that always displays one passage necessarily returns something on every gap.

Require 95% precision on thresholded choices, more indirect hits and no individual lost valid or indirect choice before considering a future change to default behavior. Neither method in this comparison may automatically cite a source or remove a warning. Keep results separate from automatic reader precision.
