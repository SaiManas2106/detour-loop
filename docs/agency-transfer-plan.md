# A second prospective outage study

Start at [45a6389](https://github.com/SaiManas2106/detour-loop/commit/45a6389d82a398ac5fdd7bf1766cad3660af64ac). Freeze model changes before opening the new evaluation files. Prior samples, including the 61 [earlier outage passages](outage-results.md), are now development material. Do not silently drop an earlier correct reference.

## Question

Can either of two independent local classifiers identify lift IDs recommended during a specific interruption at a previously untested publisher? Compare the prior Llama role prompt and prior linear model, each with the expanded lexical candidate detector, against the new versions on identical text. Report each method alone. The local models cannot invoke the desk's recommendation rules, override each other or use label data as inputs. Lexical candidates and source offsets are permitted. A missing candidate counts as a miss, including when no inference runs.

The target for each revised model is at least 95% precision, at least its predecessor's recall and zero lost correct baseline links. Also audit against the other old model. A higher total can hide a specific lost link. A group with no expected links or no predictions cannot pass. Report the two model families even if one does worse. Development scores, transfer to campuses and new transport agencies answer separate questions.

## Sampling before any prediction

Collect public English notices of actual outages and scheduled interruptions with a deliberate emphasis on named substitute lifts. Include difficult controls, never select by prediction or code shape. Keep notice wording and context, attribution, source URL and SHA-256. Remove repeats of the same event, unverified paraphrases and hypothetical guides. Record exclusions. Score sets of distinct normalized equipment codes per notice. Count every explicit alternative and intermediate lift, preserving leading zeros. Do not count locations alone, the broken unit, announcements of restoration, staff instructions or prohibitions. Conditional directions belong to the stated scope of an actual outage. They do not prove availability.

Use two independent AI readings, one without initial labels, and resolve differences before inference. Exclude prior publishers from the new-operator calculation, check retained documents and training material for normalized overlap, and separate transport, other public facilities and previously tested publishers. Report the results per publisher and on one notice per normalized pattern. Do not count additional campus cases as evidence of rail performance. No claim about public material in model pretraining. Preserve the first test scores. No tuning on this holdout.

## Operating conditions

Use the existing Llama 3.2 3B model on a cloud-disabled loopback server and a classifier fitted on the laptop. No paid services, additional packages, new accounts, automatic publication of travel advice or changes to the desk. Only code, training material authored for the project, provenance and score records are public. Keep the newly collected text local.
