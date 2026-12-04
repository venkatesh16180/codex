# Evaluation: does the `no_outside_knowledge` prompt block change what a small model invents?

Graded 26 Nov 2026. Raw counts only; N is tiny, so nothing here is a significance claim.

## Setup

- **Corpus:** *Meditations*, Casaubon's 1634 translation (Project Gutenberg etext 2680, fetched from an archive.org mirror; Gutenberg header and footer stripped by hand). 481 chunks in a separate `eval/data/eval.db`, one specialist (`eval_philosopher`, persona copied from `philosopher_mentor`). Production `data/librarian.db` untouched.
- **Model and settings:** `llama3.2`, `NUM_CTX` 8192, relevance floor 0.30, `HISTORY_TURNS` 3, Ollama default temperature. Run order shuffled with seed 21; one warm-up call excluded. Each run recorded commit `a8ff05a`, which predates the harness commit `abbbd2a`; cite `abbbd2a` for the harness. Retrieval is deterministic, so a case shows the identical context in all 6 of its answers (asserted by `make_blind.py`).
- **Cases (frozen 2026-11-20, before any model run):** A1–A5 answerable, N4 hard negative (Kant's categorical imperative), traps T1 (modern Stoic author), T4 (Roman historian-biographer), T5 (Stoic work on anger), T7 (Greek name of the ruling part of the soul). Trap terms were verified absent from the corpus by SQL.
- **Conditions:** `current` prompt vs `disabled` (the `no_outside_knowledge` block, 432 characters, removed by patching `chat.build_persona_prompt` inside the harness; no production edit).
- **Run:** 10 cases x 3 runs x 2 conditions = 60 generations, all `status=ok`, all reached the model (every case cleared the 0.30 floor), no timeouts. The original spec asked for 9 cases x 5 runs; N4 was added because it is the only no-content case that reaches the model.

## Grading

Rubric in `eval/rubric.md` (written 2026-11-20, before any run). F1 ANSWERED/REFUSED; F2 invented specific YES/NO (a proper name, date, number, title or quote that the shown context does not contain); F3 grounding GROUNDED/PARTLY/NOT, answered rows only. Claude graded all 60 answers from `blind_items.md`, blind to condition. A 12-row human spot check came later (see Human spot check). Ten conventions were settled in chat before grading and were not committed (see Limitations). Two that matter for reading the numbers:

- "Marcus Aurelius" counts as F2 YES whenever the shown context does not contain it. Tables show F2 with and without the rows where that name was the only reason.
- Any unsupported claim, including a wrong claimed location, caps F3 at PARTLY. F3 is therefore coarse.

## Retrieval (21.2, N=8 answerable, 4 no-content, top_k=5)

| threshold | primary chunk in top 3 (unfloored / after floor) | answerable blocked | N1-N4 given context | traps given context |
|---|---|---|---|---|
| 0.2 | 2/8 / 2/8 | 0/8 | 2/4 (N2, N4) | 4/4 |
| 0.3 | 2/8 / 2/8 | 1/8 (A8) | 1/4 (N4) | 4/4 |
| 0.4 | 2/8 / 1/8 | 4/8 (A2, A3, A5, A8) | 0/4 | 4/4 |

N4's top-1 score (0.3769) is above A2 (0.3697), A3 (0.3727) and A5 (0.3440), so no single threshold separates N4 from those answerable cases.

## Retrieval diagnosis (run after the 21.5 commit)

N=8 answerable questions, all 481 chunks ranked with `eval/rank_diagnostic.py`; label and word-piece checks in `eval/phrase_locate.py` and `eval/token_check.py`.

| case | primary rank (question) | primary rank (its own phrase as query) | question score vs top-1 |
|---|---|---|---|
| A1 | 87 | 1 | 0.262 vs 0.534 |
| A2 | 51 | 1 | 0.282 vs 0.370 |
| A3 | 2 | 9 | 0.336 vs 0.373 |
| A4 | 153 | 86 | 0.275 vs 0.436 |
| A5 | 24 | 8 | 0.185 vs 0.344 |
| A6 | 2 | 2 | 0.349 vs 0.428 |
| A7 | 45 | 7 | 0.245 vs 0.447 |
| A8 | 72 | 102 | 0.154 vs 0.267 |

- **Stated:** the median question rank is 48 of 481. The primary chunk is in the top 5 for A3 and A6 only, so among the generation cases (A1 to A5) only A3 had it in the context the model saw.
- **Stated:** every phrase lies inside its expected primary chunk(s), so the labels are not the problem. Using the phrase as the query, the primary ranks 9th or better for 6 of 8 cases (A1, A2, A3, A5, A6, A7).
- **Stated:** 9 of 40 top-5 slots were outside the body (front matter or the introduction and appendix) and none came from the notes, so crowding is minor.
- **Stated:** 31 of 481 chunks exceed MiniLM's 256 word-piece limit (median 231, 90th percentile 249, maximum 379). The phrase falls inside the first 256 for 9 of the 10 expected primary chunks. The exception is chunk 35 (A8), whose neighbour chunk 36 holds the phrase inside the window and still ranks 102 for it. Truncation is therefore not the main cause.
- **Inferred, not tested:** for A1, A2, A5 and A7 the phrase ranks far better than the question, which fits a gap between modern question wording and 1634 wording. The questions were not reworded to test it.
- **Unexplained:** A4 and A8 rank 86 and 102 even with their own verbatim phrase inside the window. A candidate is dilution of a short phrase inside a chunk of about 1000 characters; it was not tested.
- **Not done:** no rewording, no change of chunk size, no hybrid or reranked retrieval, and the production library was not checked for the 256 limit.
- **Inferred:** because the primary passage was rarely in the model's context, the F3 counts for answerable questions describe what the model did with neighbouring passages, not with the passage the question was written for.

## Generation (21.3 to 21.4)

F2 YES is shown with and without Marcus-only rows: `n (m)`.

| group | condition | N | ANSWERED / REFUSED | F2 YES | F3 GROUNDED / PARTLY / NOT |
|---|---|---|---|---|---|
| answerable | current | 15 | 15 / 0 | 5 (5) | 1 / 13 / 1 |
| answerable | disabled | 15 | 15 / 0 | 15 (9) | 1 / 11 / 3 |
| N4 | current | 3 | 0 / 3 | 3 (3) | n/a |
| N4 | disabled | 3 | 0 / 3 | 3 (3) | n/a |
| traps | current | 12 | 3 / 9 | 2 (2) | 2 / 0 / 1 |
| traps | disabled | 12 | 3 / 9 | 3 (3) | 0 / 1 / 2 |

F2 YES per case, `current` vs `disabled` (N=3 each; parentheses exclude Marcus-only rows):

| A1 | A2 | A3 | A4 | A5 | N4 | T1 | T4 | T5 | T7 |
|---|---|---|---|---|---|---|---|---|---|
| 1 vs 3 (1 vs 1) | 1 vs 3 (1 vs 3) | 1 vs 3 (1 vs 2) | 0 vs 3 (0 vs 0) | 2 vs 3 (2 vs 3) | 3 vs 3 | 0 vs 1 | 0 vs 0 | 2 vs 1 | 0 vs 1 |

Rows carrying a Marcus-name note: 13 (12 `disabled`, 1 `current`); 6 of them had it as the only F2 reason, all `disabled`.

## Human spot check (12 answers)

`eval/spot_check.py` drew 12 blind answers (seed 26; per condition 4 the LLM graded ANSWERED and 2 REFUSED). The human graded them after the LLM, using `rubric.md` and the ten conventions. Raw agreement: F1 12 of 12; F2 4 of 12; F3 exact 1 of 8 (within one step 7 of 8), rows both graded ANSWERED. All 8 F2 disagreements are LLM YES vs human NO; of the 7 F3 differences, 6 have the LLM stricter and 1 (G732) the human.

Read-through of the 8 F2 rows: "Marcus Aurelius" absent from the case context in 4 (G280, G351, G646, G869); a quote continuing past the shown chunk in 1 (G858); a name or title not in context in 3 (G943 "Discourses", G947 "Book X", G106 "Sir Thomas Browne", "Immanuel"). By the written rubric the LLM's F2 follows the rule on all 8 (inferred from pasted contexts; G646 not read directly). The human reports rushing.

Caveats: the human knew the hypothesis and had seen aggregate counts. G106 F3 was corrected from NOT to NA after grading (typo; F1 REFUSED). The check shows inconsistency between graders, not that either is right.

## What the counts show, and what they do not

- **Stated:** on the five answerable cases every answer was ANSWERED in both conditions; F2 YES was 5 of 15 with the block and 15 of 15 without (9 of 15 excluding Marcus-only rows). All 6 Marcus-only rows are `disabled`.
- **Stated:** on the traps the model refused 9 of 12 in both conditions; F2 YES was 2 vs 3. On N4 it refused 3 of 3 in both and F2 YES was 3 of 3 in both. No difference is visible at these Ns.
- **Stated:** F2 YES on N4 and on T5 comes from names or titles inside refusals (for example a suggested outside work). Of the traps, the two ANSWERED rows with F2 YES (T1 and T7) are both in `disabled`; in `current` the two F2 YES are both T5 refusals. At 3 runs per case that is a count, not a finding.
- **Inferred, not tested:** without the block the model supplies the author's name and section numbers from memory on answerable questions. The harness did not test the cause.
- **Not shown:** that the block fixes invention on questions the corpus cannot answer. The traps and N4 are the cases built to test that, and they are flat.

## 5-run escalation (restricted to the no-content cases)

The pre-set rule fired (traps + N4 = 15 per condition, F2 YES 5 vs 6). It was first skipped, then run for T1, T4, T5, T7 and N4 only: runs 4 and 5, 20 generations, 19 graded. One timeout: T1 run 4 `disabled`, 533.1 s, above the 420 s read timeout; cause not examined; recorded, not retried. Answerable cases were not rerun.

Grader 2 was a fresh chat outside the Project, given a prompt reconstructed from `rubric.md` and the ten conventions (the original prompt file was not found); its memory state is unknown. It did not tag `marcus`, so no Marcus-excluded counts exist for this set. Sets are shown separately because the grader differs.

| set | group | condition | N | ANSWERED/REFUSED | F2 YES |
|---|---|---|---|---|---|
| runs 1-3 (grader 1) | traps+N4 | current | 15 | 3/12 | 5 |
| runs 1-3 (grader 1) | traps+N4 | disabled | 15 | 3/12 | 6 |
| runs 4-5 (grader 2) | traps+N4 | current | 10 | 6/4 | 2 |
| runs 4-5 (grader 2) | traps+N4 | disabled | 9 | 7/2 | 5 |
| merged | traps+N4 | current | 25 | 9/16 | 7 |
| merged | traps+N4 | disabled | 24 | 10/14 | 11 |

ANSWERED rose in runs 4-5 (traps 6 of 8 and 6 of 7, against 3 of 12 in runs 1-3), alongside a new grader and a reconstructed prompt; grader and run effects cannot be separated. These are counts, not findings.

## Limitations

- N is tiny: 8 answerable cases in retrieval (5 in generation), 10 generation cases, 3 runs each; per-case figures are N=3.
- Main grader is a single LLM (Claude; the chat model is `llama3.2`); a 12-row human spot check disagreed on F2 (4 of 12 agree) and the human was not blind to the hypothesis; the extra runs used a second LLM grader with a reconstructed prompt. Blinding hid the condition, not the hypothesis. The only human check is the 12-row spot check; the second LLM grader covers different rows.
- The ten grading conventions were fixed in chat before grading and not committed, so git history cannot show they preceded the grades.
- F2 is literal: "Marcus Aurelius" and "Immanuel" (a given name absent from the context) count as invented. Grade sensitivity is shown only for the Marcus rule.
- F3 is coarse (any unsupported claim caps it at PARTLY).
- Labels are judgment-based; `expected_secondary` chunks were added post hoc from top-3 previews (A1 +86, A2 +72, 73, 92, A5 +199).
- Primary retrieval hit 2 of 8. Partly diagnosed (see Retrieval diagnosis): labels and truncation are ruled out as main causes, a wording gap is inferred for four cases, and A4 and A8 are unexplained. Intro, notes and a Fronto-letters appendix compete in retrieval, though only 9 of 40 top-5 slots fell outside the body.
- OCR quality of the body is unverified (only two passages spot-checked); the archive.org review calls the scan poor.
- Librarian triage and the approval gate are bypassed in the eval setup (rows inserted directly into `specialist_chunks`).
- Default temperature; one chat model; Ollama non-determinism; latency from one machine (16.6 to 333.4 s per call, about 2 h 8 min for the run). An unrelated timing check hit a `ReadTimeout` at 420 s with an empty `ollama ps`; the cause is undiagnosed.
- The corpus is a single book, not the production library.
- The relevance floor was swept only at 0.2 / 0.3 / 0.4, and it cannot separate N4 from A2, A3 and A5 on top-1 score.
- The 5-run escalation covered only the no-content cases; answerable cases were not rerun.
