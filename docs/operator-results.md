# How the reader travels across networks

These are results for the browser reference rules and their Python counterpart. The [separate standalone reader](interchange.md) differs on both Perth paragraphs. All 24 passages are now development evidence.

[Predeclared comparisons](next-transfer.md) · [First operator results](../data/operators-first.json) · [Corrected replay](../data/operators-retest.json) · [Try the example](station-check.png)

The historical material asks three different questions. Do the notices give an actual passenger instruction? Does a station directory list the same lift? Is there evidence that two outages overlap? Only the third question can support a timed conflict.

## What broke outside Seattle and Boston

Each group was scored using the same [prior release](https://github.com/SaiManas2106/detour-loop/commit/70aa06e7ada58f3a3a05192b4751f8925d785f79). Two AI readings agreed on the Atlanta and London sets before scoring. The sample includes very few positive examples. A clean group of controls shows the absence of false alarms in those examples only.

| Source | First correct ID sets | First error | Known rerun |
|---|---:|---|---:|
| Atlanta MARTA outage material | 8/8 | None. Two explicit recommendations. | 8/8 |
| MARTA transfer directions | 2/4 | Two references to repeated rides were interpreted as equipment X2. | 4/4 |
| London TfL outage notices | 7/7 | Seven controls, no recommended IDs. | 7/7 |
| TfL guide and information requests | 1/3 | Two independent single-letter labels were omitted. | 3/3 |
| Perth development passages | 0/2 | Truncated compound numbers and displaced ordinary routes. | 2/2 |

- **Atlanta.** The [service page](https://itsmarta.com/singletracking.aspx) changes over time. Other historical examples include a [briefing, p. 9](https://itsmarta.com/uploadedFiles/More/About_MARTA/City%20of%20Atlanta%20Briefing_Q3.pdf#page=9), [meeting material, p. 29](https://itsmarta.com/uploadedFiles/More/Board_of_Directors/Approved%20Minutes%20BMC%2007252024.pdf#page=29) and four sections of one [Five Points graphic](https://itsmarta.com/uploadedFiles/More/About_MARTA/News_and_Press/MARTA_News/MARTA%205Points%20ADA%20Infographic%20070124.pdf). Those four sections are correlated. Some text required transcription.
- **London.** We deduplicated descriptions from the [Tube disruptions](https://api.tfl.gov.uk/StopPoint/Mode/tube/Disruption) and [other rail disruptions](https://api.tfl.gov.uk/StopPoint/Mode/dlr,overground,elizabeth-line,tram/Disruption) feeds. The [step-free guide](https://content.tfl.gov.uk/step-free-tube-guide-map.pdf#page=2) excerpt came from indexed official text. The [London Bridge response](https://tfl.gov.uk/corporate/transparency/freedom-of-information/foi-request-detail?referenceId=FOI-3147-2627) and [interchange response](https://tfl.gov.uk/corporate/transparency/freedom-of-information/foi-request-detail?referenceId=FOI-1548-2627) provide additional examples. Excluded indirect emails and unverified alert copies.
- **Perth.** Two [2015 parliamentary replies](https://www.parliament.wa.gov.au/Hansard/hansard.nsf/0/4EBE23227E4729BF48257E11001A556A/%24file/C39%20S1%2020150319%20All.pdf#page=77) described alternative paths. We joined wrapped lines. These passages were seen during discovery. They are useful for testing whether the reader preserves both numeric segments.

The [revision](https://github.com/SaiManas2106/detour-loop/commit/de051ad275264be923fb7fe6c3ffb294ee7e3661) then faced [32 independent synthetic signs](../data/sign-tests.json). The original reader found 10/20 with eight extra IDs. The revision found 20/20 with three extras, **86.96% precision and 100% recall**. It missed no prior correct link. The false flags involved a future reopening and two withdrawn instructions. The subsequent repair passed all 32 on a known rerun. [First run](../data/sign-first.json) · [Rerun](../data/sign-retest.json).

## Can the station directory identify the same lift?

In **Test notices**, choose **Check a missing lift number**. The first direction references 3-07. The example directory lists 307. The reviewer sees the exact location and source row. Change 3-07 to 307 in the first notice to simulate a verified correction. A second conflicting link appears and completes the loop. The app never changes an ID automatically.

Paste a single station's three columns as tab-separated rows, or use three lines per row separated by a blank line. The first two fields identify entrance and internal equipment. The third is a location. A gate number, phone number or nearby landmark cannot supply an ID. Check unsupported rows manually. Review compares directions extracted from the active simulation only. A matching list does not prove that extraction was complete. A missing listing needs a source check. Equipment at different stations can share an ID. Nothing in the directory alters an outage window, resolves a hold or enters the exported comparison.

### Delhi Metro station guide

The [historical accessibility guide](https://delhimetrorail.com/otherdocuments/Divyangjan%20Website-6-03-21.pdf) has 390 rows across seven pages. We grouped 231 serials into 227 named stations, excluded two sites seen in prior discovery and removed seven duplicate station passages. These are structured directory fields. The two AI label readings agreed, with a second PDF extractor cross-checking the equipment mentions. The label generation and parser share knowledge of the format. No human or agency adjudication has occurred.

| Same 174 reserved stations, 269 expected IDs | Correct | Extra | Missed | Exact stations | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| [Prior prose rules](../tools/guide_prose.json) | 257 | 0 | 12 | 166 | 100% | 95.54% |
| [Frozen directory rules](../data/guide-test.json) | 264 | 0 | 5 | 171 | 100% | 98.14% |
| [Known retest after repairs](../data/guide-test-retest.json) | 269 | 0 | 0 | 174 | 100% | 100% |

The [first 44 development stations](../data/guide-dev.json) were separated by a hash of the station name. After the [reader freeze](https://github.com/SaiManas2106/detour-loop/commit/72343724dbff39d14c69c3eb5a4357269b695a22), the first attempt at the other 174 stations recovered twelve additional IDs but lost five earlier correct IDs across three stations. Seven stations were marked for manual review including all three misses. Qualifiers following a list and a missing internal cell caused the errors. We preserved both original scores. Repeated layouts make these results optimistic on different guide formats. Do not combine them with passenger direction scores.

## Reproduction

Run `python -B tools/verify.py` to check the stored reports, sign inputs and synthetic cases offline. The public repository omits source snapshots for the real notices. It includes source links, record hashes, predictions and totals. Original agency text was also rechecked locally across both implementations. The two passes on the station guide can be reproduced from the exact PDF linked above with the optional pdfplumber 0.11.9 package. Use your own local file path.

```sh
python -B tools/guide_eval.py --pdf /path/to/Delhi.pdf
python -B tools/guide_eval.py --pdf /path/to/Delhi.pdf --current
```

[Source preparation](../tools/guide_source.py) verifies the PDF and extracted data hashes. [Scoring](../tools/guide_eval.py) verifies the station split, records every missed link and checks browser extraction when Node is installed. No calls to cloud providers or publication of the PDF are needed.
