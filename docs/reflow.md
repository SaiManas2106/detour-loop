# Does an email line break change who gets flagged?

The same direction can be broken across lines in a forwarded message. Treating every newline as a fresh instruction can turn an out-of-service ID into advice or separate “take” from the equipment it refers to. See the [earlier comparison and protocol](lamp-wording.md#format-sensitivity-after-scoring) and [input code](../lift_reflow.py).

The reader uses line width, whether the next word could fit, punctuation, bracket balance and sentence context. It replaces a probable soft break with the same number of spaces so the editor can still highlight the original text. It protects headings, new instructions, lists, audience changes and blank lines. This pass targets English running text. Missing line breaks and ambiguous layouts can still cause errors.

## Development and transfer

**151 notices.** The 58-column exercise that exposed this issue now has 124 correct passenger links with no extras or misses, up from 111 with 11 extra and 13 missed. The original notices still have all 124 correct. None of the other three format scores changed. This is a [retest](../data/relations/reflow.json).

**196 different historical examples.** The [widths were fixed in advance](https://github.com/SaiManas2106/detour-loop/commit/4b80f2a). We used all 196 passages per width. The originals have 159 reference links. Each cell below shows correct / extra / missed links. The 94-column setting changed the layout of 178 passages. Both narrower settings changed all 196.

| Columns | Without rejoining | First try | Revised retest | Revised precision | Revised recall |
|---|---|---|---|---:|---:|
| Original | 159 / 1 / 0 | 159 / 1 / 0 | 159 / 1 / 0 | 99.38% | 100% |
| 37 | 141 / 33 / 18 | 152 / 2 / 7 | 158 / 2 / 1 | 98.75% | 99.37% |
| 71 | 141 / 12 / 18 | 156 / 0 / 3 | 159 / 0 / 0 | 100% | 100% |
| 94 | 153 / 6 / 6 | 159 / 1 / 0 | 159 / 1 / 0 | 99.38% | 100% |

At 37 columns, the first pass gained 16 correct links but lost five, failing the link preservation requirement. The revision reconnects directions spanning a station name and a lift ID. It distinguishes a number at the end of a sentence from a new list item and preserves labeled detour sections. All five lost links returned. No previously correct link was lost in the revised comparisons above. Count this as diagnostic work on familiar data.

## Wider check fixed before scoring

Freeze the reader. Test every other integer width from 32 to 100 excluding the four used in development (37, 58, 71 and 94). Use all 196 public examples at every width, including any strings that are unchanged. Keep both versions, all failures and previously correct links lost at any width. These 12,740 pairs share 196 notices. Report the lowest precision, lowest recall, count of widths at 95%, and count satisfying the stricter no-loss rule. Avoid inferring agency transfer or statistical independence from line lengths.

Run `python -B tools/reflow_study.py` for the first comparisons. The [wider check](../tools/width_sweep.py) uses the same public source, annotation and wrapping method. No new operator, volunteer or cloud observation enters this test.

## All 65 additional widths, scored once

[Code and plan before scoring](https://github.com/SaiManas2106/detour-loop/commit/4816948) · [Width-by-width results and lost links](../data/relations/widths.json)

The frozen reader reached **at least 95% precision at all 65 widths**, up from 11. Recall rose at every width. The stricter requirement of preserving every previously correct link passed at **63/65** widths. Two previously correct links disappeared while 850 link observations were recovered. There were 7,419 distinct formatted inputs among the 12,740 pairs. Counting recurring formats equally answers how the reader behaves across these widths on these messages.

| Outcome | Before rejoining | After rejoining |
|---|---:|---:|
| Correct / extra / missed | 9,446 / 1,041 / 889 | 10,294 / 71 / 41 |
| Precision over repeated layouts | 90.07% | 99.32% |
| Recall over repeated layouts | 91.40% | 99.60% |
| Lowest precision (32 columns) | 79.27% | 96.88% |
| Lowest recall (32 columns) | 81.76% | 97.48% |

The two losses involved a list split across parentheses (alert 335995, lift 978, width 32) and a walking direction with a separate asset line (alert 332630, lift 892, width 79). Both remain in the score and the model was left unchanged. These are controlled English formatting tests on a familiar network. They establish sensitivity to layout, without establishing an accuracy rate on new operators or languages.

Run `python -B tools/width_sweep.py` to check the totals. Use `--rerun` for fresh offline predictions over all 12,740 pairs. The script caches identical inputs locally within the process.
