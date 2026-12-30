# Second location check

[Extractor frozen at 1d91467](https://github.com/SaiManas2106/detour-loop/commit/1d91467) before further searches. Use the same [exact location rule](location-transfer.md) as before. Look for actual access instructions, primarily in Japanese, including non-transit examples. Queries deliberately included directional language. This is a targeted check of a specific behavior. It cannot represent the distribution of rider notices. Do not mix it with the [first group](wayfinding-results.md).

## Locked inputs

| Public document | Role | Expected interpretation |
|---|---|---|
| [City of Nagaoka](https://www.city.nagaoka.niigata.jp/elibrary/kouhou/nagaoka/file/h1812.pdf#page=12) | authority outage | Station works. A specific exit identifies the alternative. The rail network is familiar. |
| [City of Fukui](https://www.city.fukui.lg.jp/sisei/kohou/kohoshiarchive/2012_d/fil/1384.pdf#page=9) | authority outage | Municipal works. The west side is the alternative. |
| [Yokohama Sky Building](https://www.yokohama-sky.co.jp/information/5468) | facility guide | The floor identifies the entrance. The instruction points left. |
| [Itabashi Culture Hall](https://www.itabashi-ci.org/culturehall/guide/barrier_free.html) | facility guide | A second-floor destination follows the lift at the right of the entrance. |
| [Sugita Theatre](https://www.sugigeki.jp/%E3%82%A2%E3%82%AF%E3%82%BB%E3%82%B9-%E4%BC%91%E9%A4%A8%E6%97%A5/) | facility guide | After the footbridge, the lift is to the left of the entrance. |
| [Hachioji College Community Center](https://www.hachiojibunka.or.jp/gakuen/wp-content/uploads/2024/12/%E6%96%BD2-%E5%88%A9%E7%94%A8%E6%A1%88%E5%86%85_20241210.pdf#page=10) | facility guide | The instruction applies to freight handling, not passengers. |
| [Oyodo River Learning Center](https://oyodo.miyabunkyo.com/guide/) | facility guide | Availability hours for a footbridge lift, no direction to use it. |

All seven publishers are absent from earlier registers. Nagaoka covers the familiar JR East network. Keep it separate, and never describe the city or a venue as a new railway operator. Two notices have works and an alternative lift. Three venue guides have passenger instructions, including one in short form. Two other excerpts cover goods or operating hours. These last two should have no passenger location prompt. Count any false prompts. There are no numbered alternatives.

[Labels and fingerprints](../data/assistance-wayfinding-confirm.json) were set before running the readers. The distinguishing location for the Sky Building is the direction after entering, excluding the floor. The two entrance-relative descriptions require both the entrance and its side. Score directions given to people as passengers or visitors. The condition about stairs in the seating area does not change the location label. This check does not evaluate detection of the stair hazard. All labels are AI-assisted. The private archive includes layout-normalized original sentences. No private pilot responses or raw quotations are in this evaluation package.

The initial source screen checked masked templates and both directions of normalized substring containment against 1,381 earlier texts including all thirteen first readings and among the new items. No exact or contained repeat was found. Related phrasings and shared grammar remain possible.

## First results

The [labels were committed first](https://github.com/SaiManas2106/detour-loop/commit/6d62b31). The [saved outputs](../data/assistance-wayfinding-confirm-first.json) show three endpoints on exactly the same seven excerpts. No tuning followed this test.

| Exact location and instruction | Earlier reader | First location reader | Revised reader |
|---|---:|---:|---:|
| Nagaoka station works, familiar rail network | 0/1 | 1/1 | 1/1 |
| Fukui civic works | 0/1 | 1/1 | 1/1 |
| Venue directions | 0/3 | 1/3 | 1/3 |
| False prompts on goods and hours | 0/2 | 0/2 | 0/2 |

Across all five instructions, the earlier reader found four instruction highlights and no exact places. The later readers kept all four highlights and found three exact places. Excluding the station on the familiar network leaves two exact locations in four positive examples. The specific follow-up changes for named structures and directional modifiers have no demonstrated incremental gain here.

The entrance-relative descriptions at Itabashi and Sugita remained unresolved. Neither reader invented a lift number. The two controls had no location prompts. These results concern location wording only. They provide no numbered replacement precision, route guarantee or estimate of staff minutes saved.

Run `python -B tools/wayfinding_confirm.py` from the repository root to rescore the saved output and check the labels. Add `--captures artifacts` with the original private excerpts to repeat both the overlap and prediction checks.
