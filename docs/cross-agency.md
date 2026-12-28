# New agency, new equipment codes

We froze the reader at [d4abe16](https://github.com/SaiManas2106/detour-loop/commit/d4abe166e891faa5602fda4541ce552472737315) before scoring a previously unused network. Instructions came from archived Sound Transit alerts, as preserved by the independent [ST Live archive](https://stlive.net/?historical=1). All 42 selected pages were checked against their archived headline and body. These are historical examples. No agency endorsement, live status or verification of actual travel is implied.

## Before the location holdout

On the first 20 notices from nine station groups, the unmodified reader found 13 of 20 recommendations without extras. Precision was 100% and recall was only 65%. Seven misses involved letter-prefixed IDs in prose or parenthesized lists. The absence of extra IDs by itself would hide that problem.

Two independent AI readings were made before testing the held-out stations. Seven additional [Transport for NSW](https://transportnsw.info/alerts) first-sentence excerpts across six stations supplied controls only. None triggered a false flag. These were indexed historical excerpts, derived from one repeated template. Some archive links have since expired. No precision or recall can be calculated from this all-negative group.

The [frozen manifest and scoring tool](../tools/cross_agency.py) binds each batch by SHA-256. It tests original text only, with no supplied facility ID. Include distinct explicit IDs named as alternatives, leaving out service status, unnamed adjacent lifts and numbers belonging to exits or routes. Distinct written IDs may refer to the same equipment. The holdout has 22 notices across 11 other station groups. Preserve all first scores. Keep raw text local.

## Search holdout

An independent author prepared 30 synthetic questions from the bulletin collection, including controls and requests with more than one relevant line. The selector designer has no access to them. Frozen LF SHA-256 is `e15f7fb6bd783dcf6eeeee2e6381f7fca8a95d7ec6526d50b0ec63454899fe72`. No claims of real user searches.

## Held-out stations

[Reader frozen before scoring](https://github.com/SaiManas2106/detour-loop/commit/133fafcf1e1d57cff011ba1f07cb5fee80bf1bd8) · [Initial group and correction](../data/cross-dev.json) · [Held-out results](../data/cross-test.json) · [Sydney controls](../data/cross-sydney.json)

The parenthesized and letter-prefixed changes recovered all seven missed IDs on the same nine station groups without adding an error. On 22 different notices from 11 new station groups, both versions found all 15 recommendations but added two extra IDs. **Precision was 88.24%, below 95%, and recall was 100%.** One entire control was flagged. The 95% Wilson precision interval is 65.66–96.71%. Both extra IDs were the step number on the next line after an unnumbered elevator. See [Pinehurst 21244](https://stlive.net/alert/21244) and [Marymoor Village 22812](https://stlive.net/alert/22812).

All first scores remain fixed. Any subsequent retest is a known sample. Reserve previously unsampled archive pages for one more independent test, retaining distinct full notices and excluding repeated nonempty descriptions. Stations and template families may recur. Report those limits alongside the result.

The initial selection sampled historical index pages 1–32, then every fourth page from 34 to 162. Out of 3,250 entries before deduplication, 526 candidate notices were considered. Selection favored distinct directions and challenging controls. Each group had only two principal stations with positive recommendations. This was an enriched challenge, not a random sample. Two AI label passes agreed on every set. The hashes in each report cover the headline and body joined with LF, with HTML entities decoded and surrounding whitespace removed.

Run `python -B tools/cross_agency.py` to verify stored totals and disjointness. Only the local study copy holds the source texts for replay with `--inputs`. The public repository provides links, hashes, expected IDs and predictions. It does not redistribute the archived notices.
