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
