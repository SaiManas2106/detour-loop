# Follow-up source selection

[Revision and test design frozen before search](https://github.com/SaiManas2106/detour-loop/commit/514a69656815f7f1b003fe36911948f87abd4ec7) · [Selection and scoring](../tools/condition_retest.py) · [Question and answer fingerprints](../data/condition-retest.json) · [Pre-scoring judgments](../data/condition-retest-key.json)

This separate test uses new pages for all 60 questions. The same-site alternatives are the highest-ranked other answers from the same 15 text passages using the existing BM25 implementation. One-based source positions and zero-based alternative indices are recorded. We compared normalized questions against 822 earlier forms and each other. CATA position 5 repeated an earlier question and was skipped.

| Official source | Service | Questions | Clear pairs |
|---|---|---:|---:|
| [CATA](https://www.cata.org/rider-tools/rider-guide/faqs) | Bus, Michigan | 15 | 10 |
| [Manche Îles Express](https://www.manche-iles.com/en/faq/) | Passenger ferry, English FAQ | 15 | 12 |
| [Bay Ferries, The CAT](https://www.ferries.ca/thecat/faq) | International ferry | 15 | 13 |
| [Dublin Coach](https://www.dublincoach.ie/help-faq) | Coach, Ireland | 15 | 7 |

The 42 clear pairs have a direct operator answer and an incomplete competitor. Five pairs had two incomplete answers, five had overlapping direct answers and eight contained an uncertain answer. AI-assisted builder judgments precede scoring. These clustered examples have no independent human adjudication.

Previous project material ruled out NYC Ferry, Interislander, Marine Atlantic and Owen Sound. Several sites exposed fewer than 15 complete question and answer blocks, including the Vermont bus page, Rogue Valley, IndyGo, Quinte Transit and SunRail. Some candidates had unavailable or incomplete page content, including Spokane, Reading Buses, Dublin Express, Great Journeys New Zealand and Gorge Pass. No model outputs were consulted in source selection.
