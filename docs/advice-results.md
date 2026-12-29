# How many extra checks find useful instructions?

[Plan](assistance-context-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/c8171e1) · [Labels before scoring](https://github.com/SaiManas2106/detour-loop/commit/84391fb) · [Sources](advice-sources.md) · [Observations](../data/assistance-advice-results.json)

**Three more referrals surfaced three additional instructions. Seven were still missed.** The 20 new transport publishers include 14 provisional positives and six controls in seven languages. Every draft still needs its ordinary source check. A referral is a request to check a possible access condition.

| Policy | Referred out of 20 | Useful out of 14 | Missed | Unnecessary out of 6 |
|---|---:|---:|---:|---:|
| Previous reader | 4 | 4 | 10 | 0 |
| Reader with nearby passenger context | 7 | 7 | 7 | 0 |
| Any passenger keyword | 17 | 14 | 0 | 3 |
| Refer everything | 20 | 14 | 0 | 6 |

The reader gained two of five passages that needed surrounding context, up from zero. It caught five of nine direct instructions, up from four. The gains were [Atlânticoline](https://www.atlanticoline.pt/mobilidade-reduzida/), [Rede Expressos](https://news.rede-expressos.pt/mobilidade-reduzida) and [Interbús Murcia](https://www.interbusmurcia.es/wp-content/uploads/2024/05/2024-05-03_solicitud-pmr.pdf). With any one publisher removed the gain is two to three. It disappears if both Portuguese and Spanish are excluded. We saw no loss on the four former hits. In a separate development replay, the already inspected ten passages improved from one of six to six of six, with no unnecessary holds on four controls.

The seven remaining misses include ferry requirements in English and Italian, French coach booking, Dutch transfer help and German tram boarding. The keyword comparison caught all of them. Its three additional false alarms were a ramp description, staff monitoring and accessible buses. The sample was selected for assistance content, which can favor keyword search. Seven useful referrals out of seven have a very wide 95% Wilson interval of roughly 65% to 100% under independent sampling. That calculation only illustrates sample size. Neither the sampling nor the labels support a population precision claim.

A hold only establishes that the editor is prompted. It cannot prove understanding of a deadline, an optional booking or an exception. These provisional labels still need [independent readers](field-panel.md). There were no numbered replacements in this test and no measured time or cost savings.

Run `python -B tools/advice_check.py` and `python -B tools/advice_check.py --fresh`. Public checks rescore preserved observations. Adding `--captures artifacts` locally verifies the readings against the original private text. A development run with `--history artifacts` also compares earlier readings. In 1,114 previous texts, one reading gained context and the equipment predictions and existing spans were preserved.

## Next check, fixed before collection

Try a second, explicitly optional prompt for a passenger mention with no detected condition. Preserve the stronger condition referrals, lift predictions and warnings exactly. Show the literal cue and ask the editor to read the source. Never turn a mention into a confirmed requirement. Use the same frozen vocabulary. Combining these queues is an exploratory decision prompted by the results above.

For a separate test, seek at least 12 new transport publishers in three or more languages, including descriptions of equipment and at least one language outside the main vocabulary. Register provisional advice and control labels before inference. Screen sources against all previous rounds. Report the two queues separately, flag missed cases, compare against plain keywords and reviewing everything, and count the marginal useful and unnecessary referrals. Report whether the gain depends on one publisher. No retuning on this sample.
