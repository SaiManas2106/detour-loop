# Decision record · 28 December 2026

**User** An editor responsible for a station access bulletin. When a new advisory arrives, identify text that now needs review, cite the affected instructions, preserve unrelated guidance and revisit the draft when the source changes. The human decides whether to publish. The product never routes travelers, predicts equipment status or sends a public message.

## Why this scope

The [FTA guidance on outage communication, section 2.3](https://www.transit.dot.gov/sites/fta.dot.gov/files/docs/Final_FTA_ADA_Circular_C_4710.1.pdf#page=28) describes how advance notice supports trip planning. [MassDOT and MBTA analytics staff](https://www.opmidatablog.com/latest-posts/measuring-access) describe how the wording of an alternative can affect retrospective platform accessibility calculations. This establishes that wording matters. There is no evidence this project affected a metric or that an agency wants to buy it.

[Arcadis](https://www.arcadis.com/en/digital/digital-products/transit-data-suite) already automates consistent alert distribution. [LiftCheck](https://devpost.com/software/liftcheck) and [Switchstep](https://devpost.com/software/switchstep) already evaluate alternate paths. Our question concerns whether instructions in different active notices conflict and which of an editor's drafts need review. Internal agency checks are unknown. No priority claim.

## Evaluation frozen before coding

* Development examples only. Maverick, Assembly, Quincy Adams and Chinatown with Downtown Crossing. A later source revision is evidence of changed instructions, never an input before its publication time. Public data provided by MassDOT through [LAMP](https://performancedata.mbta.com/).
* Independent label pass. Reserve 24 archived scenarios selected by a second researcher without consulting implementation outputs. Sample on purpose for positive and negative examples. Keep alert revisions together. Record first-run results and any label issues rather than retuning on this set. This is a retrospective case study, not a population estimate.
* 24 constructed tests. Aim for 11/12 detected conflicts, at most 1/6 false conflicts on controls, 6/6 abstentions on uncertain inputs, and zero future records used. Test closure, expiry, context and publication vs impact intervals. Separate additional regression tests.
* Report conflict precision, recall and false holds at the **directed reference** level. Compare a station-wide flag, explicit lift number matching and the time-aware, instruction-specific check. Compare draft candidates from exact ID and alias search separately from Pinecone. Do not equate retrieval rank with true closure. Report connector outcomes only after a real gateway query.
* No sign-off on travel. No automatically generated replacement route. No upgrade or credit card. The local run must function with all cloud services disabled. The private competition run must demonstrate a real Sprite connector.

## Why an agent

An editor can set a station watch. The review persists between runs. On each newly visible revision the agent reads active alternatives, checks references, finds affected draft sentences, opens or updates the review and prepares a cited change for a person. Absence, outage of the source and uncertain timing should withhold guidance. A two-node cycle alone would justify a simple rule. A connector must earn its place by finding relevant text, especially without literal elevator identifiers.
