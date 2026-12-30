# Do editing checks survive real revisions?

[First Boston study](lamp-wording.md) · [Local selector](../tools/update_wording.py) · [References before scoring](../data/relations/update-labels.json)

Freeze the reader at [c55d8b2](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2). Compare the same two releases as the [operator test](numbered-validation.md). Boston is familiar. This exercise cannot satisfy the new-operator target. Keep the results separate even if every ID is correct.

## Selection

Data provided by MassDOT through the [MBTA LAMP archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). [Field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) · [Developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf)

1. Use the same dates as the first study. From 1 January 2019 to just before 28 December 2026 UTC, keep elevator closures with a nonblank description. Use the original heading, a newline and the full description. Retain the modification time and alert ID.
2. Take only strictly later revisions whose body never appeared among the 524 first descriptions. Keep the earliest instance of each such body, with ties resolved by alert ID, heading and facility. Order the 177 candidates by alert ID, modification time and body.
3. Exclude normalized bodies already in the first descriptions, the original project fields or earlier retained rows. Exclude exact body or passage matches against the 1,403 earlier fingerprints. Keep all 110 remaining revisions of 88 alerts. The text is private. Store only digests, flags, keys and reference IDs.
4. Flag alerts shared with the 151 earlier Boston examples and check against the local passage archive for stripped-text matches, masked full-text patterns and descriptions contained in prior passages. Results on the stricter subset remove every flagged row and take the first remaining row per alert and per number-masked pattern in file order. Repeated language and facilities can still occur.

## What counts

AI-assisted review of the original numeric contexts, with full sections checked for ambiguity. These are provisional labels. Passenger IDs include numbered intermediate lifts and choices such as 919 or 927. Closed IDs include duration-limited outages, affected lists and second closures in the body. Neither a feed key alone nor a street address, bus number or telephone number counts. Alert 533160 both reports and recommends 858. Score both roles exactly as printed, then check whether the editor identifies a conflict.

- For each release report correct, extra and missed links per distinct revision and ID, precision, recall and lost correct links for both roles. Also show the first revision per alert, the first per masked pattern and the stricter subset. Report undefined denominators. Do not select thresholds after scoring.
- Use the existing [draft test](identity-plan.md) on the unmodified notices. For each distinct reference ID in either role try one constructed English draft `Use lift {ID}.` Split closed only, both roles and passenger only. Separate an explicit warning about that ID, a general hold, a direction hold, an unheld comparison and an unavailable comparison. A single ID may omit other necessary instructions. A hold alone cannot establish that the draft is wrong or that an editor saved time.
- Show coverage of the short-notice editor’s 1,600-character limit. Keep longer notices in the extraction results. Preserve every first reading. No edits to the live reader or index.
