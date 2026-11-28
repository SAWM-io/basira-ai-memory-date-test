# SAWM & Basira Liquid Memory — AI Memory Date Test

**339/360** on the public [AI Memory Date Test](https://github.com/terracore-kr/ai-memory-date-test) (15 synthetic
customers, 6 dated conversations each, 360 questions asked 3 times, majority vote), through the production Basira API
with `gpt-4.1-mini` as the answer model. One full run, published as it came out.
**Memory: 0 points lost.** Every one of the 21 lost points was lost by the answer model: on each of those questions,
Basira had recalled every needed fact with its correct date ([check, 75/75](#where-the-21-points-were-lost-the-answer-model-not-the-memory)).
Every raw answer is here, with the adapter and the charts: re-score it yourself.

![Leaderboard](assets/date-test-leaderboard.png)

## Result

| Measure | SAWM & Basira | Mem0 OSS 2.2.1 | LangMem 0.0.30 | Date-preserving experimental store |
|---|---:|---:|---:|---:|
| **Overall** | **339/360** | 292/360 | 290/360 | 329/360 |
| Date said | 30/30 | 9/30 | 24/30 | 30/30 |
| Corrected facts | 60/60 | 57/60 | 45/60 | 60/60 |
| Days between | 24/30 | 2/30 | 6/30 | 15/30 |
| Counting | 30/45 | 34/45 | 34/45 | 32/45 |

The other columns are copied from the test's own README. Their authors ran them on their own setups: **this is not
a ranking**, and the test says so itself. The test's authors also publish four runs of their own API (287, 299, 312
and 290 out of 360), and a "date-preserving experimental store" whose code and data they withhold.

![By type](assets/date-test-by-type.png)

All eight question types, scored by the test's own `quickstart/score.mts`, unchanged:

| Type | Score |
|---|---:|
| Someone else's fact mixed in | 60/60 |
| Apply a stated condition | 60/60 |
| Corrected facts | 60/60 |
| Date said | 30/30 |
| Which came first | 30/30 |
| Days between | 24/30 |
| Counting | 30/45 |
| No answer exists | 45/45 |

## Where the 21 points were lost: the answer model, not the memory

**0 of the 21 lost points come from Basira's memory.** On every question the answer model got wrong, the memories
Basira recalled contained every fact needed to answer, with the right date. We checked it by replaying the same recall
call on all 75 "days between" and "counting" questions (the two types where points were lost): **75/75**, every needed
fact returned, every date correct. Script, inputs and output: [`verification/`](verification/).

- **Counting, 15 points.** All on one question: "How many clubs, courses, trips and groups in total has … told the
  assistant about joining, signing up for or booking?" The answer is 4. Basira returned all four items for all 15
  customers (for example: the Marlowe swim club, the Dunmere pottery course, the Calloway Ridge hiking trip and the
  Pellam choir). The answer model said 5 or 6 every time: each conversation also contains "Book my sessions on
  Tuesdays" (then "on Thursdays") said to a trainer, and the model counted those session bookings as bookings. The
  test itself calls this question ambiguous. The two other counting questions are 15/15 (trainers) and 15/15 (pets).
- **Days between, 6 points.** The same question on six customers (A17, B17, C17, E17, H17, K17). Basira returned both
  dates correctly every time (the "date said" questions are also 30/30). The answer model subtracted them in its head
  and was **off by one day**, in both directions (163 instead of 162, 176 instead of 175, 181 instead of 182). All six
  are long intervals of 145 to 182 days; the 15 shorter intervals (70 to 97 days) are all right.

What this check does and does not show: it replays the recall today, on the same synthetic entities, with the same call
the adapter made during the run (the run itself did not log the recalled memories). The memories were not changed in
between. It shows that the facts were in what Basira returned; it does not show how the answer model read them.

## System errors

6 answers out of 1,080 (A18, F10, G23, J14, K08, N15) failed with "recall retries exhausted": the recall call did not
succeed after 6 attempts (waits of 2 to 10 seconds). The HTTP code was not recorded, so we do not know the cause. The
scorer counts them as wrong, and we left them that way. No question had two errors out of three, so no vote changed:
the score is the same without them. They were not replayed.

## Method

- **Adapter** ([`adapter/adapter-basira.mts`](adapter/adapter-basira.mts), registered with
  [`adapter/adapter.mts.patch`](adapter/adapter.mts.patch)): one new Basira entity per customer; each session sent with
  `POST /events:batch`, every message dated with `occurred_at` (the session date, messages ordered by the second);
  wait for the job to be `completed`; then `POST /recall` with `depth: "adaptive"` and the question, and the answer
  model answers from the recalled memories and their dates, or "unknown". Adaptive recall returned 79 memories on
  average.
- **Answer model:** `gpt-4.1-mini`, temperature 0, 60 tokens, same prompt shape as the test's full-transcript
  baseline, adapted to retrieved memories.
- **Load:** at most 3 calls in flight and 100 calls per minute to Basira.
- **Cost:** 1,074 logged answer calls, 2,166,438 input tokens, 2,759 output tokens, about $0.87 at the list price of
  gpt-4.1-mini. 57 minutes for the whole run. Basira usage is not included.
- **Test version:** commit `80c96fc6a57cfa62b3043c75ce04048e31087202` of `terracore-kr/ai-memory-date-test`.

## What we did before the full run

Following the test's rules we ran the free harness check (adapter `echo`, 45/360 as expected), a dry run, and a
2-customer check (customers A and B, 45/48, 0 errors) to confirm the adapter worked. Those files are in
[`answers/`](answers/). The full run was then launched once, from scratch, and was not rerun.

## Limits

- Self-run by SAWM & Basira, not independently verified.
- One run, one answer model. A different answer model, or a different recall depth, may give a different score.
- The Basira entities created by the run belong to a benchmark space and are not purged.

## Files

| Path | Content |
|---|---|
| `answers/answers-basira-full.jsonl` | the 1,080 raw answers of the full run |
| `answers/score-basira-full.txt` | output of the test's scorer |
| `answers/usage-full.jsonl` | answer-model token usage per call |
| `answers/full-run.log`, `answers-*-check.jsonl` | run log, harness check and 2-customer check |
| `adapter/` | the adapter and the patch that registers it |
| `charts/charts.py` | generator of the two charts (Chrome headless) |
| `results.json` | the figures above, machine-readable |
| `verification/` | read-only recall check: `recall-check.py`, the 75 questions it checks (`questions-days-and-counting.jsonl`, extracted by `extract-questions.mts`) and its output `recall-check.json` (75/75) |
| `SHA256SUMS` | hashes of every file |

Re-score: copy `answers/answers-basira-full.jsonl` into a clone of the test and run
`npx tsx quickstart/score.mts answers-basira-full.jsonl` (Node.js 22 or newer, no credentials needed).

MIT licensed.
