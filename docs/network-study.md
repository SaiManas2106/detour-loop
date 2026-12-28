# Network notices with numbered elevators

This supplementary stress test covers **12 distinct English MBTA notices** outside the archive’s elevator-closure category. Eight recommend a numbered elevator, including three that recommend two. Four contain only status or access restrictions for the named lifts. Seven are station issues. The remaining five cover a service change, an escalator closure, a suspension, an access issue and a facility issue.

Data provided by the Massachusetts Department of Transportation (MassDOT) via the [MBTA LAMP alerts archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). These notices are historical. The study does not check whether any route was actually accessible.

## Selection

The full archive snapshot yielded 37 alert IDs with a numbered elevator mention in the header or description after excluding IDs ever classified as `ELEVATOR_CLOSURE`. The search accepts elevator, lift and abbreviated forms, singular or plural, followed by a number. The script keeps the latest matching revision per alert. The matching revisions are from the same archive snapshot used in the [Boston study](boston-study.md).

| Exclusion in processing order | Count removed |
|---|---:|
| Prior ID or repeated wording across the five original files, Boston and recent samples | 18 |
| Single facility matching a named elevator in the header | 4 |
| Unresolved conflict between a blanket outage and specific transfer instructions | 1 |
| Repeated wording within the supplemental sample | 2 |

For comparison, Unicode NFKC normalization and case folding are followed by retaining only letters. Full notices and nonempty descriptions are compared against previous headers, descriptions and full notices. Within this sample, full notices are compared in ascending alert ID order. A match means identical normalized wording or a Python `SequenceMatcher` ratio of at least 0.90 with the candidate first and `autojunk=False`.

## Review and scope

An AI reviewer independently read each retained notice without viewing extraction code, predictions or earlier labels. The `text` field joins nonempty original `header` and `description` fields with two LF characters. Both source fields retain their original contents, including whitespace. The `facility_ids` list preserves the structured IDs, which can identify an escalator or several machines. No row has a single structured source elevator, so `lift` is null throughout.

The expected set contains each elevator explicitly recommended for a route or an option, once in first-mention order. Status updates, unavailable equipment and numbers for other purposes do not qualify. The small, deliberately selected sample has no standalone landmark-only control. Some distinct notices still cover the same detour. Report this group separately from the elevator-closure samples.

Run `python tools/sample_network.py LAMP_RT_ALERTS.parquet --check` with the same snapshot and seven prior files to verify source fields and annotation structure. These are AI-assisted labels. The LF-normalized SHA-256 of `data/real-network.json` is `8e91565f778cc6a8796522ea8feef9308fc578a46ad5951222d8064d623a1d60`.

## First result

[Version d0d7d46](https://github.com/SaiManas2106/detour-loop/commit/d0d7d46c0f3e6a1b88d31fd866d9b4d9fab87694) identified 11 of 11 recommended IDs, plus one closed elevator, yielding 91.7% precision. This missed the 95% goal. [Frozen outputs](../data/network-first.json) preserve all 12 messages’ decisions. The prior release also added one extra. Pure ID matching added six. Alert 652952 placed a long location phrase between the facility ID and its out-of-service status. No source equipment metadata was provided to the reader.

Keep this result separate from the 215 dedicated elevator advisories. This smaller set uses complete messages from different event categories, with just four controls. The 95% descriptive Wilson intervals for this reader are 64.6–98.5% precision and 74.1–100% recall.

After that error, test the correction on a further untouched sample of whole elevator notices from 2023–25 without providing their source ID. Exclude prior IDs, recurrent normalized descriptions and nearly identical alternatives. Do not select by reader response or pool first scores with reruns. This is the last independent check in this iteration.
## Rerun after correction

[Version 188f6e8](https://github.com/SaiManas2106/detour-loop/commit/188f6e8b2b4aac8d6c4b4b1b4feb82ef6fea693e) reads across location descriptions to associate an outage with the right elevator. A new numbered lift or conditional clause stops that association. This removed the extra flag and retained all 11 links on the [same notices](../data/network-rerun.json). The [57-notice follow-up](whole-study.md) is a separate first run. Reproduce both groups with `python -B tools/full_notices.py`.
