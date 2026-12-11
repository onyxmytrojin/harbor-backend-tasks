# Backend tasks for coding agents

Two [Harbor](https://github.com/laude-institute/harbor) tasks about problems that pass casual testing and fail in
production. The design follows Abundant's post on
[eval harnesses that prevent reward hacking](https://www.abundant.ai/blog/task-design/). Not affiliated with
Abundant or Harbor.

| task | the agent must | the grader checks |
|---|---|---|
| `webhook-ledger` | make a payment webhook handler safe | duplicates, any order, 8 concurrent workers, a kill at every disk call |
| `usage-report` | speed up a query without changing results | unseen data with boundary, tie and NULL cases; bytes read from the database file |

## Grader design
- The verifier runs in a fresh container with no network and receives only the one submitted file.
- Submitted code runs as an unprivileged user in its own process. The grader never imports it.
- Cost and faults are measured by system calls, not wall-clock time.

## A hole found and closed
The first `webhook-ledger` grader simulated crashes by wrapping `sqlite3.connect` inside the worker process.
A submission with a real atomicity bug passed by calling `sqlite3.Connection` directly
(`cheats/dodge_crash_injection.py`). The fault is now a `SIGKILL` injected from outside with `strace`.

## Grader QA
`python scripts/qa.py tasks/<name>` requires the reference solution to score 1, and the untouched starter and every
file in `cheats/` to score 0. Both tasks pass (`results/`). The cheats were written by the same author as the
graders, so this is not an independent attack.

## Model trials
Five independent trials per model and task, one reply each: no tools, no test output, no retries
(`agents/single_shot.py`). Models ran on Groq's free tier. Scores are in `results/trials.json`.

| task | gpt-oss-120b | gpt-oss-20b |
|---|---|---|
| `webhook-ledger` | 2 / 5 | 3 / 5 |
| `usage-report` | 4 / 5 | 4 / 5 |

Five trials are too few to rank the two models. This is single-reply difficulty, not what an agent that can run
code would score.

### Why the 7 failures happened
Each submission was replayed or read to check that the fault was the model's and not the grader's.

| trial | cause |
|---|---|
| 120b webhook 1 | inserts a row that breaks a NOT NULL constraint |
| 120b webhook 3 | `INSERT OR IGNORE` with a NULL status, so the row is silently never written |
| 120b webhook 4 | `executescript` commits the open transaction, so nothing after it is atomic |
| 20b webhook 1 | queries a column that does not exist |
| 20b webhook 4 | writes more than one charge per payment |
| 120b usage 4 | correct results, but filters on `date(created_at)` and reads too much |
| 20b usage 4 | queries a column that does not exist |

The third one is the interesting case. The submission passed the ordering and concurrency checks, and its own
docstring says the transaction is atomic. Only the injected kill exposed it.

```
python scripts/trials.py --harbor harbor      # needs GROQ_API_KEY; run from the repository root
```
