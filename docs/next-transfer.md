# Next test outside the development material

The [December 28 release](https://github.com/SaiManas2106/detour-loop/commit/70aa06e7ada58f3a3a05192b4751f8925d785f79) is the baseline. Its reader, selector and 22 example drafts are frozen. The 90 old search questions and earlier agency samples are regression tests. Record the first failures before correcting either component.

## Lift instructions

Test unused operators. Keep outages separate from wayfinding guides and government descriptions of contingency routes. For a notice or passage, count each distinct equipment ID explicitly offered as a passenger alternative or a step in the detour. Exclude ordinary routes explicitly displaced by the outage, staff-only access, maintenance, exits, addresses and landmarks. Include listed alternatives even if one is enough. Never infer an ID from directions alone. Keep numerical segments distinct, so 1-13 and 113 cannot collide. Score plain text without metadata. Record links and content digests without republishing sources.

Use the [existing precision and recall rules](precision-plan.md). Report extra and missed links, exact sets, and prior correct links lost. Preserve the denominator for negative examples. These are small targeted samples labeled by AI. A whole new network with no numbered alternatives measures false alarms alone. The Perth material was seen during discovery and is a development stress test. Distinguish it from independent samples.

## Finding relevant draft sentences

Commission 30 new synthetic questions with independent labels, 18 answerable and 12 controls. SHA-256 of the LF-normalized input is `df1dc051e8ac513fd02817e6044efd890875d10b896cf0ebf12deb132689ffad`. Keep the answer key out of the Pinecone request. Preserve the rankings. Check for exact repeats against the 90 earlier prompts. Compare the raw first two lines and the frozen two-line selector on the same station-specific results. Count relevant lines, extras, misses, questions with at least one correct result and controls with spurious suggestions. Check individual links lost even when aggregate recall improves. Preserve full rankings in all cases. Questions about the same drafts test paraphrase transfer only.

## Human evidence

Only actual volunteer responses count. A bot reply or a visit cannot establish that a person completed an exercise. The six Boston notices measure reading agreement and usability, separately from operator transfer and search relevance. Keep all codes, usernames and individual answers out of the repository.

## First results and next unseen checks

On [the operator sample](../data/operators-first.json), the original reader recovered both MARTA alternatives and flagged no London outage controls. It also read a ride count as an equipment label twice on an Atlanta wayfinding graphic, missed both letter-only London alternatives, and extracted only part of each compound number in the Perth passages. The [first search score](../data/search-audit.json) records a second problem. Filtering lost 10 of 23 correct raw top-two lines and found two different ones. Preserve all original hits.

After corrections, test against two more independently authored, synthetic sets. The sign challenge has 32 items split evenly between positive examples and controls. LF digest `e52d1c068d0d19a5b4bae3a2bef61480b59d6cc3dfcf6b1b707469270b486450`. The search challenge has 25 prompts with 15 supported questions and 10 controls. LF digest `e03962fdf8c16b72022b771d5c49cbd3974e002279c40729562afdadd0233282`. Keep both sets sealed until the revisions are committed. Record any losses against the original reader as well as overall counts.

## Separate check for structured station guides

The [Delhi Metro accessibility guide](https://delhimetrorail.com/otherdocuments/Divyangjan%20Website-6-03-21.pdf) explicitly lists station access equipment. This is a different task. Compare the prose reader with a dedicated import mode for station guide entries. The objective is a set of listed access lift IDs per station. The output must never create outage notices, verify availability or infer a link between two closures.

The original PDF SHA-256 is `60aca5e560f3eede66cd573ca7ba264808fdd1386669592a531abf66d940f7ba`. The 218-station snapshot digest is `f1eb2c653380f3e6a9c853cef63857b7e10b4e43fbe973657659a48d0d0d0164`. Sort by SHA-256 of UTF-8 station name and reserve the first 44 for development. Score the remaining 174 once after freezing the guide reader. Inspect duplicate station names and overlapping text. Record repeated formats, false links and missing IDs separately from the other operator studies. AI labels require human review.

The development split contained 59 IDs. The prose reader found 53, missing some numeric IDs with letter suffixes. The [directory reader](../guide.py) reads explicit lift labels only in the two equipment fields and preserves the location field as evidence. All 59 were recovered without extra IDs. The source preparation code and its conventions for lists and suffixes were visible before testing. The station groups in the next split are unseen, while the column layout and identifier conventions are known.
