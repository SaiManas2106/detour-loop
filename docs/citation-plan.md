# Which editor decisions depend on this line?

Two questions about West Island use the same last ferry departure. A third asks about a passenger lift. If the ferry line is withdrawn, the editor needs to know which answers to revisit. This is a fictional rehearsal. [Original records](unfamiliar-drafts.md) · [Earlier comparison](editor-briefing.md)

## Fix the comparison before scoring

The 40 earlier and 45 follow-up questions, including the examples at Pier and Forge, are already familiar. The Forge tie motivated this rule. This is a retrospective engineering check, separate from the frozen lift reader and the unseen operator panel.

1. Reuse exactly one saved Pinecone hybrid response per question. Rankings see only the station, query and its twelve lines. Compare the first two by local BM25, Pinecone’s full-text clause, its semantic clause and the returned combined order. A clause with fewer matches gets no artificial padding. The two clause lists come from the same response, not separate requests.
2. Keep the two combined results and **every result tied with the second score** as returned. No rounding, score threshold or answer-dependent expansion. Also compare the first three combined results, local BM25 at the same per-question depth as the tie rule, and the [earlier conditional third line](second-look.md).
3. Only after selecting, count complete answers, individual required references, total lines and lines shown on unsupported questions in each batch. List every gain and loss against the combined pair. Report cases won by the simpler options. An unsupported question can still return a full ranking. No search can approve copy.
4. Test the dependency mechanism separately. Simulate an editor explicitly citing the reference lines for every supported question after inspecting the full draft. Withdraw each of the 108 lines separately with a fresh starting state. Reopen all and only the recorded dependants, reject old confirmations and suppress the withdrawn evidence, even after reopening the database. Test duplicate events, unrelated edits, failure to retrieve and restoration of identical text. A missed citation stays a risk. This simulation checks bookkeeping with known links, never retrieval accuracy or human judgment.
5. For the private run, if authorized, use only the existing search endpoint for five fixed public questions. At Pier use both West Island questions, a passenger lift question and a stroller width question. At Forge use the two-lift question. Restart the program between selection and a simulated withdrawal. Check fresh results separately against the saved rankings. No writes to Pinecone, travel advice or publication.

The experiment does not measure staff time, passenger outcomes or live operator adoption. An ordinary database can also track citations once an editor supplies them. The case for Pinecone depends on which evidence it brings forward before that step.
