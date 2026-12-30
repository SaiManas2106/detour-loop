# First readings on closures and passenger alternatives

The [reader at 3eee8c4](https://github.com/SaiManas2106/detour-loop/commit/3eee8c4) was frozen before this search. [Protocol](closure-transfer.md) · [locked fingerprints and labels](../data/assistance-wayfinding-closure.json)

## Scope and decisions before scoring

On 30 December 2026 we looked for first-party outage notices and directions. Searches included English ferry alerts, German and Italian closures and Japanese entrance-side descriptions. This purposive sample tests specific failure modes. It does not estimate their frequency. Only the first three passages are outages from new transit operators. They come from **two** operators. Each has a distinct template. One bulletin page carries both Washington alerts. Count that source as one operator even if both examples are correct.

The Washington alerts explicitly offer working equipment to customers in the same terminal after an outage. Count both named alternatives at Mukilteo as passenger IDs. For Seattle score the distinguishing side, not the failed side or just the street name. These are offers of alternatives rather than imperative directions. If an imperative is required, the transit set contains zero numbered positives. Give no credit for a number without the correct role. Score the exact distinguishing phrase and a covering highlight together. A highlight on a control is an extra prompt. A numbered alternative is not an unnumbered control.

We screened earlier operators, related networks and hosts, exact and normalized text, masked patterns and containment in either direction against 1,388 earlier passages and within this set. A shortened Fujisawa example overlapped prior material and was removed before scoring. Two venue directions concern familiar metro systems. The Berlin S-Bahn report is kept separate for possible overlap with DB infrastructure. BVG's retrospective is separate from ongoing disruptions.

AI-assisted readings use original passages, without list bullets or question labels. The captured passages remain local. Fingerprints, positions and summaries are public. Dynamic bulletins can rotate. The Washington dates identify historical snapshots. None of these entries verifies current availability.

## Locked cases

| Document | Role | Expected interpretation |
|---|---|---|
| [Washington State Ferries](https://wsdot.com/ferries/schedule/bulletin.aspx?source=post_page---------------------------) | operator outage | Mukilteo, 21 December. Lift 1 is closed. Lifts 2 and 3 are offered to customers. |
| [Washington State Ferries](https://wsdot.com/ferries/schedule/bulletin.aspx?source=post_page---------------------------) | operator outage | Seattle, 23 December. An east-side alternative is distinguished from the affected south side. |
| [Kumamoto Ferry](https://www.kumamotoferry.co.jp/wp-content/uploads/info_20210823.pdf#page=2) | operator outage | The terminal lift is closed. Stairs and a walking approach are alternatives, with no passenger lift recommendation. |
| [Ariake Ferry](https://www.ariake-ferry.com/elevator/) | operator advisory | The vessel counts are not car identifiers. Wheelchair users are asked to call ahead. |
| [Mersey Ferries](https://www.merseyferries.co.uk/tickets-and-pricing/river-cruise-beatles-story/) | facility outage | An attraction served by the ferry reports step access only. |
| [Maruta](https://maruta-mogura.co.jp/maruta/wp-content/uploads/2023/12/2024%E5%A4%A7%E4%BC%9A%E6%A1%88%E5%86%85.pdf#page=3) | facility guide | The right side of the entrance identifies the lift. The fifth floor is a destination. |
| [Sompo Risk Management](https://image.sompo-rc.co.jp/uploads/seminar/pdf/pamph_semi_20180521.pdf#page=2) | facility guide | Entrance side and an explicit destination floor, with an intervening adverb. |
| [Nishikita Ono Clinic](https://nishikita-ono-clinic.com/%E9%99%A2%E5%86%85%E5%86%99%E7%9C%9F/) | facility guide | The lift on the right after entering, followed by a clinic floor. |
| [Sofmap](https://a.sofmap.com/contents/?id=hajimete-event&sid=access_akiba04) | facility guide | Choose the lift on the left as you face the building. |
| [Tennozu Galaxy Theatre](https://www.gingeki.jp/faq) | facility guide | The lift at the right front of the theatre, followed by permission to use it. |
| [Baisouin](https://baisouin.or.jp/access/) | facility guide | An instruction to use a particular exit if using a lift. No specific lift is recommended. |
| [Izumi Hall](https://www.izumihall.jp/visitor/barrierfree) | facility guide | The lift near a numbered exit. The exit number does not identify equipment. |
| [Comune di Saluzzo](https://comune.saluzzo.cn.it/argomento/accesso-allinformazione/) | facility outage | Town hall outage with a date and street address. Neither identifies a unit. |
| [Berliner Verkehrsbetriebe (BVG)](https://www.bvg.de/de/unternehmen/herzensprojekte/streckenbauwerke_u-bahn) | operator report | The operator describes a past temporary outage during tunnel work. No unit number. |
| [S-Bahn Berlin](https://sbahn.berlin/fahren/bahnhofsuebersicht/barrierefrei-unterwegs/aufzugs-fahrtreppenstoerung/?acc=acc2000-tab150) | affiliate outage | The track number in a station outage describes the platform, not the lift. |

## First results

The [labels were committed first](https://github.com/SaiManas2106/detour-loop/commit/05895f9). The [outputs](../data/assistance-wayfinding-closure-first.json) preserve both readers. Every case is included. Only the Akiba venue changed. It gained a covering instruction and an exact location.

| Group | Passages | Instruction found, earlier → revised | Exact place, earlier → revised | Extra prompts on controls, both |
|---|---:|---:|---:|---:|
| Washington State Ferries | 2 | 1/1 → 1/1 | 0/1 → 0/1 | No controls |
| Kumamoto Ferry | 1 | No positives | No positives | 0/1 |
| Other publishers and document roles | 9 | 1/5 → 2/5 | 0/5 → 1/5 | 0/4 |
| Familiar or related networks | 3 | 1/1 → 1/1 | 1/1 → 1/1 | 1/2 |

**Numbered roles on new operators.** At Mukilteo both readers missed both alternatives (0 correct, 0 extra, 2 missed) and the affected unit (0 correct, 0 extra, 1 missed). Recall was 0/2 and 0/1 respectively. Neither emitted any IDs, so precision is undefined. Kumamoto had no numbered alternatives, no predicted IDs and no extra location prompt. No previously correct link or place was lost. All numbered positives came from a single notice on one network. The 95% goal is unproven.

**What an editor still has to do.** At Seattle the reader selected the sentence about available lifts but missed the side. The clinic got a highlight without its location. The Sompo, Sofmap and theatre instructions were missed. The Izumi Hall exit reference was retained. Both readers also highlighted an exit instruction at Baisouin as a potential lift recommendation. A missing warning cannot clear a draft. The desk needs source review even when no number is extracted.

Run `python -B tools/closure_field.py` for per-operator and grouped counts. With the original passages use `--captures artifacts` to verify every original coordinate against both saved readers. The [controlled exercise](closure-transfer.md#development-and-stability) answers a different question about reused IDs in constructed drafts. Keep these field scores separate.

## What happened to proposed directions?

After saving the first readings we tried **seven fictional English drafts** in the actual local editor. At Mukilteo the four proposals used the closed ID, each of the two supported IDs and one unsupported ID. At Seattle we kept the correct side, substituted the closed side and omitted the side. All seven received the same manual hold. None was cleared. The desk also failed to distinguish the three supported alternatives from the four problematic drafts, so the editor still had to resolve every case.

Reproduce with `python -B tools/closure_field.py --captures artifacts --drafts` and the private inputs. The command checks the original readings before exercising the current editor. These probes are post-score diagnostics on familiar sources. They add zero independent agency observations. A future reader needs to distinguish these choices while keeping review mandatory.
