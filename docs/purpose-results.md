# A bulletin with every correct number can still send people the wrong way

**Try it in Test notices → Inspect one notice with the local AI → Two directions, staff required.** Select **Swapped destinations**, then **Missing assistance note**, then **Corrected draft**. The first draft puts the wrong second lift beside each destination. The second fixes the sequences but leaves out the note. All three remain with the editor for review.

![The source and draft both include lifts 8, 15 and 16. The comparison shows which second lift changed for Porto and Parco.](direction-check.png)

The demo uses invented wording. In the local Python desk, edit the draft and select **Check wording**. The offline replay contains the same three saved comparisons. Neither version checks current equipment availability.

## A decision an editor can verify

The [February](https://www.amt.genova.it/amt/metropolitana-interventi-ascensori-stazione-di-dinegro/) and [April](https://www.amt.genova.it/amt/metropolitana-interventi-ascensori-stazione-di-dinegro-2/) 2021 AMT notices describe access to Dinegro station. The articles belong to the [previously seen test](unnumbered-results.md). Each names two directions with different lift sequences. We [specified the edits before testing](purpose-plan.md) and generated four drafts per article, keeping every lift ID and staff restriction.

| Simulated edit | Drafts | ID sets matched | Sequence differences found |
|---|---:|---:|---:|
| Original lines | 2 | 2 | 0 |
| Change the order of whole lines | 2 | 2 | 0 |
| Exchange the two destinations | 2 | 2 | 4 |
| Reverse one two-step instruction | 2 | 2 | 2 |

The older checker already put all eight drafts on hold because of access conditions. The new comparison located **six changed sequences across four altered drafts**, with no alerts for changed sequences in the four controls. It preserves all eight holds. This is a more specific explanation, with no measured reduction in staff time. Missing or repeated headings and unmatched names require manual comparison. Only explicitly named directions with supported Italian wording are compared. A matching sequence cannot certify a translation or accessibility.

## First use at two rail operators

The local reader produced **zero extra passenger IDs in six lift outage pages**. None specified a numbered replacement, so precision and recall are both undefined here. Keeping only the first page for each operator and template gave the same result on four controls. One additional Nankai page described new access during railway works. It also produced no IDs and stays separate.

- Keio published [two](https://www.keio.co.jp/news/update/announce/announce2023/20230414_shinsen.pdf) [Shinsen closures](https://www.keio.co.jp/news/update/announce/announce2023/20230814shinsen.pdf) for opposite platforms. The other notices covered [Hamadayama](https://www.keio.co.jp/news/update/announce/announce2024/pdf/202400917_hamadayma.pdf) and [Sengawa](https://www.keio.co.jp/news/update/announce/announce2026/pdf/0424_sengawa.pdf).
- Nankai described a [platform change at Shin-Imamiya](https://www.nankai.co.jp/library/company/news/pdf/201015_1.pdf#page=3) and [works at Nakamozu](https://www.nankai.co.jp/library/company/news/pdf/210715.pdf#page=2). A platform, staircase device or reopening date does not supply a replacement lift ID.

The reader received extracted Japanese text. An AI assistant checked diagrams when assigning the labels. No independent human rater verified them. The reader itself received no maps. Four unavailable Tobu pages were excluded before scoring.

## A separate test outside public transit

Four English-language notices from Taman Rasuna in Jakarta all mention the same alternative lift. Two refer to residents and two specify goods transport. Each publication counts once, even when it appeared at more than one URL. Direct downloads returned 403, so we used indexed official text and recorded the digests.

| Building notices | First pass | Development retest |
|---|---:|---:|
| [Resident alternatives](https://tamanrasuna.or.id/pengumuman-3498-pelaksanaan-pekerjaan-tindak-lanjut-hasil-general-check-up--gcu--lift--tr-546-xi-2026) and [door malfunction](https://tamanrasuna.or.id/pengumuman-3515-gangguan-operasional-lift-3--barang---tower-1--tr-565-xi-2026) | 2/2 retained | 2/2 retained |
| [Repair extension](https://tamanrasuna.or.id/kegiatan-2917-perpanjangan-pekerjaan-perbaikan-lift-3-tower-16--tr-386-x-2025) and [temporary maintenance](https://tamanrasuna.or.id/kegiatan-3168-penonaktifan-lift-3-tower-10--tr-127-iv-2026) | 2 goods directions promoted to passenger advice | 0 promoted, both marked for goods |

The new English rule checks what the instruction asks the reader to move each time it mentions a lift. An explicitly recommended freight elevator can still appear in passenger advice. The rule does not infer a permanent restriction on the equipment. The same number can serve different roles on different lines. A new operator with numbered passenger alternatives remains necessary for the independent 95% target.

## Verify the evidence

[Labels](../data/direction-roles.json) · [Frozen predictions](../data/direction-roles-first.json) · [Retest and eight comparison results](../data/direction-roles-retest.json) · [Tests](../tests/test_purpose.py)

```sh
python -B tools/purpose_audit.py
python -B tools/purpose_audit.py --current
```

The public commands score stored results and check the edited examples' expected outcomes. With the original local captures, the second run also checked 580 prior passages, the earlier feed readings, the French and Swedish instructions, the Japanese maintenance example and the Genoa article results. Those stayed unchanged. No participant responses informed the labels or the changes.
