# Would you send readers back to the unavailable lift?

At Worcester Union Station the heading identified elevator 782 as unavailable. The directions referred to another lift by location. A proposed draft said to use 782. A number search accepts it because 782 appears in the source. The earlier reader accepted it too. The current desk holds the draft and asks which lift the operator meant. An editor can still use the location wording after verification.

**Try it in Impact → Try a draft check → Worcester.** Then select **Quincy Adams**, where 806 was affected and the draft correctly names 807. Both are historical MassDOT examples. All proposed drafts are invented.

![Worcester source, simulated bulletin and affected-number decision](outage-copy.png)

## What improved for the editor

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). See the [archive digest, terms and limitations](incidence.md). These are tests of software decisions, with no passenger guidance or agency endorsement.

For each eligible Boston outage in 2023–25, put the affected lift alone into the draft as the proposed alternative. Compare the frozen reader with the revised one on the same input. A check or hold earns credit. A manual deferral does not. A match never authorizes publication.

| Simulated error | Drafts | Earlier check or hold | Earlier undecided | Revised hold |
|---|---:|---:|---:|---:|
| All eligible alert IDs | 6,122 | 4,870 | 1,252 | 6,122 |
| Excluding previously used item IDs | 5,876 | 4,663 | 1,213 | 5,876 |
| First instance per normalized description | 210 | 145 | 65 | 210 |

**The gain was a specific reason to stop on 1,252 previously undecided drafts.** These drafts were already deferred for review. We cannot claim that any errors reached riders or that staff saved time. The old system flagged a list mismatch on 4,838 drafts and held another 32. The new system points to the reported outage itself. In 32 cases the revised reader also found that same ID in a recommendation. Review that disagreement in context.

There were 520 different complete messages. Repeated announcements account for much of the volume. Count each alert once at its first qualifying version, requiring a single structured facility matching the one named in an explicit outage heading. The reader receives only the passenger text and proposed IDs. The archive facility is used to prepare the challenge. [Selection and decisions](../tools/swap_scale.py) · [Locked counts](../data/swap-scale.json).

### Would flagging every draft do just as well?

