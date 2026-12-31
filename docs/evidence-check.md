# Can we answer the rider’s question?

**New local comparison.** [Try a second opinion before citing a passage](semantic-review.md). The optional check compares active lines on meaning and keeps the existing missing-detail warnings. The browser exercise below still replays the original checks.

[Try the evidence check](https://saimanas2106.github.io/detour-loop/demo/#facts) and choose an action before looking at the practice key. Try **Next example** to see a case where looking deeper helps.

**A rider asks whether a power chair and companion can fit side by side.** The top Pinecone result names the right elevator. The second discusses platform safety. Neither gives the cabin dimensions. The local check looks through all six active draft lines, flags the missing clearance detail and asks the editor to consult the operator. Alert 695483 also keeps the busway sentence on hold.

[Rule source](../evidence_check.py) · [Frozen plan](https://github.com/SaiManas2106/detour-loop/commit/354c06db851b14d57cc0a6435883334f4773bb40) · [Three source lists fixed before scoring](https://github.com/SaiManas2106/detour-loop/commit/d202c685f2a500e8b87b130bdadad75f7d778cb9) · [Scoring code](../tools/evidence_audit.py)

## Three decisions an editor can try

| Question | What the editor sees | What to check |
|---|---|---|
| N59 · Maverick | Two relevant-looking lines, no clearance detail | Ask the operator. The draft cannot support the requested fit claim. |
| N01 · Orchard | A boarding point but no voucher expiry in the first two results | Look elsewhere in the draft. The local check surfaces orchard08, which gives the validity period. |
| N26 · Maverick | Two lines mention the courtyard. The check has no rule for crossing a street. | A human still needs to ask the operator. The absence of a warning is inconclusive. |

Also try N04. The check offers two more lines. Only one contains the yellow-line instruction. At N49 the draft covers the two requested facts, but the entrance sentence remains on hold. **Coverage and permission to reuse a sentence are separate decisions.**

## How it works

The local English rules identify requests for details such as size, weight, cost and timing. For each recognized detail the check looks for candidate wording across the current station. It can detect that a possible source is outside the visible results, or that no matching wording was found. A phrase match can refer to the wrong service or condition. The check cannot interpret every question or decide whether a passenger can travel.

The check has no answer key, scores, station lookup or question ID. It cannot change a search ranking or publish text. The [private citation desk](../tools/citation_desk.py) runs it again on the lines an editor actually selects, excluding withdrawn sources. If it raises a concern, the default is to leave the citation unchanged. A deliberate manual confirmation remains possible. An outdated confirmation still fails if a source changed during review.

The browser exercise replays the saved semantic pair and precomputed local warnings, then reveals the fictional practice key when the reader chooses an action. The private desk starts with the existing hybrid ranking including ties. It checks any final selection. The new checks ran locally. [The earlier Sprite run](boston-shift.md) supplied the rankings.

## What changed on familiar examples?

The 60 and 85 question sets influenced the rules. These are development results. They show how many questions had every required line available if an editor inspected all extra suggestions. They do not measure final editor decisions.

| Development set | Missing facts flagged | Answerable questions flagged as absent | Complete in initial semantic pair | Complete with extra suggestions | Extra lines |
|---|---:|---:|---:|---:|---:|
| [Boston and nine other drafts](boston-shift.md) | 18/20 | 0/40 | 38/40 | 40/40 | 3 |
| [Earlier nine-station exercise](citations.md) | 27/33 | 0/52 | 51/52 | 51/52 | 0 |

The original semantic top-two result remains 38/40 on the Boston set. Inspecting three more suggestions changes the reading budget from 120 to 123 lines. The two gaps the rules missed were yesterday’s ticket validity (N10) and the street crossing (N26). The older exercise still misses part of glenQ06. The check recognizes a detail in 30/60 and 38/85 questions respectively. The other questions rely on manual review.

## Does it travel to other wording?

We froze the rules before collecting published questions. We then fixed the [source selection and parsing](evidence-check-plan.md) before scoring. The primary panel used the first ten complete question-and-answer pairs per site. For each question we supplied the published answer alone, then the next answer on that site alone, wrapping at ten. We kept every topic. No question exactly matched the 322 prior normalized prompts.

| Official FAQ | Questions | Recognized a detail | Warned on original | Warned after swap | Newly warned |
|---|---:|---:|---:|---:|---:|
| [Space Coast Area Transit](https://321transit.com/faq) | 10 | 2 | 1 | 2 | 1 |
| [East Bay Paratransit](https://eastbayparatransit.org/frequently-asked-questions/) | 10 | 1 | 0 | 0 | 0 |
| [Capitol Corridor](https://www.capitolcorridor.org/faq/) | 10 | 3 | 0 | 0 | 0 |
| **First ten per source** | **30** | **6** | **1** | **2** | **1** |

The original warning persisted through the swap. One new warning appeared. On 24 questions there was no recognized request to check. A neighboring paragraph can mention the same payment method or contain a different price. This makes the test useful for inspecting sensitivity but unsuitable for estimating accuracy. The rules have narrow coverage outside the practice material.

**Additional check.** The remaining Space Coast and Capitol Corridor pairs contributed 269 and 15 comparisons. The lone remaining East Bay item had no partner and stayed unpaired. We retained one repeated normalized question. Of these 284 comparisons, 39 triggered a detail check. There were 16 warnings on original text and 34 after swaps. Twenty new warnings appeared, two cleared, and fourteen persisted. This set is heavily weighted toward one site. Keep it separate from the primary panel.

The [public result](../data/faq-check.json) gives item numbers, hashes and warning categories. The original pages stay with their publishers. No official FAQ was submitted to Pinecone. The test does not establish accuracy on unseen elevator notices or savings in staff time.

## Run it locally

From the repository root with Python 3.11 or later, use the saved results. No account is needed.

```sh
python -B tools/evidence_audit.py
python -B tools/citation_desk.py --shift maverick
```

Enter `N59`, then `*` to inspect every active line. Try `m03` and press Enter at the warning to leave the ticket open. Enter `quit` to close the desk. Use `--shift orchard` to inspect N01. Each station has a separate local practice file under `.state`. No text is published.

The offline audit recomputes the two development panels and checks the published FAQ record. To repeat the external text comparison, `python -B tools/faq_probe.py --online` reads the three public sites and verifies the extracted text hashes. A changed page stops the comparison and leaves the original record intact.
