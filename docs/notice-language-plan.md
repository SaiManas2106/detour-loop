# When a translated notice has no matching title

## Discovery results, December 31 UTC

The [directory plan](https://github.com/SaiManas2106/detour-loop/commit/aafcd36) fixed the remaining sources before collection. Of 223 different addresses, 198 responded with a download. One returned HTML and one returned zero bytes. The other 25 requests failed. Of 196 readable snapshots, 69 had zero alerts. The 8,489 feed entities included 4,333 alert occurrences. Eight had no renderable heading or body. Across feeds there were 3,463 distinct texts when counted within each feed and summed. [Receipts and hashes](../data/relations/directory-screen.json) · [Local recount](../tools/directory_screen.py)

| Candidate feed group | Occurrences | Decision before scoring |
|---|---:|---|
| MBTA | 44 | Familiar Boston operator. Includes escalators and non-lift access issues. Use the subset below only for a language check. |
| MTA across three feeds | 6 | Familiar. The same three disruptions appeared twice. A station, exit or street number is insufficient. |
| Denver RTD, Twin Cities Metro Transit, Translink Queensland, SEPTA and Sound Transit | 10 | Prior sources. Includes ramps, shuttles, station works, a repair update and directions by location. Exit B2 at Judkins Park is not a replacement equipment number. |
| Four French network feeds | 4 | Lexical false alarms. Includes event headings and a school route reference. No lift alternative. |

The filter selected 64 alert occurrences with 318 renderings from 13 feeds. The [operator history](../tools/operator_gate.py), [Twin Cities example](../data/agency-transfer.json) and [Translink examples](../data/group-retest.json) preclude counting the familiar services as new. No additional primary case qualified. Together the four searches account for all 272 directory IDs in the selected pool, including one duplicate address. This is a fixed discovery pool, not worldwide coverage. It misses other formats, inaccessible feeds and notices outside the snapshot times.

## Lock before reading

Use the [MBTA alert feed](https://cdn.mbta.com/realtime/Alerts.pb) snapshot stamped 2026-12-31 12:36:31 UTC. The live address changes. Capture digest `b955e744566793b4052479ce107bb0e05fb24c17f95ce298f1d545564d1fb159`. Include all 14 events with the word elevator or elevators in the English heading. Keep every available language tag, preserving regional and script variants. These 77 views share 14 events. They are neither new agencies nor 77 independent tests. Use only text actually present, exactly one heading then one body separated by a newline where both exist. No fallback translation or new threshold.

[References](../data/relations/notice-languages.json) are AI-assisted, without independent review. The eligible **diagnostic** contains five events recommending 10 distinct event and passenger-ID links. The 45 language-view links include repetitions. Kendall/MIT recommends 866, Jackson Square 790, Haymarket 903, 904, 906 and 907, Kenmore 972, and South Station 918, 919 and 927. Count a repeated number once per event and language. This is an ID task. The ID set cannot establish a journey sequence or service status.

Score the same strings with both frozen readers. Count correct, extra, missed and lost links by role and report the English subset separately. Score an affected number only where it is printed. Science Park repeats 980 in the translated description. Natick Center and Framingham 51 omit the affected number from their translated bodies. Never infer it from adjacent numbers or from another language.

## Editorial check

In the same alert only, compare the exact language tags on the [two GTFS fields](https://gtfs.org/documentation/realtime/reference/). Count bodies lacking a same-language heading, cases where the missing title contains a closure ID absent from the body, and the number of source events behind those checks. Show the original heading separately for human review if available. Keep the local text unchanged. Group by event before presenting the queue. An unmatched tag indicates a field to verify. It does not imply a translation is faulty, that the rider saw either field or that a staff member saved time.
