# Which review marks should carry forward?

[Try the Boston replay](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Recorded Sprite results](../data/sprite-trace.json) · [Run the local check](../tools/review_marks.py)

At Maverick, an editor checks the two lines held at 05:05. By the 08:00 observation the estimates have expired. Neither alert has been edited. The same two instructions still need verification. The previous mark belongs to 05:05. At 10:15 the notices mention a shuttle and the editor has a new question to check.

## What would a watcher that only checks publications miss?

Across 5 historical Boston examples, 15 consecutive changes followed the first observation at each station. Watching all published fields including timestamps would flag 10. The remaining **5 changes came from the clock alone**. In each, at least one estimate had expired. An expiry calls for a fresh check and cannot establish a reopening.

| Station | Lines moving from hold to recheck | Lines already under review |
|---|---|---|
| Maverick | m01, m03 | None |
| Wonderland | w01, w03 | None |
| Assembly | a01, a03 | None |
| Quincy Adams | q01 | q03 |
| Chinatown | c01, c03 | None |

That is **9 lines moving from hold to recheck** and 1 already under review. The hold and recheck labels are editor prompts. Neither publishes anything. Across all transitions, 3 kept the same overall status despite a change in evidence.

## Can an old save close a newer review?

* **Same version.** All 20 marks survived reopening the local SQLite desk. Marking a version changed no draft recommendation.
* **Later version.** The desk rejected all 30 attempts to save an earlier mark against a later version at the same station. No rejection changed a line or checked the later version.
* **Return to history.** All 20 marks could be undone independently, newest first. Historical decisions stay attached to their own version.

Run `python -B tools/review_marks.py` from the repository root. The test replays the saved Sprite rankings through the current desk in a temporary database. It tries every earlier-to-later pair within a station. The browser simulates marks in memory and clears them on reload. No browser actions reach the private Sprite.

These are deliberately chosen historical examples and fictional bulletin lines. The counts measure observable state changes and software behavior. They cannot establish typical frequency, staff time saved or performance at unfamiliar operators.
