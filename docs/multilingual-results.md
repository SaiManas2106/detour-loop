# How much did the multilingual reader recover?

[Plan](multilingual-plan.md) · [Frozen version](https://github.com/SaiManas2106/detour-loop/commit/3af997c) · [19 passages registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/1135919) · [Publisher links and selection](multilingual-sources.md) · [First observations](../data/assistance-multilingual-results.json)

**One extra ID in an indexed university diagram caption. No gain on the 11 direct sources and zero of five access conditions caught.** This is a weak transfer result. The gap between retest and first reading matters for an editor deciding whether to reuse the advice.

| Group | IDs found before → revised | Complete lists before → revised | Access conditions before → revised |
|---|---:|---:|---:|
| Last 16, now development | 6/10 → 10/10 | 2/4 → 4/4 | 2/11 → 11/11 |
| 16 new publishers | 8/13 → 9/13 | 3/7 → 4/7 | 0/5 → 0/5 |
| 11 direct | 5/7 → 5/7 | 2/3 → 2/3 | 0/4 → 0/4 |
| 5 indexed | 3/6 → 4/6 | 1/4 → 2/4 | 0/1 → 0/1 |
| 6 with numeric recommendations | 5/10 → 6/10 | 2/6 → 3/6 | 0/1 → 0/1 |
| 2 new transit operator notices | No IDs | No lists | 0/1 → 0/1 |
| 3 comparisons excluded above | 0/2 → 0/2 | 0/1 → 0/1 | 0/3 → 0/3 |

Groups overlap. No spurious IDs or false condition holds in these rows. The new-publisher result is 61.5% → 69.2% recall with nine correct suggestions in nine attempts. Three letters come from one French route guide. All six numeric passages were Korean. With direct numbered guidance alone both readers found two of four, all at the same clinic. Every new passage has a distinct number-masked text fingerprint, including against earlier material. This does not guarantee independent wording. Removing the unverified diagram or all indexed sources removes the entire observed gain.

Neither [Motiva](https://trilhos.motiva.com.br/linha-5-lilas/noticias/2026/dezembro/-motiva-revitaliza-elevador-da-estacao-capao-redondo--da-linha-5/) nor [metronom](https://www.der-metronom.de/aktuell/re3-rb31-re4-rb41-hamburg-hauptbahnhof-aufzug-gleis-7-8-ab-18-01-2027-ausser-betrieb/) named a numbered backup. Removing the shared German rail infrastructure leaves only the Brazilian notice. There is no estimate of precision or recall for new transit outages with numbered replacements. The 95% goal remains unverified. No new passage supplied a numbered closure for testing warnings.

**Why it missed.** Lift suffixes came before the equipment noun in two directions. An alternate spelling and short command hid a pair. Hamburg split the passenger need and contact instruction across sentences. Other misses included pre-booking, a mandatory stair segment, branch-specific service and a metro approach. The related Cologne case shows why this matters. One fallback is unavailable during the second phase of works.

**Regression checks.** The 1,061 earlier distinct texts changed in nine readings. No earlier IDs or unavailable warnings were lost. Among 208 earlier labeled conditions, the two readers found 72 of 77 with one extra hold each. The Boston check retained 188 correct and 132 warnings. The last 16 development cases recovered one missed closure. Historical checks can detect regressions but cannot establish generalization.

Run `python -B tools/multilingual_check.py` and repeat with `--fresh`. The public commands rescore saved predictions. With the private capture directory add `--captures artifacts` to rerun inference and verify hashes, and add `--history artifacts` on development to compare old readings. No human annotations were used.

## Next prospective check

Treat all 19 as development from now on. Test adjacent passenger need and action sentences under tight boundaries, mandatory service limits, and suffix-first or shortened lift instructions. Keep the first scores above unchanged. After the next freeze seek distinct unseen issuers, including rail outages, accessibility and assistance guidance, numeric instructions and negative controls. Register the whole new set before scoring. Report its own counts and show direct evidence separately. Never merge repaired examples into that score.
