# Recovering missing direction labels

In addition to [extracting numbered lifts](local-model-plan.md), test a separate editorial failure. A copied outage instruction can lose the heading that distinguishes getting into a station from getting out. If we have the original heading, keep it. The comparison below concerns a draft with that context missing.

Use official [BART station accessibility pages](https://www.bart.gov/stations). The [16th Street example](https://www.bart.gov/stations/16th/accessible) has distinct lists for entering and exiting. Withhold the headings and ask whether each full bullet applies to entry or exit. The reference label is the publisher's own heading. Do not count this as an elevator-ID, live availability or contact-with-riders test.

## Prior commitments

The 50 downloaded pages include six exclusions. The 12th and 16th Street pages informed study design. We also exclude 19th Street, Warm Springs, Ashby and West Dublin/Pleasanton checked during source discovery. Keep the remaining **44** pages fixed. Digest of the sorted concatenation of four-character file stem and SHA-256 per raw file is `11ce05ec2d9f8bcae98b4975c4a759c094d4d00c716e6ffd2cda87e6a3e8369c`. A separate extraction was committed locally by digest `b8f389de41f9181a1ee5290d2b0129b8f827e121fbf5630c9c59c537169f339b` before scoring.

Use list items under Elevator Outage Options that begin with an unambiguous “Can't enter station” or “Can't exit station” label. Remove the label, decode entities and collapse whitespace. Reject discrepancies between extraction passes before inference. Deduplicate identical bodies across stations. Exclude exact body overlaps with the six discovery pages. Where identical bodies have conflicting roles, score both labels on the unique body and disclose the ambiguity. Never give the model the original title, position, order, alternative bullet, station metadata or expected answer. Keep repeated patterns visible in a separate breakdown by reporting template diversity.

## What counts

Compare a literal direction heuristic, local Llama alone, and the same heuristic with local inference only for its unresolved cases. Wrong assignments produce an extra and a miss. Abstentions or malformed responses count as misses. Preserve the first records. Report micro precision and recall, outcomes per direction, all errors, previously correct assignments lost and 95% Wilson intervals. To meet the sample target a method needs 95% precision, at least the heuristic recall and zero lost correct labels. This is a new task, with no established production baseline. Compare against keeping original headings, which is exact by construction. Do not overwrite any heading.

The pages are real agency data withheld from project development, with unknown exposure in model pretraining. Repeated templates limit generalization. This experiment uses the existing local model and no paid endpoints.
