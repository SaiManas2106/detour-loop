# Do identical lift IDs mean the draft preserved the instructions?

29 December 2026. Freeze [c9b5945](https://github.com/SaiManas2106/detour-loop/commit/c9b5945). The [first comparison](prose.md) swaps an unavailable lift with a recommended one. This study leaves the unavailable lift alone. It asks whether an editor could spot a different mistake even when all recommendations are still present.

## Known Boston cases

Take all 35 notices with two or more distinct recommended IDs among the same 132 Boston examples. Use the complete heading and description. No case is new agency evidence. Keep the affected ID fixed. The following judgments were made by one AI reviewer from the source texts before running the comparisons.

* Exchange every occurrence of the first two distinct recommended numbers in body order. Keep the other words in place. In 31 notices this assigns a number to a different step, location or direction. In 333844, 344976 and 366754 the two lifts are offered together with “or” and have no separate qualifiers. Reversing that bare choice is a control. Treat 333148, a pair joined by an ampersand, as ambiguous and report it separately.
* For the 22 notices below, the body starts with two separately introduced parts. Move each part as a whole, including its introduction. That is a control. Then exchange only the introductions, leaving the instructions in the same order. That changes which passengers receive each instruction. A third exercise moves both parts together with their introductions and applies the number swap. Keep the two bare choices as controls.
* Add one ordinary vocabulary control per notice. Replace elevator with lift, including plurals, and unavailable with out of service. Include all 35 in this check. Reject any invalid edit. Never count the ampersand exchange as a success or failure.

| Alert IDs with two introductions |
|---|
| 332630, 332648, 334512, 335965, 336398, 337027, 337625 |
| 344976, 346873, 347887, 350502, 364423, 364805, 365752 |
| 366164, 366754, 366763, 377227, 395539, 412647, 651832, 1052589 |

## Score and scope

Compare the earlier full-draft checker with a numeric sequence check and the revised desk. The sequence check compares all occurrences of the labeled alternative numbers in reading order. It even gets the correct set of IDs from the labels. Give credit only for an explicit difference on a changed draft. Count a manual deferral separately on both changed and correct drafts. Verify the extracted IDs against the original labels every time. Preserve failed cases. Report controls that would prompt an unnecessary discrepancy investigation and changed drafts the editor would still need to detect unaided. No time, money, published errors or human accuracy can be inferred.

Check all previous Boston drafts, including the 396 wording controls, against the new comparison. Keep the original training and prior test scores fixed. The reader must keep the original evidence positions and hold for human review even when no difference is detected.
