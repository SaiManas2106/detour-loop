# Looking beyond the first ten feeds

Before collection, select 16 more services and aggregators from the [MobilityData CSV](https://github.com/MobilityData/mobility-database-catalogs) pinned in the [first search](shift-plan.md). The earlier ten downloads remain separate. Expand the discovery pool to all 272 active, key-free HTTPS service-alert feeds without query strings regardless of the directory’s official marker. Keep the existing requirement for first-party passenger wording at scoring time.

| Coverage sought | Directory IDs |
|---|---|
| Australian light rail and metro | mdb-1423, mdb-1774 |
| King County, Halifax and NYC Ferry | mdb-1541, mdb-1606, mdb-1639 |
| National and regional discovery feeds in the Netherlands, Belgium and Île-de-France | mdb-1645, mdb-3688, mdb-3472 |
| Lisbon, Málaga and Barcelona area | mdb-2029, mdb-2215, mdb-2369 |
| Szczecin, Vilnius, Bucharest, Cluj and Sofia | mdb-1967, mdb-2384, mdb-2105, mdb-2613, mdb-2849 |

These are targeted leads. The branding in a catalog may differ from the actual issuer. Some services may have no relevant equipment or already overlap material in the project.

1. Attempt each public link once. Keep failures and empty results. Record the UTC retrieval time and digest for saved files. Use the existing parser on complete snapshots, keep alert entities in mixed feeds and inspect translations separately. Retain every alert with an accessibility effect or lift wording, including compounds and inflections in local languages. Report within-feed distinct text counts separately from alert counts. An empty screen proves nothing about an agency’s wider history.
2. Check for any alternative lift identified by number or code. Inspect original passenger wording for authorship and scope. Trace any candidates from redistributors to the original operator. Exclude duplicate events, uncertain provenance, related operators, escalator work without a lift restriction, street numbers, platforms, exits, bus lines and outages that only identify the broken unit from the positive count.
3. For each eligible new-operator outage, including negatives, apply the [prior operator and text checks](operator-holdout.md) through the Rouen study. Lock references and family assignments in Git before first inference. Report families and original occurrences. If none qualify, retain the previous benchmark unchanged. Keep new readings separate from the [diagnostic on already-seen French text](closure-trace-plan.md).

## Labels before inference

On 30 December 2026 UTC, 15 downloads were readable. Canberra returned HTTP 403. Vilnius and Cluj returned valid snapshots without alerts. The 15 contained 5,476 alerts and 3,440 distinct texts when counted within each feed and summed. [Screening](../tools/alert_search.py) retained 69 alerts with one text each. The [manifest](../data/relations/alert-search.json) fixes the source digests, timestamps, text digests, template groups, labels and landmark offsets. The labels were prepared with AI assistance.

| Candidate | Count | Why it stays outside new-operator validation |
|---|---:|---|
| Île-de-France summaries | 67 | A redistributor reports quantities unavailable at each station. There are 44 single, 10 multiple and 13 all-lift messages. No equipment identifiers, directions or verified original passenger wording. |
| Spui via OVapi | 1 | [HTM](https://www.htm.nl/nieuwsberichten/lift-halte-spui-kapot/) already appears in the [operator study](frozen-operators.md). This is another rendering of the direction to Grote Markt. |
| Evergreen Point | 1 | The same instruction appears in the [King County Metro bulletin](https://content.govdelivery.com/accounts/WAKING/bulletins/40e8682) and at [Sound Transit](https://www.soundtransit.org/ride-with-us/service-alerts/elevator-sr-520-evergreen-point-rd-wb-out-service-until-further-0), a [previous source](relations-field.md). Treat the shared wording as related. The lift is identified by direction. The highway, two routes and a bay have numbers. |

All 69 are negative for both passenger and affected **IDs**. Test both frozen versions on the exact text. Count extra IDs by role and report the three count templates separately. On the two location instructions also check whether any single description span or access-point place covers the entire original landmark (`Grote Markt` or `eastbound stop`). Report each channel separately. Coverage only tells an editor where to look. It does not establish a correct interpretation.

No case enters the 211-passage comparison. Zero invented numbers on this set would provide no passenger precision or recall estimate. The keyword and effect screen can miss other descriptions, and snapshots cover a single instant.

## Frozen results

Both releases made the same decisions on all 69 controls. There were **zero false passenger IDs and zero false closure IDs**. Of the 67 French summaries, 54 used digits to count lifts and 13 described all lifts as unavailable without using digits. Neither release highlighted any of the 67.

| Alternative named by location | Highlight covers the whole landmark | Access-point place covers it |
|---|---|---|
| Evergreen Point · eastbound stop | Yes | No |
| Spui · Grote Markt | No | No |

At Evergreen Point a broad description contains the intended words. At Spui the reader offers no such prompt. An editor still needs the operator’s directions in both cases. Treating every blank as a correct decision would hide the second miss.

In a separate web search, the [Rotterdam Blaak advisory](https://www.prorail.nl/nieuws/lift-1-op-station-rotterdam-blaak-klaar-nu-werkzaamheden-aan-lift-2) looked promising because it describes lifts 1 and 2. The same advisory was already in the [earlier copy review](copy-decisions.md). Its detour uses a platform reference. Neither the repeated source nor a station equipment list such as [SNCF’s](https://ressources.data.sncf.com/explore/dataset/etat-fonctionnement-elevatique-gare/table/) adds a new numbered passenger instruction.

The [search plan](https://github.com/SaiManas2106/detour-loop/commit/2a6774f) preceded collection. [The 69 labels](https://github.com/SaiManas2106/detour-loop/commit/e0d741a) preceded both readings. Run `python -B tools/alert_controls.py` to verify the freeze and recount [the results](../data/relations/alert-controls.json). With the original local snapshots, catalog and GTFS Realtime bindings, add `--captures artifacts` to verify selection and repeat both predictions. A new download is a different snapshot.
