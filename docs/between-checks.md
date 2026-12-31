# Would the editor have to check the same two lines every minute?

[See the four Boston checkpoints](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Inspect the ten alert histories](../data/advisories.json) · [Local watch](../watch.py) · [Rehearsal](../tools/watch_rehearsal.py)

**Try it in a clean download.** Run the command below with Python 3.11 or later. Enter **y** at 05:05 to acknowledge the two held lines. Try leaving a later decision open. Each check reopens a temporary SQLite database. The database is removed at the end. No credentials, network or installation needed beyond Python.

```sh
python -B tools/watch_rehearsal.py --practice
```

At **07:02:23** the mark is still there. At **07:02:24** both estimates expire. The old mark can no longer clear the review. The editor must verify the instructions. The expiry tells us nothing about whether an elevator has reopened.

## Two updates separated by 14 seconds

Look between the public demo’s 08:00 and 10:15 checkpoints. When does the wording first change, and when do *both* alerts support checking the same shuttle option?

| Boston time | 695483 · lift 965 | 695484 · lift 966 | Status |
|---|---|---|---|
| 05:02:02 | active | unpublished | limited |
| 05:02:18 | active | active | loop |
| 07:02:24 | elapsed | elapsed | unknown |
| 10:13:55 | active | elapsed | unknown |
| 10:14:09 | active | active | updated |

- **10:13:55** · Alert 695483 now mentions a shuttle at Wood Island. Alert 695484 still has its older direction and an expired estimate. The overall status stays **unknown**. A check for a change in the status label alone misses this revision.
- **10:14:09** · The second notice catches up. Verify the shuttle before changing the draft. The software never confirms a route or sends a message.

These are publication and estimate times on February 6, 2026 in Boston. The first row is the first demo observation. “Active” means within the stated notice window. “Elapsed” means that window ended.

A poll once a minute would see that intermediate version for only **14 of 60** possible whole-second starting offsets. The other offsets would go straight to the later wording. A feed that delivers every publication can also catch this change. A late feed could leave an editor with little or no time to act.

## When should a mark expire?

The recorded desk saves individual observations, including their times. Reusing its observation ID for a continuous watch would create a new version on every different second. The local watch uses the [same assessment](../desk.py), omits just the observation second from its comparison and remembers consecutive versions by station. The publication timestamp, effective state, wording, draft and line decisions all count. A change followed by a reversion requires another review.

| Station | Checks | Distinct reviews | Quiet repeats | Clock changes | Same status after change |
|---|---:|---:|---:|---:|---:|
| Maverick | 318 | 5 | 313 | 1 | 1 |
| Wonderland | 1,277 | 5 | 1,272 | 2 | 2 |
| Assembly | 874 | 5 | 869 | 2 | 2 |
| Quincy Adams | 1,104 | 4 | 1,100 | 1 | 1 |
| Chinatown | 696 | 4 | 692 | 1 | 0 |
| Total | 4,269 | 23 | 4,246 | 7 | 6 |

**What changed?** There were five opening reviews and 18 subsequent transitions. **7 changes came from time alone**. **6 changes kept the same status**. These groups can overlap. The replay attempted to apply the immediately preceding mark at each transition. It rejected **18 stale saves**. A mark records review only. It never removes a hold.

**What if we already monitor publications and the overall status?** Together those signals catch **16 of 18 transitions** in these examples. At Wonderland and Assembly, one estimate expired before the other. The second expiry changed neither publication nor the overall “unknown” label. The watch records which estimate expired. A scheduler tracking each lift’s window can also catch both. Whether an editor needs a separate interruption for the second expiry is a question for the pilot.

**What did we compare?** Run `python -B tools/watch_rehearsal.py`. Start at the first public checkpoint at each station. Take one check every 60 seconds from there, plus each publication, each deadline known at the time and the final checkpoint. Merge simultaneous checks. In a separate calculation, bound every version by the next publication for that alert and compare the resulting transition times. Both calculations agree at all five stations. The runner marks each new version to test persistence. Additional readbacks and deliberate stale writes stay outside the check count.

**What is the business test?** A review queue should stay quiet while the evidence is identical and surface a relevant change even when its label is unchanged. An implementation that compares the same fields and tracks deadlines can do the same. Whether any given interruption was useful requires editor judgement. The 4,246 repeats are simulated observations, with no evidence that staff currently reread on every poll.

## Scope of the evidence

This is a local, retrospective test of **five selected cases**. The [private Sprite run](verification.md#what-ran-on-the-sprite) used four checkpoints at each station with the Pinecone connector. The [20-mark test](review-marks.md) checks those checkpoints with recorded rankings. This watch uses the local draft rules without ranking and fills in intermediate evidence. Its 23 reviews and the 20 checkpoints are overlapping views of the same examples. The watch starts from the notices in each selected window and cannot recover a publication the caller never supplies or observes.

The [optional source check](../tools/watch_rehearsal.py) compares all 31 source versions of the ten alert IDs through their respective last checkpoints, including earlier history. Use `python -B tools/watch_rehearsal.py --archive PATH_TO_PARQUET` with DuckDB installed and the [pinned archive](../data/incidence.json). A newer export may differ.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent analysis. Historical notices and fictional drafts only.
