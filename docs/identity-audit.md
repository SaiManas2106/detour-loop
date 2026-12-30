# Which lift should an editor check?

**Follow-up** · The new [structured report comparison](board-review.md) now identifies the 17 stopped units in the Buenos Aires examples when the editor supplies the printed ID. The original text-only results below are preserved. The three Italian prose cases remain outside this lookup.

**A general hold can hide a missed closure.** In 49 controlled draft comparisons the editor asked for manual review every time. Twenty drafts pointed at a lift marked closed in the source. None of those 20 got an equipment-specific warning. Treat the two outcomes separately when evaluating how much work an editor can avoid.

[Locked plan and Valencia labels](https://github.com/SaiManas2106/detour-loop/commit/9cb9617) · [Frozen target](numbered-validation.md) · [Audit data](../data/relations/identity-audit.json) · [Tests](../tests/test_identity_audit.py)

## How a number gets misread

In the [Buenos Aires feed](https://apiaccesibilidad.emova.com.ar/Accesibilidad.svc/getlineas) snapshot, station 502 pairs internal code A1 with passenger lift **4** and A4 with passenger lift **1**. Both were listed as working. Imagine A1 stopped. A draft warning that simply dropped the letter would flag the other lift.

The [operator’s board](https://emova.com.ar/index.php/accesibilidad/) shows a passenger description and status for each unit. The audit kept them together within the line and station. It compared those descriptions with the tempting shortcut of taking the digits after A in the internal code.

| Which unit does the shortcut identify? | Actual stopped units | Simulate each unit stopped once |
|---|---:|---:|
| The matching passenger number | 15 | 95 |
| Another lift at the same station | 0 | 13 |
| No usable numeric suffix | 2 | 7 |
| **Total** | **17** | **115** |

These 115 rows cover 42 stations in one snapshot. The 13 mismatches span five stations. The simulation changes which unit is stopped, not the identifiers. No observed outage was assigned to the wrong lift in the first column. Reading a status directly from a feed gives no evidence that a passenger should take that lift. This audit introduces no new routing or model behavior.

## What happened on the editor screen

We used the original [Buenos Aires station blocks and Genoa sections](scope-plan.md). For each proposed ID, the draft contained only an instruction to use that lift. These drafts are artificial. The [local editor](../notice_demo.py) can compare free text or refer a direction to a separate manual check. Both paths count as a hold. Only an explicit match to the closed ID earns a specific warning.

| Input | Proposed ID | Drafts | General text hold | Direction hold | Explicit closure warning |
|---|---|---:|---:|---:|---:|
| Buenos Aires | Stopped | 17 | 17 | 0 | 0 |
| Buenos Aires | Working | 23 | 23 | 0 | 0 |
| Genoa | Closed in that section | 3 | 1 | 2 | 0 |
| Genoa | Other | 6 | 2 | 4 | 0 |

Six drafts lacked a free-text comparison. Inspecting the direction comparison confirmed six holds. The [record](../data/relations/identity-audit.json) retains both the missing text result and the direction decision. No other comparison was missing. The 29 other proposals are controls for an explicit closure warning. They might omit a condition or describe a different journey, so the holds are not necessarily false alarms. No time savings can be inferred.

## What the frozen reader recognized

The [multilingual number pattern](../multilingual_review.py) matched all 20 affected IDs at the exact position in the original line or heading. The [narrower closure pattern](../closure_evidence.py) matched the three Italian labels only. None of the 20 had a recognized adjacent fault phrase at those positions. The two separate [candidate probes](reader-coverage.md) also missed the 20 IDs on those fragments. These checks cover different parts of the reader.

We held the ID constant and varied the form of the statement. Both reader versions produced the same counts with and without the number marker.

| Constructed wording | Marked | Unmarked |
|---|---:|---:|
| Spanish board status | 0/17 | 0/17 |
| Spanish status word alone | 0/17 | 0/17 |
| Spanish out-of-service sentence | 17/17 | 17/17 |
| Italian closure heading | 0/3 | 0/3 |
| Italian closed adjective | 3/3 | 3/3 |
| Italian out-of-service sentence | 3/3 | 3/3 |
| False closures on operating controls | 0/20 | 0/20 |

These are **160 controlled presentations**, including repeated strings. No extra lift IDs or passenger alternatives appeared. The contrast points to how the status is phrased and attached to the lift. The number marker alone did not explain these misses. The original cases remain failures, with no change to the model, weights or thresholds.

## A new operator in Spain

The [Metrovalencia board](https://www.metrovalencia.es/es/avisos-e-incidencias/) showed four lift faults across Beniferri, Alameda and Jesús on the recorded visit. Two faults belonged to the same station. The numbers 35, 16 and 7 were parts of addresses. Both releases correctly returned no passenger or affected equipment IDs on the [three source passages](../data/relations/valencia-readings.json). This tests whether the software invents a number. The board offered no numbered substitute, so it cannot establish [replacement precision or recall](numbered-validation.md).

## Reproduce offline

```sh
python -B tools/valencia_review.py
python -B tools/identity_audit.py
python -B tools/numbered_validation.py
```

With the private source archive, add `--captures artifacts` to repeat inference. Without it, the [audit](../tools/identity_audit.py) checks the saved evidence, recounts the draft outcomes and runs the controlled examples locally. Source texts and human responses are excluded. The [next validation](operator-holdout.md) still needs original replacement instructions at unfamiliar operators. Independent human readings would help verify the labels.
