# Cross-agency check and search changes

Freeze the reader and comparator at [d4abe16](https://github.com/SaiManas2106/detour-loop/commit/d4abe166e891faa5602fda4541ce552472737315). No new agency predictions have been run. Boston and New York are already known. Source discovery has identified some potential examples, so record which records were used to design changes. Treat the first score from each previously unused source as the main finding.

## Reference detection

- Include original English agency directions and controls, keeping the complete notice when available. Preserve source, scope and label provenance. Remove duplicate wording. Do not copy restricted feed contents into Git. If only a snippet can be used, report that distinction.
- Only supply notice text and, where provided by the source, the affected lift ID. Compare unique other numbered lifts recommended for any passenger. Exclude outages, location references, unnumbered recommendations, non-lift numbers and directions requiring future restoration. Separate regular wayfinding from outage alternatives. If an agency has only controls it can measure false flags, never recall.
- Before running each batch, fix its sample and AI-assisted labels. Where volume permits, keep an additional group of locations out of development until the next version is fixed. Include failures, earlier and current predictions, precision, recall and actual denominators. Do not count follow-up corrections on known text as independent. Check source spans, the browser implementation and every existing regression set.
- Target at least 95% observed precision, no reduction in recall or loss of previously correct links on the same samples. Show uncertainty for small samples. No claim about operational safety or accuracy in a different population.

## Draft retrieval

Retain the original hybrid rankings, including unsupported answers, on both collections of 20 questions. Revise the candidate selection for editor lookup using only query text, draft text and Pinecone results. No question IDs, station-specific overrides or labels. Do not alter the historic hold logic or make search responsible for clearance.

Evaluate on an additional 30 questions written independently from the drafts without access to rankings or filter logic. No tuning on this set before scoring. Run the new questions through the actual private Pinecone connector. Compare the raw first two lines and at most two refined suggestions on identical hits. Report the number of answerable questions with a relevant result, unsupported questions with any result and the exact number of correct, extra and missed lines. Seek fewer unsupported suggestions without losing a successful question or relevant line. These questions are synthetic, separate from transfer to a new agency.

## Voluntary testing

A short public reading exercise measures interpretation and friction separately from the reader evaluation. It shows no software suggestions or reference answers. A response requires a voluntary private message. Do not publish individual replies, handles or response codes. A small convenience sample does not establish operational value.
