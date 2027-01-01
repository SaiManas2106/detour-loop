# Booking answers, prospective test

The [last trial](support-review.md) counted 14 false prompts from the existing editor. Nine involved booking questions. A passenger may be told to buy from the driver on the day. That can answer whether a reservation is compulsory. It does not tell them how far ahead reservations open.

## Decision under test

Freeze [the candidate](../booking_review.py) and [sampling code](../tools/booking_panel.py) before looking for new sites. The reference is [the current detail editor](../detail_review.py), without either experimental missing-answer check. Keep both CPU models and all search results fixed. No training. The candidate may retire only an incidental booking or advance notice warning when a single selected passage addresses the requested operation. Preserve citations, visibility, independent conditions and comparisons. A missing warning never approves text.

Earlier FAQ evaluations, searches and fictional examples are development material. The [first study](subject-plan.md) and its follow-up are no longer fresh tests. Do not select thresholds on the next sample. Evaluate the first frozen candidate once and retain the result even if the decision is negative.

## Collect and lock

- Use 12 additional English-language passenger transport or ticketing FAQ domains, one page per domain. Seek different modes. Select on page structure and coverage before running the models. Require at least eight distinct usable entries and four booking screen matches per site.
- Take at most 60 entries in page order, skipping repeated, empty or oversized entries and 1,621 known normalized questions. Exclude earlier pools in this panel too. Select the first 12 matches to the booking screen and four other questions per page. For each, take the published answer and the two highest other BM25 passages on the same page. Keep positions and fingerprints. Do not distribute raw pages.
- Label all three independently with the [existing rubric](fare-plan.md) before inference. D answers the request, I is insufficient including a mere referral or incomplete multipart answer, U means uncertain. A question about how early one **should** book may be answered with advice. A question asking how early one **can** book needs the opening limit. A requirement needs a policy or an actionable alternative. A recommendation alone does not establish a requirement.
- Identify indirect answers marked D in the key before scoring. These supply the requested decision through a consequence, alternative transaction, remedy or concrete instruction without stating the requested rule explicitly. Keep this subset descriptive. Commit the sources, hashes, key and scoring code before inference. Project judgments are not independent human labels. Prior exposure during pretraining cannot be ruled out.

## Compare

Count a warning on an insufficient selection as useful and a warning on a direct selection as false. Report precision and recall on all clear published-versus-nearest pairs with one D and one I. Show booking-screen matches and controls separately, actual topic, excluded pairs, indirect answers and site sensitivity. Test each side, both ID orders, both alternatives without the published text and every individual selection when all three are present. Include a comparison that retires booking prompts by relative score alone. Report results separately for dependent settings.

Aim for at least 95% precision before rounding on all clear pairs and no loss of recall. Allow an optional local check only if booking-topic false prompts fall on clear pairs, overall precision improves, no useful warning disappears anywhere, no new false or uncertain prompt appears and development and practice checks pass. No reversal of the result by changing the key, resampling or tuning. Keep the two previous experiments out of the editor.
