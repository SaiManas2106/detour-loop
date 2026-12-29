# A second check after the list change

Freeze the reader at [4f85942](https://github.com/SaiManas2106/detour-loop/commit/4f85942). The [labels](../data/assistance-boundaries.json) and [role changes](../tools/list_challenge.py) precede scoring. Score both readers once with the same inputs. Keep the results even on failure. No training on either set.

* Six Los Angeles Metro archive passages. Take the Slauson press release through the dispatch instructions and the elevator paragraph, including the alternate buses, from each of five transit forecasts. Treat those forecasts as a single template.
* Two DB InfraGO boards with out-of-service entries identified by track. Read the equipment headings and first status lines once. Omit repeated status and operator labels. Exclude Kirn from the simple-ID task because it includes compound asset references.
* Separately, the first three elevator updates for Metra via Transitland, heading and body, and the Union Station elevator update on Delayed Trains. Keep these out of the direct operator results.

Use indexed text, remove blank lines and trim line edges. No passenger replacement number or simple affected ID in any passage. Count invented IDs in either role. These controls can expose a false positive, never validate precision or recall. One AI-assisted reading, no independent annotation.

Separately, try ten invented sentence patterns with each number in every slot and a second set with leading zeros. Compare individual labeled IDs and warnings, retaining every loss and false alarm. Group rotations by pattern. A changed number in the same sentence does not count as another independent notice. Do not mix these scores with transit observations.
