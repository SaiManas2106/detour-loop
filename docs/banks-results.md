# Do multi-lift warnings and indirect instructions transfer?

[Plan](banks-plan.md) · [Reader frozen before collection](https://github.com/SaiManas2106/detour-loop/commit/df27fb8) · [References registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/3c05a7f) · [Sources](banks-sources.md) · [First readings](../data/assistance-banks-results.json)

**The improvement on older notices did not repeat on these 21 new publishers.** Both versions referred the same useful Norwegian instructions. They missed the same two Japanese closure lists. The Aonami Line maintenance schedule triggered no spurious recommendation. No newly found operator directed passengers to a printed replacement lift during a transit outage. That metric remains unmeasured.

## First reading on December 30, 2026

| Decision or extraction | Previous | Frozen update |
|---|---:|---:|
| Norwegian transport instructions referred | 4/4 | 4/4 |
| Norwegian venue instructions referred | 4/5 | 4/5 |
| Norwegian holds / useful optional prompts | 2 / 6 | 2 / 6 |
| Norwegian inventory controls referred | 0/2 | 0/2 |
| Japanese closures, whole notices exactly right | 1/3 | 1/3 |
| Japanese warnings, individual affected units | 2/20 | 2/20 |
| Extra Japanese closure warnings | 0 | 0 |
| Japanese and Korean wayfinding IDs | 3/4 | 3/4 |
| Extra passenger IDs across all 21 | 0 | 0 |

An editor relying only on holds would miss six useful Norwegian passages that received prompts. Both versions missed a gallery without step-free access. Dropping any one publisher leaves zero change in useful referrals. Excluding both Telemark publishers leaves 6/7 useful instructions referred, with no unnecessary referrals on the two inventories.

One hospital notice accounts for 16 of 20 affected IDs. Removing it leaves 2/4. The other missed notice prints two units in a flattened maintenance table. The Asahikawa work schedule accounts for both correct warnings. Its operating unit and staff-guided qualification were missed. Omitting that ambiguous passage leaves 0/18 warnings. Two freight IDs went unclassified and neither was offered as a passenger lift. The Japanese visitor direction was missed. Both Korean guides yielded their three IDs, with one unnecessary hold on parking directions and a missed pet restriction. These separate tasks cannot establish 95% recall or precision on replacement lifts.

## Development and stability, kept separate

Replaying 176 earlier passages, useful conditions reached the editor in 92/103 cases before and 94/103 after. Holds rose from 73 to 80. Unnecessary prompts stayed at 10/73 and there were no false holds. No previously correct referral, warning, operating ID, passenger ID or hold disappeared in the paired comparison. On the [earlier round](dated-results.md), Japanese warnings rose from 4/6 to 6/6, operating IDs from 0/3 to 3/3 and qualifications from 0/2 to 2/2. Norwegian holds went from 3/8 to 8/8 with all eight referrals preserved.

Three separate earlier operator examples from Otsu, Sound Transit and ÜSTRA retained all three replacement IDs and both warning IDs. A stability pass over 1,114 older texts found one added condition and no removed IDs or conditions. These overlap earlier material, so they cannot increase the fresh sample. Recognition uses local rules over a fixed reader. Reference labels are provisional and were prepared with AI assistance.

The [private two-reader form](field-panel.md) supported 182 passages from eleven rounds at this stage. Up to 32 IDs fit one answer. A browser rehearsal exported a list of 16 IDs. The public English exercise is separate. Neither an automated rehearsal nor an unverified response code is an independent adjudication.

## Verify the comparison

Run `python -B tools/banks_check.py` for public paired readings. With the original ignored inputs, run `python -B tools/banks_check.py --captures artifacts --development` to recheck passage fingerprints, rerun both readers, compare prior decisions and measure stability. No third-party passages or participant answers ship in the public record.

## Next comparison specified before further development

Keep these first readings unchanged. Separate a follow-up that recognises a bounded Japanese lift section with a shutdown heading and explicit units, and Norwegian access limitations expressed through a specific barrier or directed action. Reject retractions, floors, counts, unrelated equipment, generic facility descriptions and staff policies. Require literal spans. Use fictional counterexamples and count these 21 cases only as development in the follow-up. Freeze any new candidate before a separate search and label the new material before scoring. Report missed cases, false prompts, individual warnings and complete lists. Again reserve numbered transit replacements for direct instructions from new operators.

The [follow-up results](sections-results.md) preserve the distinction between replaying these passages and testing later publishers.
