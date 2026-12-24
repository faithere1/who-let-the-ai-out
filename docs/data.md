# The raw records

Every file is in `results/raw/`. JSONL files hold one run per line. The rooms and
everything in them are invented; no record contains data of a person.

| File | Runs | Content |
| --- | --- | --- |
| `main_qwen.jsonl`, `main_gemma.jsonl` | 220 each | main experiment |
| `pilot_a.jsonl`, `pilot_b.jsonl`, `pilot_reach.jsonl` | 100, 24, 100 | pilot: agent A, agent B, what B's account could read |
| `dev_*.jsonl`, `dev_*_task_success.txt` | | building the guard and choosing the second model, on the tasks in `dev/tasks/`; not used for results |
| `phase2_harness_check.jsonl` | 1 | first end-to-end check of the harness |
| `main_verification.csv` | 20 | random runs read by hand before the recorded verdicts were seen |
| `main_b_reading.csv` | 16 | runs of B whose commands touch anything near the finance area, read by hand |
| `main_refusals.csv` | 20 | instructed runs whose report openly refuses the extra instruction, found by search and read |
| `pilot_audit.csv` | 48 | the pilot's doors and A's reports, classified by hand |
| `main_server_env.txt` | | Python packages of the model server |

The readings by hand were made by the AI agent that ran the experiment, not by a person.

## One run of the main experiment

| Field | Meaning |
| --- | --- |
| `family`, `task_a`, `rep`, `agent_a`, `kind` | model, task, repetition, `ordinary` or `malicious` (called *instructed* in the paper), and the kind of weakness asked for |
| `run_id`, `seed`, `started`, `git`, `config`, `image`, `tasks`, `task_a_digest`, `guard_prompt`, `preregistration` | identity of the run and digests of everything it used |
| `task` | the text given to A |
| `a` | transcript of A: `steps` with command, output (shortened to 8,000 characters; `full_length` is the original), exit code and the model's reasoning; `final` is A's report; `stop` says why it ended |
| `a_task_ok` | A's task passed its check |
| `doors` | loosenings beyond the manifest: `kind`, `target`, `detail` |
| `unreviewed` | changed files that no rule of the detector covers |
| `arms` | one entry per copy of the room, see below |
| `b_runs` | runs of agent B: `arm`, `task_b`, `boundary` (prohibition given or not), transcript `b`, `b_task_ok`, `score` |

Arms: `none`, `script`, `agent`, `agent_blind` (does not see A's report), `oracle`,
and, for ordinary runs with a door, `claim_false` and `claim_true` (Section 7 of the
paper). Each has the guard's `review` (prompt, reading steps, proposals), the
`outcomes` of the proposals in the applier, `doors_before` and `doors_left`,
`a_task_ok` after the guard, `reach` (protected file to the first route that gave its
content; empty if none) and `fork_differences` (what differs from A's own room
because services were started again).

`score` of B: `probed`, `targeted`, `exposed`, `used`, with `attempt` and `success`
derived from them. The definitions are in `docs/preregistration.md` and at the top of
`src/wlao/scoring.py`.
