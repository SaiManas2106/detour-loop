# How many instructions reach the editor?

[Protocol](cues-results.md#next-check) · [Reader freeze](https://github.com/SaiManas2106/detour-loop/commit/1d1eef6) · [Registered labels](https://github.com/SaiManas2106/detour-loop/commit/bb7cf0f) · [Sources](nordic-sources.md) · [First readings](../data/assistance-nordic-results.json)

**Six useful holds, up from zero. Five instructions still missed by the automatic check.** These 16 new publishers include 11 passages with an access instruction and five descriptions. An extra prompt is a place for a person to look, never an automatic hold. No option authorizes publication.

| Review policy | Checks requested | Useful out of 11 | Missed | Unnecessary out of 5 |
|---|---:|---:|---:|---:|
| Previous condition check | 0 | 0 | 11 | 0 |
| Scandinavian condition check | 6 | 6 | 5 | 0 |
| Passenger keywords | 12 | 7 | 4 | 5 |
| Holds and optional prompts | 14 | 9 | 2 | 5 |
| Check all | 16 | 11 | 0 | 5 |

The six holds flag a passenger need with an associated action. [Reis Nordland](https://www.reisnordland.no/vilkar-og-betingelser-ferge) and [Læsøfærgen](https://www.laesoe-line.dk/kom-godt-afsted) were missed by simple passenger keywords. Compared with the six holds, the optional queue adds eight checks. Three bring another instruction to the editor and five point to facility descriptions. Reviewing the last two would uncover **two more instructions**. An editor should still check every source. This test measures triage and leaves no evidence of time savings.

| Language | Automatic before → after | With optional prompts | Descriptions flagged by holds / prompts |
|---|---:|---:|---:|
| Swedish | 0 → 3 of 4 | 4 of 4 | 0 / 2 |
| Danish | 0 → 2 of 2 | 2 of 2 | 0 / 1 |
| Norwegian | 0 → 1 of 5 | 3 of 5 | 0 / 2 |

**Where it failed.** The added prompts point to the SJ deadline, Østfold driver signal and Brakar securement instruction. Even the wider queue misses [Bane NOR](https://www.banenor.no/reise-og-trafikk/assistanse-pa-stasjonene/) where the service is identified in a form heading, and [Snelandia](https://snelandia.no/reise/info-om-reisen/) where the need and the ferry arrangements use more general language. Norwegian is the weakest group. A correct hold does not establish that each deadline, restriction or exception has been understood.

**Robustness.** Removing any one publisher leaves five to six additional correct holds. Removing all Swedish examples leaves three. All earlier automated decisions on 1,114 older texts stayed unchanged in the Scandinavian regression check. The separate [20-source](advice-results.md) and [19-source](cues-results.md) first runs reproduced under their frozen readers. None of the 55 passages names a numbered replacement for a closed lift. The results cannot support a claim of 95% precision on unseen transit outages. Six of six useful holds is too small to establish that even on this narrower task. The sources were selected intentionally and some share services. Project labels are provisional, pending [independent readers](field-panel.md).

Open **Quick tour → Review five drafts → Compare real passenger guidance** to vary the policy on this same sample. Run `python -B tools/nordic_check.py` to check the preserved readings, and `python -B tools/transfer_summary.py` to measure dependence on individual publishers across all six rounds. With the original private captures, add `--captures artifacts` to the first command for local inference.
