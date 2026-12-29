# How often does the editor see the assistance restriction?

[Plan](linked-results.md#next-access-test) · [Reader freeze](https://github.com/SaiManas2106/detour-loop/commit/d2295b2) · [Registration](https://github.com/SaiManas2106/detour-loop/commit/a35940a) · [Sources](actions-sources.md) · [First results](../data/assistance-actions-results.json)

**Only one of six new assistance instructions was flagged.** All four facility descriptions stayed clear. The editor still needs to read the full notice, particularly when the condition and action use different sentences. Silence does not mean that a draft can be published.

| Sample | Conditions detected before → after | Unnecessary condition holds |
|---|---:|---:|
| Last 18 passages, now development | 0/13 → 7/13 | 0/5 → 0/5 |
| Including the previously new 14 | 0/10 → 6/10 | 0/4 → 0/4 |
| 10 separate transport publishers | 0/6 → 1/6 | 0/4 → 0/4 |

The only hit was the [CTMA ferry advice](https://www.traversierctma.ca/en/before-departure/accessibility-for-disabled-persons). A hold does not prove that the reader understands the distinction between requested and mandatory notice. It missed wheelchair booking in France, notice requirements in Italy, assisted boarding and vessel choice in New Zealand and a Canadian wheelchair reservation. No publisher appeared twice. All ten text fingerprints were new after masking numbers. There were no numbered recommendations or closures in this group. No independent human labels have been counted.

**What changed in the editor.** The assistance check can mark a help instruction even when it contains no lift number. It also asks for operator confirmation when a proposed substitute is described for restricted use. The [Incheon reference](linked-sources.md) is now held for that reason. Its two closed IDs and substitute remain misses. None of the earlier equipment recommendations or warnings changed in the 1,096-text replay. Four older readings gained context. A generic offer to call a help desk no longer qualifies on its own. The Boston check retained 188 correct and 132 warnings.

Run `python -B tools/actions_check.py` and `python -B tools/actions_check.py --fresh`. Public checks rescore the saved results. The local captures enable `--captures artifacts` to rerun inference and `--history artifacts` on development to verify earlier predictions. No remote model or paid service is required.
