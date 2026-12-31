# Would number matching be enough in Boston?

**Give a judge two revisions.** In [the JFK/UMass example](https://saimanas2106.github.io/detour-loop/changes/), alert 522207 names 831 as unavailable. The passenger instruction switches from 830 to 831 after 88 seconds. An editor needs to see 831 in both roles to question the revision. The reader and two simple rules all spot that overlap. The rule that discards every affected ID hides it.

**The strongest simple alternative is competitive.** Matching numbers beside “elevator” or “lift” and using their field to assign a role came close to the frozen local reader. Give each revision equal weight and the reader leads **270 vs 267 of 276 versions**. Require every revision of an alert to be right and the order flips to **124 vs 125 of 130 alerts**. That second view is an exploratory check for repeated versions. These are counts of agreement with AI-assisted labels, including cases with no recommendations.

The two methods disagree on just **9 revisions of 5 alerts**. Six favor the reader and three favor the word rule. Four reader wins come from a single alert with the alphanumeric lift R1. A local rule that accepts letters is a plausible improvement. None of the three fixed rules was tuned after scoring.

| Disagreement | What to check | Versions correct only for |
|---|---|---|
| 635394 · Kendall/MIT | R1 includes a letter. The numeric rule misses it in each revision. | Reader · 4 |
| 627009 · Science Park/West End | A mention of 981 in the body also appears in the heading. The reference gives it no passenger role. | Reader · 2 |
| 369914 · Wellington | The reader misses the first of two affected IDs. | Word rule · 1 |
| 1003861 and 1003862 · Power failures | The headings attribute the event to power loss. Project labels treat the lifts as affected. | Word rule · 2 |

**Where they agree and both fail.** In 551762, 552433 and 552547 at Haymarket, a platform description separates 903 from 904. Both methods miss the direction to 904. Matching every three-digit number finds it, at the cost of 42 extra passenger IDs across the full set. An editor should still read the unmarked portion of the source. Never use agreement as proof of availability.

## Inspect the comparison

[Rules committed before calculation](https://github.com/SaiManas2106/detour-loop/blob/2482131edd31288662ea3c3c97f64204018a53c0/docs/number-search-plan.md) · [Reference labels](../data/relations/change-labels.json) · [First readings](../data/relations/change-readings.json) · [Numeric matches](../data/relations/number-search.json)

Each triple means **correct / extra / missed**. Passenger means a lift the text directs a passenger to use. Affected means a lift the text reports as affected. The overlap column counts the intersection of those sets, with just one labeled example in the full sample. Exact requires both complete sets to agree with the reference. Repeated mentions count once per role per version.

### All retained versions

| Method | Passenger | Affected | Both roles for same ID | Exact versions |
|---|---:|---:|---:|---:|
| Three digits | 170 / 42 / 0 | 218 / 39 / 4 | 1 / 3 / 0 | 227 of 276 |
| Equipment words | 167 / 2 / 3 | 218 / 0 / 4 | 1 / 2 / 0 | 267 of 276 |
| Exclude heading IDs | 169 / 39 / 1 | 218 / 39 / 4 | 0 / 0 / 1 | 228 of 276 |
| Frozen reader | 167 / 0 / 3 | 219 / 0 / 3 | 1 / 0 / 0 | 270 of 276 |

| Compare with reader | Both exact | Reader alone exact | Rule alone exact | Neither exact |
|---|---:|---:|---:|---:|
| Three digits | 221 | 49 | 6 | 0 |
| Equipment words | 264 | 6 | 3 | 3 |
| Exclude heading IDs | 222 | 48 | 6 | 0 |

### First version per masked wording pattern

| Method | Passenger | Affected | Both roles for same ID | Exact versions |
|---|---:|---:|---:|---:|
| Three digits | 142 / 22 / 0 | 188 / 22 / 4 | 1 / 3 / 0 | 196 of 227 |
| Equipment words | 141 / 2 / 1 | 188 / 0 / 4 | 1 / 2 / 0 | 220 of 227 |
| Exclude heading IDs | 141 / 19 / 1 | 188 / 22 / 4 | 0 / 0 / 1 | 197 of 227 |
| Frozen reader | 141 / 0 / 1 | 189 / 0 / 3 | 1 / 0 / 0 | 223 of 227 |

| Compare with reader | Both exact | Reader alone exact | Rule alone exact | Neither exact |
|---|---:|---:|---:|---:|
| Three digits | 192 | 31 | 4 | 0 |
| Equipment words | 217 | 6 | 3 | 1 |
| Exclude heading IDs | 193 | 30 | 4 | 0 |

## Reproduce the result

Run `python -B tools/number_search.py`. For the contradiction use `--alert 522207`. For a shared miss use `--alert 551762`. The [script](../tools/number_search.py) checks the source order, frozen reader digest, saved outputs, numeric matches and report. Each row of the numeric file contains the alert ID, publication second, three-digit matches from heading and body, then equipment-word matches from heading and body.

To extract the matches again, add `--archive PATH_TO_PARQUET` with the [pinned archive](incidence.md) and DuckDB installed. Use `python -B tools/change_audit.py --captures artifacts` with the original local capture to replay the frozen reader. Only the derived numeric matches are added to the repository.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). This retrospective comparison uses the [same familiar Boston material](revision-check.md). All positive passenger text overlapped previous material. This is separate from the Sprite trace, Pinecone rankings and [unseen operators](numbered-validation.md). It establishes neither a universal model advantage nor a reduction in editorial errors.
