# Two checks for a change of shift

Lock the following choices against [b28839e](https://github.com/SaiManas2106/detour-loop/commit/b28839e) before opening any alerts in this sample or collecting a third equipment report. Keep the language reader, weights, acceptance rules and reference sets fixed.

## Where can we test a new operator?

Use the [MobilityData catalog](https://github.com/MobilityData/mobility-database-catalogs) as a directory. The downloaded `feeds_v2.csv` has SHA-256 `4debb1f37c63f8eabee60ea0471b8c5251d6eb5a11e8e85ab2a7a695c132a21e`. Filter to active official GTFS Realtime feeds with service alerts, authentication type 0 and HTTPS download links without query strings. Take this targeted sample of urban and regional services, including rail and ferry systems.

- North America — mdb-1428, mdb-2694, mdb-3197, mdb-3447.
- Poland — mdb-2338 and mdb-2599. Count the two Kraków feeds as a single potential issuer.
- France and international rail — tdg-82677, tdg-83027, tdg-83406, tdg-83902. Check for the same Rouen issuer across both feeds.

Try each once, retaining errors and empty feeds. Use saved copies only for recounts. Check each alert title and description in every supplied language for lift terms, including Polish forms of winda and dźwig, and include accessibility effects for inspection. Report counts of entities and distinct alert texts separately. A directory label alone cannot establish authorship. Confirm the issuing operator and check aliases, source history, normalized text and templates before any inference. Keep incomplete sources, duplicated events and uncertain issuers out of the primary test. The scope is a snapshot of these feeds. It cannot establish that an operator never names a replacement.

For qualifying notices follow the [existing holdout rules](operator-holdout.md). Commit original passage digests, inclusion decisions and AI-assisted labels before scoring. Include eligible negatives. Publish the first predictions, count each operator and family separately and check for lost correct links. If there are no eligible passages, keep the existing denominator. An empty prediction set cannot pass the [95% test](numbered-validation.md).

## What must the next editor verify?

Use one further successful [Emova download](https://apiaccesibilidad.emova.com.ar/Accesibilidad.svc/getlineas), even if nothing has changed. Check its digest, station names, hours, printed IDs and asset codes using the [existing projection](board-plan.md). Report changes in scope or ambiguity. Compare B (22:02 UTC) with C separately from A with B. Retain the [two Prague copies](network-watch.md) as a second schema without inferring their order. These are familiar operators and do not enter the language score.

Create one fictional draft per distinct operator, line, station and printed lift ID in either report. Compare three ways of preparing a handoff.

1. List each status difference alone. Count all continuing stops and unresolved references this would leave out.
2. Write one equipment note per difference, continuing stop or unresolved reference.
3. Group those same references by exact operator, line and station. Count station notes, retained references and omitted references. Keep both report rows and the draft label for every item. Require zero lost references, including repeated drafts. Account for all remaining route checks separately. A station name or a shared number cannot merge two lines.

Verify against an independent reconstruction from the reports. Test changes to input, filtered views and missing or contradictory rows. Every instruction stays under human review. Note counts measure the size of the handoff under these rules. They say nothing about actual calls, passenger outcomes or staff time.
