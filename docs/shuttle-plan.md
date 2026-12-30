# What belongs in an editor’s review?

## Can station names become false lift numbers?

Keep the [reader freeze](numbered-validation.md) and [sampling rules](operator-holdout.md). The [two labels](../data/relations/charlotte-labels.json) are AI-assisted, locked before prediction. Use the complete English alert body, starting at the first sentence about both elevators and ending with the customer service telephone number. Collapse whitespace and decode HTML entities. Do not feed article titles, URLs, image tags or review notes to the reader.

The Charlotte Area Transit System published [Tyvola](https://www.charlottenc.gov/CATS/News/Service-Alert-Tyvola-Station-Elevators-Out-of-Service) on June 6, 2025 and [Sharon Road West](https://www.charlottenc.gov/CATS/News/Service-Alert-%E2%80%93-Sharon-Road-West-Elevators-Out-of-Service) on June 26. The detours name accessible stations reached by shuttle. Neither tells passengers to take a particular elevator. The second includes a road number. Both contain a telephone number. No equipment identifier is expected in either role. These cases measure false prompts only.

Check against the material at c7e3f3a. Compare hosts, aliases (including CATS, LYNX Blue Line and City of Charlotte), raw and normalized text, containment and digit-masked wording. Include the 276 Boston revisions. The two alerts pass the screen against 2,892 distinct earlier strings but share a shuttle template. Report both events and just the first in the family. Preserve both first readings even on failure. Extend the six previously eligible passages separately from the original 205-passage study. Report each operator omitted, missed links and the existing 95% test without assigning values to undefined ratios.

## How much text could a staged review expose?

Use the [previously seen 40 and 45 questions](second-look.md), including every unanswered question. This is a retrospective workload simulation on fictional drafts. The ranking is fixed. Each editor starts with two lines. Compare opening two more at a time with opening all remaining lines when a fact is missing. Run both policies on recorded Pinecone and local BM25, plus source order as a control. Show the cost of always reading the full draft.

For each ranking and question, count each distinct line exposed and each expansion. Simulate an editor who perfectly recognizes when every labeled line is present and stops then. If the draft has no answer, open all twelve. Report the initial incomplete answers, reached reference lines, total exposure and the number of expansions. Report what happens when the editor stops early or checks every line. Never use labels to choose the next line, prioritize a question or make a claim about a person's skill or speed.

For each reference link, delete that one required line from its original draft and preserve the relative order of the surviving lines. The original evidence is now incomplete. Separately test that a saved choice cannot survive a changed question or draft. These are constructed withdrawals, not new searches, live agency data or model scores. A person may still mistake a partial answer for a complete one. Do not automatically approve any answer or change a hold.
