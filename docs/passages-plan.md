# Can an editor tell which lift the operator means?

Freeze [5b3aa0a](https://github.com/SaiManas2106/detour-loop/commit/5b3aa0a) before scoring the [December 29 labels](../data/assistance-passages.json). The operator screen runs after the earlier regional, boundary and translation batches. Check aliases and website overlap manually too. A single AI-assisted reading supplied the labels before scoring. No independent adjudication. Retain the first results even if every case fails.

## Evidence classes

* Two first-party Keikyu lift outages name alternatives by location. Read title, date and body through the schedule caveat or last passenger instruction. A Keihan escalator outage in a station PDF separately directs riders to a lift. Join the wrapped note, omit interleaved map labels and keep the heading and dates. Treat it as a different type of disruption.
* Two Meitetsu Nagoya rail guide passages give different lift sequences for different car types. Use the west gate heading, car heading, complete steps and notes including indexed figure captions. These are instructions, not closures. Treat the two routes as one template.
* The Redi facility guide describes access to metro and bus services in English and Finnish. Preserve the four sections with stops and opening hours. These are two related routes in translation from one publisher. Do not count them as separate operators.
* A Meguro closure directs visitors to the B bank. Do not expand an A-side range into numbered members. Keep the introductory notice and dates. A Shinjuku plaza notice withdraws B and lists access times without recommending A. Use the change paragraph and table. Yonago directs people to the car park lift during escalator work. Use the work paragraph including the advice once across duplicate pages.
* Retain a historical Kent notice via Transitland and a reproduced residential maintenance notice from New Jersey separately. Take the former title and directions and the latter repair paragraph through the floor restriction. Remove contact details. Kent is a familiar agency. Compare the Kent instructions with the October passage in the regional batch as two documents. Do not infer simultaneous outages, chronology or operational status.

Keep trimmed displayed text in private captures, retaining internal punctuation. Check hashes, normalized fingerprints and exact Unicode offsets. Do not use station, source or answers in prediction.

## Decision rules

Score unique recommended (passage, ID) links with zero-padding preserved. Include every missed ID and extra. Report distinct groups, the first passage per template, explicit affected-ID warnings and any false outage warnings. A blank denominator cannot pass. For location-only cases score whether a highlighted direction covers the premarked locator. A location cannot become an equipment ID. Compare old and new on identical inputs, reject lost correct IDs or warnings and require at least 95% precision with no reduction in recall on positive unseen operator outages. Keep the earlier 580 tracked readings and 55 confirmed links as regressions.

For the Kent experiment, make each original notice the source once. Try both its own advice and the other notice's advice. Check whether a conflict explicitly names the affected ID. Compare with checking whether the draft's suggested number appears anywhere in the source. These are four scripted editorial decisions on two related records. Count false flags separately. No estimate of staff minutes saved.

Hold back fresh material after any repair. Previously scored examples can only be regression data. No tuning on the final confirmation set.
