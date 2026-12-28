# New agency, new equipment codes

We froze the reader at [d4abe16](https://github.com/SaiManas2106/detour-loop/commit/d4abe166e891faa5602fda4541ce552472737315) before scoring a previously unused network. Instructions came from archived Sound Transit alerts, as preserved by the independent [ST Live archive](https://stlive.net/?historical=1). All 42 selected pages were checked against their archived headline and body. These are historical examples. No agency endorsement, live status or verification of actual travel is implied.

## Before the location holdout

On the first 20 notices from nine station groups, the unmodified reader found 13 of 20 recommendations without extras. Precision was 100% and recall was only 65%. Seven misses involved letter-prefixed IDs in prose or parenthesized lists. The absence of extra IDs by itself would hide that problem.

Two independent AI readings were made before testing the held-out stations. Seven additional [Transport for NSW](https://transportnsw.info/alerts) first-sentence excerpts across six stations supplied controls only. None triggered a false flag. These were indexed historical excerpts, derived from one repeated template. Some archive links have since expired. No precision or recall can be calculated from this all-negative group.

The [frozen manifest and scoring tool](../tools/cross_agency.py) binds each batch by SHA-256. It tests original text only, with no supplied facility ID. Include distinct explicit IDs named as alternatives, leaving out service status, unnamed adjacent lifts and numbers belonging to exits or routes. Distinct written IDs may refer to the same equipment. The holdout has 22 notices across 11 other station groups. Preserve all first scores. Keep raw text local.

## Search holdout

An independent author prepared 30 synthetic questions from the bulletin collection, including controls and requests with more than one relevant line. The selector designer has no access to them. Frozen LF SHA-256 is `e15f7fb6bd783dcf6eeeee2e6381f7fca8a95d7ec6526d50b0ec63454899fe72`. No claims of real user searches.
