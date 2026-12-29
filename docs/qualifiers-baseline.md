# Initial software results

The [locked templates](qualifiers-plan.md) preceded the measurement. Run `python -B tools/qualifier_check.py`. The initial result uses the unchanged `predict_before_qualifiers` reader. The invented set contains 30 patterns with eight ID assignments per pattern.

* Correct recommendations 72/112. No extras.
* Confirmed warnings for a proposed affected ID 16/128. Eight spurious restrictions from one hypothetical pattern.
* Conditional instructions held with evidence 0/64. Zero extra holds with evidence.
* Explicit availability descriptions identified separately 0/16.

On the [earlier four-source set](windows.md), the old reader retained the two conditional choices but missed the condition and all five affected IDs across three passages. The garage alternative was stated as available, without an instruction to use it. It is measured in the availability column here. Its original label and original evaluation remain in the prior report.

Each proposed ID in the warning test is passed through the desk comparison, which must both require a hold and name that specific ID as affected. A manual referral alone gets no warning credit.
