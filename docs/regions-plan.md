# Which lift does the original notice recommend?

Freeze [adac1cc](https://github.com/SaiManas2106/detour-loop/commit/adac1cc) with the previous [operator protocol](operator-holdout.md). The [labels](../data/assistance-regions.json) were assigned from the original passages before scoring. A single AI-assisted reading, no human confirmation. Predict on text alone. Preserve the first readings and compare any subsequent revision on identical inputs. No operator names, addresses, station-specific numbers or lookups in the reader.

## Selection on December 29

* **New transit operators.** All six unique partial outage entries on the STASY Athens status board, combining duplicated line listings. Use the station status once and its equipment status lines. Skip image captions and navigation. The two Wiener Linien lift notices in the indexed works bulletin use the title and directions through the last alternative, omitting background. No explicit replacement ID. The availability of another lift on a board does not imply a recommendation.
* **Known transit operator.** Three indexed Sound Transit notices with heading, effective time, routes and instructions. Separately, eight indexed historical ST Live alerts, heading and body, excluding the two previously scored IDs and a truncated result. Some discovery pages have been inspected before and may include the same templates or directions. Do not treat these as blind.
* **Reposts.** A Taipei government repost through the shuttle instructions and the Rideau notice in Otranspo through the directions to the west concourse. The latter includes a previously scored excerpt and uses two spellings for the affected asset. Retain both literal labels. Exclude general contact lines.
* **Adjacent use.** A Keelung hospital access notice, subject through item three. The affected group skips a floor. A different group is explicitly offered. Treat the restriction only within the passage. Exclude this source from every transit score.

Use displayed text without markup and retain internal punctuation. Collapse empty lines and trim line edges. Keep the original text outside the public repo. Validate passage and normalized hashes, host and issuer. Scores cannot confer independence on search excerpts. Capture fresh confirmations separately after freezing a repair.

## Scores and editor experiment

Count distinct recommended (passage, ID) links, preserving leading zeros, all intermediate steps, and every option. Score precision, recall, exact lists, extras and misses per source group, then keep one per operator and template. Unknowns count as misses. Require precision of at least 95%, no decline in recall and no previously correct ID lost. A group with no true or no predicted ID cannot establish the target. Preserve the prior 580 readings and the known 55 references. No tuning on follow-up cases.

Separately, try each explicitly affected number as a proposed substitute, one draft per printed ID, using the existing desk comparison. Count specific conflict warnings. A manual referral receives no credit. Try every recommended number as a control and count false **outage** warnings, apart from incomplete lists. Compare with flagging all numbers printed in the source and with the preceding reader. Measure reviews only. No claim about editor hours, actual passenger advice or equipment availability.
