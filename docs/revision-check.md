# Which instruction changed?

In 88 seconds, the recommended elevator in Boston’s JFK/UMass alert 522207 changed from **830** to **831**. The notice still listed **831** as unavailable. Both frozen readers found the conflict in the second version. The editor now also sees which earlier recommendation to check. The earlier recommendation is never treated as advice for the current situation.

## Try it

[Open the read-only exercise](https://saimanas2106.github.io/detour-loop/changes/) without signing in. To build it locally, run `python -B tools/change_demo.py` and open `artifacts/Revision-review.html`. Reveal an update, choose the editor’s response and check the reason. The four recorded comparisons show a contradiction, a lost warning, a changed facility and a missed alternative. This exercise runs offline and contains no source passages or text inputs.

To try successive versions yourself, run `python app.py` and open [Test notices → Compare revisions](http://127.0.0.1:8765/changes). Enter one operator, station and alert, then two to six versions in chronological order. Include the facility reference if available. The private page sends text to the local Python reader when you press **Review changes**. It does not save it, query Pinecone or post anything. Open **Compare every wording change** to see edits independently of the model, including digits the reader missed. Use **Clear series** for the next notice. The existing [public guided tour](https://saimanas2106.github.io/detour-loop/demo/) and recorded Sprite trace stay separate from this local comparison.

## What the editor gains

The original desk already reopened a decision when the wording changed. The [comparison](../revision_check.py) shows which IDs the reader no longer detects and the last version that supplied each role. It preserves those questions through repeated omissions. A change of operator, station, alert or facility starts a fresh comparison. A draft can never be cleared by a missing ID. When a number appears as both closed and suggested, verify the contradiction before reuse.

| What happened across 146 edits | Observed result |
|---|---:|
| Changed equipment reference, requiring a fresh comparison | 4 |
| Same reference, at least one previous ID now missing | 24 |
| Removed passenger recommendations identified on comparable pairs | 36 of 39 |
| Questions about removals unsupported by the new reference labels | 0 of 36 |
| Newly contradictory recommendations among comparable pairs | 1 |

All 146 edits still warrant reading. The 24 checks give editors more specific instructions. We do not count them as avoided reviews. A removal means that a recommendation disappeared from the new text. It does not imply a change of actual lift status. No comparable pair retained a named closure while losing its specific warning in this sample. That failure occurred in the separate [Porter study](update-audit.md). On that development example the new comparison keeps **983** visible as a question while presenting only **987** as currently detected.

## How much wording was new?

We committed the [reference labels and method](revision-check-plan.md) to [Git before scoring](https://github.com/SaiManas2106/detour-loop/commit/0644c92). We then compared the [first results](../data/relations/change-readings.json) of both releases. **An unfamiliar alert number can hide familiar instructions.** All 170 passenger recommendations came from descriptions contained in earlier material after normalization.

| Overlapping selections | Versions | Passenger links, both releases | Earlier closed IDs | Frozen closed IDs |
|---|---:|---:|---:|---:|
| All versions, 130 alerts | 276 | 167/170 | 215/222 | 219/222 |
| First per masked wording pattern | 227 | 141/142 | 185/189 | 189/189 |
| No overlap detected | 57 | None to measure | 17/24 | 21/24 |
| Also first per alert and masked pattern | 30 | None to measure | 11/15 | 12/15 |

Neither reader produced an extra ID in either role or lost an earlier correct link. On all versions passenger precision was 100% and recall was 98.24% for each release. No claim follows about [95% precision at unfamiliar agencies](numbered-validation.md). The labels are AI-assisted. These evaluations used 243 different full texts from an existing archive. They do not measure staff time, independent editor agreement or operational outcomes.

### Where it failed

- **Haymarket** · Three advisories placed a platform description between a pair of recommended lifts. The reader found 903 and missed 904. All three omissions reappeared as missed removals when the recommendations disappeared. Checking revision history cannot recover an ID never detected. Read the unmarked portions of the original too.
- **Wellington** · A plural heading reported two closures. Only the second number was detected.
- **Two power failures** · The first headings named the lifts and attributed the event to power loss without explicitly saying they were unavailable. Both revised headings added a direct statement of unavailability. The frozen reader found both after the rewrite. Our labels interpret the original headings as affected IDs. This is a wording comparison rather than proof of a single cause.

### Why the second number vanished

In the three Haymarket misses, neither the document bindings nor the relation extractor offered 904 as a candidate. Removing the intervening platform description or repeating the equipment noun before 904 brought it back in a follow-up check. The same effect occurred in [three constructed pairs](../tests/test_entry_check.py) with different digit lengths. This isolates a candidate extraction problem in this layout. A confidence adjustment alone cannot select an absent candidate.

The three missing closure IDs, by contrast, were present in the candidate probes. The missing step was assigning the closed role. Adding an explicit unavailability statement to the two power-outage headings restored the readings. Changing the Wellington plural noun to the singular did not recover its first number. These are exploratory checks after scoring. None changes the frozen model or counts toward field accuracy.

The local editor also compares raw text independently of recognition. It highlights inserted and removed wording, including numbers, for the editor to interpret. Word differences cannot identify equipment or confirm that any lift works.

## Verify the numbers

Run `python -B tools/change_audit.py` offline and `python -B -m unittest discover -s tests -p test_revision_check.py` for the [regression checks](../tests/test_revision_check.py). They include 384 constructed three-version sequences, role reversals, distinct identifiers, identity boundaries and clock checks. These are engineering tests, excluded from the field results.

With the matching local MassDOT snapshot and DuckDB, run `python -B tools/change_sources.py /path/to/LAMP_RT_ALERTS.parquet`, then `python -B tools/change_audit.py --captures artifacts` to reproduce both readers and verify the private editor’s results. Add `--history` with the full earlier comparison archive. The [browser checks](../tools/check_changes.cjs) use Node, Playwright and local Chromium.

Data provided by MassDOT through [MBTA LAMP](https://performancedata.mbta.com/). [Field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) · [Earlier review method](change-plan.md)
