# When would a simple reminder become obsolete?

December 31, 2026 · [Starting code](https://github.com/SaiManas2106/detour-loop/commit/725fe94) · [Five-station example](review-marks.md)

## Question for an editor

When the time in a notice arrives, should the editor look again? A notice might already have been withdrawn or extended. An estimate passing does not confirm service. Compare the same sources under three rules, keeping every update visible.

1. **Updates only.** Check at each publication or newly visible withdrawal for that alert.
2. **Keep every reminder.** Also schedule each future start and end visible in a valid, unwithdrawn version. Never cancel these reminders. Merge appointments for the same alert and second, even across versions. A simultaneous source update takes precedence and is counted separately.
3. **Recheck current evidence.** Keep only the next relevant boundary for the current version. Replace or cancel it on earlier updates. Process simultaneous source changes first. At a start, reassess and schedule the end if known. Each changed alert at a second can produce at most one task. Run without future revisions or future withdrawal times.

## Sample fixed before counting

Use the [pinned MassDOT archive](incidence.md) and [existing selection](../tools/revision_audit.py) separately by UTC creation year from 2021 through 2026. Stop at January 1 of the following year, except 2026 which ends before December 28 UTC. Use the same stable numeric facility, timestamp uniqueness and exclusion rules. Reproduce the existing 2021 and 2022 inputs. Extract reduced 2023–26 inputs using the same function. The earlier [task counts](attention.md) and other uses of the Boston data are known. This is a retrospective engineering check at a familiar operator. No change to the reader, no human inference and no new operator credit.

## Measures and checks

* Independently enumerate each alert's changes using the existing SQLite reference. Compare the event time, task, reasons, lift and previous and current states. Report exclusions and fail on missing, extra or incorrectly classified work. Keep start and expiry counts separate. Report distinct alert IDs in addition to transitions.
* Compare the two reminder policies on alert and second. Count a reminder as obsolete only when it has no simultaneous update and there is no state change to review. Break out coincident updates. Check all current time changes are covered by the uncancelled list too. A simple reminder that cancels on the same rules should tie the current queue.
* For every change triggered by time alone, count how often no further update or time change for that alert arrived for **more than 5, 15 and 60 minutes**. Use strict cutoffs. Mark a window censored if follow-up ends before or exactly at the horizon without an intervening event. Keep these out of confirmed gaps. Do not equate any gap with length of an outage or time saved.
* Use a caller-driven offline replay. Inspect a clock-only change and an obsolete reminder with the original alert ID and times. Test out-of-order input, repeated timestamps, rescheduling, ties, withdrawals, open-ended notices, invalid periods, calendar boundaries and replays without later information. Never claim background monitoring or notification delivery.
