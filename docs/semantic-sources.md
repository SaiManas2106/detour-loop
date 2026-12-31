# New questions selected before model inference

The [earlier commit](https://github.com/SaiManas2106/detour-loop/commit/f4a068f174bd55d07490a8ae32da85e68337b21e) fixed the rule and [test protocol](semantic-plan.md). The [panel](../data/semantic-panel.json) contains question and answer fingerprints, order, the lexical comparison and results of the old local detail check. It contains no new model scores. None of these four domains occurred in the prior repository's transit datasets. The source pairs are new to this project. The training history of public pretrained models cannot rule out earlier exposure.

| Operator | Structure used | Rows |
|---|---|---:|
| [Leduc Transit](https://www.leduc.ca/residents/leduc-transit/transit-faq) | Accordion titles and matching bodies | 15 |
| [CTrail eTix](https://etix-faqs.ctrail.com/) | Leading question in each formatted text block and the remaining content | 15 |
| [Steamship Authority](https://www.steamshipauthority.com/about/faqs) | Question headings in the full listing through the next return link | 15 |
| [Black Ball Ferry Line](https://www.cohoferry.com/faqs) | Accordion titles and matching bodies | 15 |

The [selector](../tools/semantic_panel.py) skips a CTrail section label without a question mark. It found no duplicates in the selected rows against 637 old prompts and FAQ records (636 distinct normalized forms). This screen detects exact normalized repeats only. The sites cover four operators across three kinds of service. Two are ferry operators. Northern returned a restricted page, Capital Metro had fewer than 15 questions, VTA's list used truncated answers and NJ Transit and VTA appeared in prior datasets. Each discarded page was excluded before model inference.

The [labels](../data/semantic-labels.json) are AI-assisted builder judgments made by reading the corresponding public passages before scoring. Each pair is the operator answer followed by its strongest alternative under the existing station BM25 implementation. D means direct support, I incomplete support and U unclear. We kept four cases with neither answer direct, two with both direct and two with an unclear alternative. Only 52 pairs have one directly supported answer with one incomplete alternative. We will also report all 60 source comparisons. Numerical source positions in the panel start at one. List indices for ranking start at zero.

No judgment about present-day operating policy is implied. The assessment concerns only whether the source contains an answer. We do not publish a copy of the external texts. The verification script must reject source drift and keep the original receipts.
