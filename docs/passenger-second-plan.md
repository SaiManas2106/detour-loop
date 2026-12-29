# A second freeze for passenger restrictions

[First frozen reader](https://github.com/SaiManas2106/detour-loop/commit/3e749c3) · [First cohort](passenger-followup.md) · [First predictions](../data/assistance-passenger-results.json)

First readings on 19 passages gave 7 correct, 1 extra and 5 missing passenger IDs, compared with 7 correct, 4 extra and 5 missing before the change. The two directly retrieved transit disruptions contained no numbered replacement. Across other sources the reader still proposed a freight lift, incorrectly applied a staff restriction to a visitor instruction, missed a numbered sequence and a shared suffix, and found none of the four expected status warnings or four restrictions. Both versions found the two exact places.

Treat these passages as development from here. Keep the two original readings immutable. Test a second iteration on different sources. The next reader must distinguish instructions to load items from advice for a passenger to use a freight elevator. Stop worker restrictions at a new audience and distinguish asset inventories from instructions. Test numbered steps, shared suffixes, printed time windows, negative wording, ranges and status context. Keep roles and incomplete evidence visible to the editor. Reject changes that lose a known correct passenger ID, warning or exact place in paired labelled tests.

Commit the reader before looking for the next new sources. Register another batch and its exclusions before scoring. Screen against this cohort too. Publish the entire follow-up, including misses, with operator outages separated from other types. Do not select or tune a third version on that follow-up.