A blanket hold would flag **1,005 correctly copied lists** in our paired control. Neither version flagged any. We added this comparison after the one-sided test, [before measuring the control](https://github.com/SaiManas2106/detour-loop/commit/c47f124). Match the complete body exactly to earlier labeled passages, including digits. Require an unambiguous nonempty numeric reference list that excludes the affected ID. Use that list as the correct copy. The other 5,117 alerts lacked a qualifying match. These controls reuse **44 different descriptions**. Both versions already flagged the affected-number draft on this subset. This check supports retention of correct decisions on familiar text. It cannot establish a production false-alarm rate. [Paired counts](../data/swap-paired.json).

## Can the reader extract the alternative on unfamiliar wording?

[Protocol and source labels](feed-plan.md) · [First predictions](../data/swap-first.json) · [Later readings](../data/swap-status.json). Labels were AI-assisted before predictions. There has been no independent human adjudication.

| MassDOT group | Notices | Correct IDs | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| January–November 2026 first pass | 17 | 14 | 1 | 1 | 93.3% | 93.3% |
| Same notices after repair | 17 | 15 | 0 | 0 | 100% | 100% |
| 2023–25 confirmation | 1 | 0 | 0 | 0 | Undefined | Undefined |
| 2019–22 confirmation, stricter overlap screen | 2 | 1 | 0 | 0 | 100% | 100% |
| 2019–22 including a similar passage | 3 | 2 | 0 | 0 | 100% | 100% |

The last two rows overlap. The original 17 survived screening 2,207 alerts with nonempty descriptions. One pair contained nearly identical paragraphs in a different order. Removing the later member leaves the first two ID scores unchanged. Earlier studies used the same archive. The initial result counts novel selections for this task, with no claim of an unseen operator.

- **Worcester, 688784.** A street abbreviation split the description of the affected asset. The classifier treated 782 as an instruction. The repair attaches a closure predicate across a short location phrase, with limits on punctuation and intervening equipment. A second instruction naming the same ID still appears independently and triggers a conflict.
- **State, 1030131.** A damaged nonbreaking space obscured elevator 892. Analysis replaces that two-character encoding artifact with two spaces, preserving the original offsets. The source stays visible.
- **Substitution decisions on the 17 notices.** The earlier version caught 8 errors, missed one and deferred 8. On unmodified lists it accepted 7, incorrectly flagged 2 and deferred 8. The retest caught all 17 changes, accepted 8 unchanged numeric lists and deferred the other 9 for missing direct IDs. That is 25 correct out of 34 with all deferrals counted. A number search got 17 right and missed all 17 changes.

We [froze the repair](https://github.com/SaiManas2106/detour-loop/commit/9ce954f) before collecting confirmation. The [2023–25 screen](../data/swap-confirm.json) retained one of 6,147 alerts. The [2019–22 extension](../data/swap-early.json) retained three of 4,943. Both readers extracted both numbered recommendations. One positive shared too much wording under the extra fragment check. That leaves **one positive among three strict confirmation messages**. The revised reader caught all three inserted affected IDs, retained the one correct recommendation and deferred the two unchanged empty lists. The old one deferred both erroneous insertions on the empty-list sources. No reader changes followed these readings.

Across 580 earlier public and locally held passages the new reader preserved recommendation sets, location evidence, map leads, track leads, updates, warnings and conflicts. The comparison does not imply that every original label was correct.

## Six additional public feeds

On 28 December 2026 we screened 371 records, with a repeated non-lift ID in Renfe. Review titles and descriptions together and keep each rendering, including repeated language tags. Use original passenger text and count each lift alert once. The structured SEPTA endpoint has no such alert ID, so use its snapshot positions. The [source lock](../data/feed-labels.json) preceded predictions. The [first output](../data/feed-first.json) includes only derived facts and digests.

| Source | Records | Lift records | Explicit outages | Numbered alternatives |
|---|---:|---:|---:|---:|
| [Renfe Cercanías](https://data.renfe.com/es/dataset/incidencias-avisos/resource/3634402c-4972-4007-8bf0-42d33aeb1b68) | 65 | 36 | 34 | 0 |
| [SNCF via the French transport portal](https://transport.data.gouv.fr/resources/83196?locale=en) | 268 | 1 | 1 | 0 |
| [SEPTA ElevatorOutage](https://app.septa.org/) | 7 | 7 | 7 | 0 |
| [Calgary Transit](https://data.calgary.ca/Transportation-Transit/Calgary-Transit-Realtime-Service-Alerts-GTFS-RT/jhgn-ynqj) | 5 | 0 | 0 | — |
| [Edmonton Transit](https://gtfs.edmonton.ca/TMGTFSRealTimeWebService/Alert/Alerts.pb) | 25 | 0 | 0 | — |
| [BART](https://www.bart.gov/schedules/developers/gtfs-realtime) | 1 | 0 | 0 | — |

Renfe Data is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The figures and interpretations here are our own. Upstream feeds change. Two Renfe descriptions gave access points without an explicit outage. Other accessibility restrictions without lift wording were outside the screen. The SEPTA results link to separate guidance which was outside the feed text. A feed with no matches does not prove service. Edmonton also has a [separate maintenance page](https://www.edmonton.ca/ets/escalators-elevators-maintenance).

The earlier context reader and both copy readers returned **zero extra recommendations** over the 44 records, including the 42 explicit outages. That held across all 61 renderings and the first example from each of nine outage families. The 35 primary entries containing digits are a useful check against guessing. **Precision and recall are both undefined here.** The earlier [first-pass operator benchmark](transit-results.md) remains 22 correct, 2 extra and 0 missed, or 91.7% precision and 100% recall. Lyon supplied all positives there. Additional operators with explicit numbered alternatives remain necessary.

**Editorial exception.** Renfe alert INFO_529011 at Ugao Miraballes included two entries tagged es. One referred to tracks 1 and 2, the other only to track 2. Compare the original with the operator before copying either. These are track numbers. The desk cannot resolve their scope. Reading only the first entry would miss the difference. Flagging all 17 multi-entry notices would produce 16 unnecessary flags for this task. Comparing number roles found the single difference, as did a simple digit-set comparison. We had seen it during collection, so this is a development check.

## Run locally

The standard checks need Python 3.11+ with no network. Use a saved GTFS Realtime JSON snapshot or the SEPTA elevator JSON format. The feed tool groups by source ID and lists differences first. The text reader accepts one notice at a time.

~~~sh
python -B tools/feed_review.py /path/to/alerts.json
python -B tools/feed_audit.py
python -B tools/swap_audit.py
python -B tools/status_audit.py
python -B tools/swap_scale.py
~~~

For GTFS Realtime binary input use a .pb or .bin file with optional gtfs-realtime-bindings 3.0.0. The comparison needs complete snapshots. It does not infer a repair from missing data or interpret active periods. Language coverage is limited. The feed scan is a research aid and never approves text.

For full regeneration supply the [exact archive](incidence.md) with DuckDB to each Boston audit via `--archive PATH`. Use `--captures DIRECTORY` on feed_audit with the original renfe25.json, septa25.json, sncf25.pb, calgary25.pb, edmonton25.pb and bart25.pb. On status_audit this option also requires the earlier local project captures. The source files stay local. Public checks recalculate small-sample decisions from derived readings and validate scale totals. The original archive is required to regenerate the large cohorts.
