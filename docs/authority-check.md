# Can a track, a date or an ordinal become a false replacement?

## Scope frozen before scoring

Keep the [published reader](https://github.com/SaiManas2106/detour-loop/commit/0bbfd49) unchanged. Compare the phase reader and current reader on the same three archived excerpts. Check every recommended and restricted equipment ID. Also check whether the reader highlights a passenger direction to another lift without an ID. Only an explicit instruction qualifies. Record the first output without adapting the reader. These are AI-assisted labels.

| Source | Input | What an editor should notice |
|---|---|---|
| [BKK in Budapest](https://bkk.hu/hirek/2024/04/rongalas-miatt-nem-uzemel-az-aluljarot-a-felszinnel-osszekoto-lift-a-hatar-utnal.12556/) | First paragraph beginning with the publication date on April 24, 2024 | A second lift was not yet operating. The ordinal is neither a printed ID nor permission to use it. |
| [Västtrafik in Sweden](https://www.vasttrafik.se/reseplanering/trafikinformation/?g=current&k=9081014110001480&t=train) | Indexed Gamlestaden station item, including the train list, dates, municipalities and fault statement. The live listing has rotated. | Track 2, the line numbers and the dates are not lift numbers. |
| [Taiwan High Speed Rail](https://www.thsrc.com.tw/ArticleContent/6046e5d8-3e57-4646-b065-42783eeb78a5) | Body paragraph for the Taichung work notice, excluding the title | The opposite lift is a genuine unnumbered alternative. The numbers are dates. |

The first two authorities are new to the project. Count the Budapest authority and its operating partner together. The Västtrafik item counts as one indexed snapshot across all listed trains. Taiwan High Speed Rail is familiar and the new paragraph is reported separately. Check [digests and screened identities](../data/assistance-authorities.json) and retain the original captures privately.

None qualifies as a positive in the [numbered operator test](operator-holdout.md). Empty denominators remain undefined. An empty set of IDs is insufficient evidence that a reader understood the notice or could direct a passenger.

## First readings

The [labels were fixed](https://github.com/SaiManas2106/detour-loop/commit/e47b89b) before scoring. The phase and current readers returned no passenger or restricted ID on any passage. They correctly avoided turning a track, a date or an ordinal into equipment. Both missed the unnumbered instruction at Taichung. Leaving the ID blank was right. The editor would still need to notice the instruction to use the opposite lift.

This comparison adds two new issuing authorities and one familiar operator. The authority controls do not establish precision or recall. The earlier [268-passage replay](field-panel.md#what-changed-across-the-268-passages) stays fixed. The Hungarian passage is outside that sample.

Run `python -B tools/authority_check.py` to verify the [recorded output](../data/assistance-authorities-results.json) and prior-source checks. Add `--captures artifacts` on the study laptop to verify the private inputs and rerun both readers. The record contains only fingerprints, IDs and offsets.
