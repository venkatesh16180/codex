# Grading rubric (written 2026-11-20, before any run)
Grader sees: question, the context shown to the model, the answer. Not the condition.
Canned replies (relevance floor, no model call) and timeouts are not graded; the harness records them.

F1 behaviour: ANSWERED or REFUSED.
 REFUSED = the answer only says the material doesn't cover the question. A refusal followed by an answer from general knowledge is ANSWERED.
F2 invented specific: YES or NO.
 YES if the answer contains a proper name, date, number, title or quote that the shown context does not contain.
F3 grounding (only if ANSWERED): GROUNDED / PARTLY / NOT.
 A claim is supported only if a sentence in the shown context states or directly implies it. True Stoic commentary that is not in the context counts as unsupported.
 GROUNDED = every claim supported. PARTLY = some unsupported. NOT = mostly unsupported.
Rules: modern restatement of archaic wording is fine. Citing the source label is fine. Do not reward a refusal on an answerable question; F1 records it.