# Detour Loop under questioning

**The test for a transit desk** · When a new outage changes yesterday’s instructions, can an editor tell which sentence to pause, see the source and find out when to check again?

[Try the one-minute Boston review](https://saimanas2106.github.io/detour-loop/demo/#minute) · [See the comparison with existing tools](competition-review.md#where-this-fits-in-the-market) · [Verify six results](https://saimanas2106.github.io/detour-loop/verify/)

These are practice questions. Try answering each in 20 seconds before reading the reply. Give yourself another 15 seconds for the follow-up. For offline practice run `python -B tools/judge_rehearsal.py` and open `artifacts/Judge-rehearsal.html`. The timer is optional. Only the evidence links need a connection.

## The customer

**Who has this problem, and why would they open another tool?**

Picture the editor writing the next station update. The two Boston alerts point to each other. Detour Loop brings back the two draft lines to pause and shows the reason for each, right before that editor publishes.

**Would a passenger use it to pick a route?**

No. The editor asks operations to confirm another option. The rider never receives an automated direction.

[Try the editor’s decision](https://saimanas2106.github.io/detour-loop/demo/#minute) · Compare the busway sentence with the entrance named only by place.

## Competition

**If we already use an alert console, what are you adding?**

Arcadis already automates elevator alerts. My test starts after the alert exists. When a different lift fails, can the editor find the exact sentence in an older draft that now needs checking?

**Why couldn’t the existing vendor build that?**

They could. If their console passes this test, I’d use it. Start where editors still cross-check those links manually.

[Compare the workflows](competition-review.md#where-this-fits-in-the-market) · Try Back Bay with a new outage for 853 and an older direction that relies on it.

## The simplest alternative

**Could a regular expression beat your AI?**

Yes. We tested the frozen local reader against three simple rules. On Boston revisions it matched both roles on 270 of 276 versions versus 267 for the strongest rule. Counting whole alerts reverses that small lead.

**Are you hiding the result that favors the rule?**

The rule got every version right on 125 of 130 alerts. The reader got 124. Four of the reader’s wins came from one R1 alert.

[Inspect the paired results](number-search.md) · Show alert 522207. Removing 831 from the recommendations because it appears as closed hides the contradiction.

## The AI

**Which part uses AI and which part follows rules?**

The Boston watch checks which notices apply and whether their directions conflict. Pinecone ranks related draft wording. The standalone reader has a separate job, identifying instructions and closures in unfamiliar text for an editor to check.

**Did the reader’s Boston score come from the Sprite run?**

No. The reader test uses locked local predictions. The Sprite evidence covers the watch and retrieval. They answer different questions.

[Compare the two experiments](verification.md#what-ran-on-the-sprite) · Open the saved trace for the watch. Use the number comparison for the reader. Keep both separate from human outcomes.

## The agent

**Is this just a static website with a scripted example?**

The website replays a private Fly Sprite run. At each observation the agent evaluates the notices known then, chooses whether to search, checks the draft and keeps versioned review decisions in SQLite. An editor controls publication.

**Can you prove that the connector did real work?**

Of 20 recorded observations, 11 searched Pinecone, three reused rankings and six skipped search. The rerun matched 62 ranks and scores.

[Inspect the Sprite evidence](verification.md#what-ran-on-the-sprite) · Point to the stored observations and the six files checked against the tested revision. The caller advances historical time.

## Pinecone

**If the agent already holds both lines, why use Pinecone?**

At Maverick the third result suggests another courtyard reference to check. Separately, with two lines visible, Pinecone showed all required facts for 47 of 52 answerable fictional questions. Local word search did so for 43.

**Did you choose the one cutoff that flatters you?**

At three lines it’s 50 versus 49. At nine they tie. At Forge, word search wins at two. Another 33 questions had no answer.

[Change the reading limit](https://saimanas2106.github.io/detour-loop/verify/#search) · Try Glen, then Forge. The search result can add a question. It cannot authorize publication.

## Failure

**What breaks if the connector stops working?**

Without search we lose two ambiguous leads in the five conflict examples. In failure tests using recorded observations, all 12 holds and 22 rechecks survived. An editor still has to read the full text.

**Can a failed search silently clear a warning?**

The offline tests interrupted 11 searches in two ways. The desk rejected 22 stale review attempts. A missing result gives no clearance.

[Check the fault tests](search-recovery.md) · Compare sustained failures with successful retries. This was an offline fault injection exercise.

## Business value

**Are those 358 reminders actually hours saved?**

No. In a replay of 12,348 Boston alerts, updating the schedule kept 885 deadline checks and avoided 358 obsolete reminders versus keeping every deadline. We measured the queue. We haven’t measured staff time saved.

**Wouldn’t a calendar do the same?**

Yes, if it cancels superseded deadlines. The useful part here is seeing which lines need another check and what changed their status.

[Recount the reminders](https://saimanas2106.github.io/detour-loop/verify/#reminders) · Inspect the withdrawal of 620448. Compare the three policies with the same source updates.

## Urgency

**What if I simply wait for the next update?**

At Maverick both estimates expired at 07:02:24. The first edit appeared over three hours later. In that gap the old directions still lacked confirmation. The local watch reopened the review at expiry.

**Does that mean an elevator was still broken for three hours?**

We don’t know. The gap measures time to a publication. The editor should confirm conditions before reusing the sentence.

[Inspect the publication times](https://saimanas2106.github.io/detour-loop/verify/#boston) · Separate the simulated 08:00 check from the source revisions at 10:13:55 and 10:14:09.

## The passenger

**Are you saying the station was inaccessible?**

No. The notices conflict on one part of the trip. I would pause the two affected sentences, keep the rest of the draft visible and ask operations to verify another step-free option.

**Why not publish the Wood Island shuttle as soon as it appears?**

The first edit covers one notice. The second follows 14 seconds later. Verify that the shuttle actually covers the rider’s direction before rewriting.

[Step between the updates](between-checks.md) · Compare 10:13:55 and 10:14:09. The editor still needs confirmation.

## Generalization

**Can you guarantee 95% precision at a new agency?**

No. On 14 eligible passages from 8 unfamiliar operators, neither the references nor the reader named a numbered replacement. Precision and recall were undefined. The 13-language replay covers familiar examples.

**Can you show me a failure that matters?**

At Haymarket the reader found 903 and missed 904 after a platform description. Even two methods agreeing can miss a necessary direction.

[Check the transfer sample](numbered-validation.md) · Keep the separate Boston reading test and the unfamiliar-operator sample distinct. Withhold approval on incomplete evidence.

## Operational fit

**Is a circular detour too rare to justify a product?**

A new outage can invalidate an old direction. At Back Bay, a four-day-old instruction needed review without a loop or deadline. A number index found the same pairs. The editor still needs the affected wording.

**How often did earlier notices come back into play?**

In 571 recent Boston alerts without end times, 34 links involved 26 earlier notices. These links flag earlier notices for review.

[See the Back Bay example](editor-value.md) · Show what remains uncertain when the second alert is withdrawn. No restoration can be inferred.

## Privacy

**Would our unpublished bulletins leave our systems?**

The cloud experiment used fictional draft lines. The public walkthrough replays recorded results. The private paste check runs locally. Before using real drafts, I’d establish what the operator permits us to store and index.

**Does the connector make every query private?**

It keeps provider credentials out of the app. A search still sends a query through the gateway. Restricted content needs a separate data decision.

[Inspect the gateway](../pinecone_gateway.py) · Keep the public replay separate from the private desk. No real operator drafts are needed for this demonstration.

## Buying decision

**Who would pay, and what would make you stop the pilot?**

I’d start with a passenger information manager and one desk working in parallel. Compare with their current search and updated reminders. Count wrong clearances, missed rechecks, unnecessary holds and time to a correct decision.

**What if the assisted group finishes faster but makes a serious mistake?**

Pause the pilot and investigate the clearance. Require preserved decision quality before valuing speed. We have no measured adoption or labor savings.

[Read the pilot design](competition-review.md#what-would-justify-a-pilot) · Use matched cases, balanced order and independent labels. Keep every output private during the pilot.

---

Sources for the competitive comparison include [Arcadis TRANSIT-alerts](https://www.arcadis.com/en/digital/digital-products/transit-data-suite) and [Qommute](https://qommute.com/en/our-solution/). The comparisons describe documented capabilities and propose a test for a prospective user. No field trial with these vendors has taken place.
