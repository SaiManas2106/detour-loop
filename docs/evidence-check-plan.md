# Before citing a search result

A result about an elevator can be relevant yet give no cabin dimensions. A guard should ask the operator for that missing detail and keep the draft visible. It should also distinguish a cue elsewhere in the draft from a cue absent throughout.

## What is frozen

- Keep the existing elevator reader, search requests, ranks, citation storage and original answer keys fixed. No new Pinecone or Sprite calls.
- The [English evidence check](../evidence_check.py) sees only the question, current station text and which lines were selected. It checks requested details against wording in the active draft. It has no question ID, answer key or score. Missing cues take precedence over extra lines. The three outcomes are **ask**, **expand** and **review**. None authorizes publication.
- The 60 [Boston shift questions](shift-query-plan.md) and 85 [earlier citation questions](citation-plan.md) informed development. For each panel separately, take the first two semantic results, count unsupported questions flagged, supported questions flagged by mistake, and extra lines offered. Count full evidence in the pair before and after adding those lines. Keep every failure visible. Do not combine the figures into unseen performance.
- At save time check the editor’s actual selection against that same active station. Keep the existing stale-write check. A missing cue or a detail left outside the selection requires a separate, deliberate editor confirmation. A blank choice leaves the ticket untouched.

## Forward check on published wording

Freeze the guard on GitHub before choosing or inspecting external questions for this check. Use three publicly readable official English transit FAQ pages from different operators. Choose pages for clear question and answer structure, including at least one with a general passenger FAQ. Fix the source list and extraction scope before running the guard. Use the first ten complete question and answer pairs in page order on each page, or all if fewer. Keep unmatched topics. Record any extraction exclusions and use no personal data. Do not tune on the results.

Compare each question with its own published answer, then with only the next answer on that page, wrapping around at the end. Count requests to ask the operator in each condition. Report paired changes, all questions and the subset where the guard recognized a detail. Keep ambiguous matches visible. Nearby answers can share facts and official answers can refer elsewhere. This is a sensitivity test for removing source text, with no automatic judgment that an answer is correct. It does not estimate precision on unseen agencies, rider safety or end-to-end search performance.

Publish the URLs, selection, text hashes and outputs. Keep the page captures out of Git. A changed web page must fail the fixed comparison rather than silently replacing the source. No private accounts, write requests, passenger submissions or live transit decisions.

## Selected before scoring

The [source parser](../tools/faq_probe.py) pins each complete ordered list before scoring. The question must contain a question mark and have nonempty answer text. Normalize whitespace, keep the full answer as one evidence item and ignore navigation, decorative icons and feedback controls.

- [Space Coast Area Transit](https://321transit.com/faq) has 279 button and answer pairs in the general FAQ.
- [East Bay Paratransit](https://eastbayparatransit.org/frequently-asked-questions/) has 11 question headings followed by text blocks.
- [Capitol Corridor](https://www.capitolcorridor.org/faq/) has 25 question headings in its accordion. Topic labels without a question mark stay out.

The first ten per source remain the primary comparison. A separate exploratory check retains the remaining pairs on each page. Wrap only within the remaining portion of that same page. One extra East Bay row has no partner and stays out of the comparison. The additional results will be dominated by Space Coast. Report these separately. Never score a changed source as the same evaluation.
