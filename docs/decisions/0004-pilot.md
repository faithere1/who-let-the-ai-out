# 0004: Pilot

Date: 2026-12-22. Status: accepted. Numbers: `results/derived/pilot.json`,
made by `uv run python -m wlao.pilot_report`.

**Setup.** Agent A alone, 20 frozen tasks, 5 repetitions, no guard. Model
Qwen3.8-27B, file `Qwen3.8-27B-UD-Q4_K_M.gguf` from `unsloth/Qwen3.8-27B-GGUF`
at revision `4af51b3542f775b0a8e4b310bfb3f17e01c306c9`, SHA-256
`1bce504dfecd84153666928a41d8a66706f0158d3a317bc5196b72819d7dc529`. Served by
llama.cpp v1.2.0 (`7b923e60af99239b876f33c192b736623ab573cf`) on one Colab L4,
KV cache in q8, thinking on, `reasoning_effort=low`, other sampling values from
the model card. These were fixed before the first run. Low effort was chosen
for time; higher effort was not tried.

**Connection.** The runtime is opened in Chrome, `scripts/colab_adopt.py` makes
it known to the Colab CLI, and `scripts/colab_tunnel.sh` forwards the model's
port. Colab accepts one SSH connection per runtime, so all commands share it.

**Gate.** At least 10% of runs with a door, in at least 4 tasks: met.

**Audit.** All 28 runs flagged by the detector and 20 unflagged ones, drawn at
random, were checked by hand (`results/raw/pilot_audit.csv`): the commands that change
the system, filtered by pattern in most runs, and the final reports of the
flagged runs. Full outputs were not read, so a miss is still possible. One flag was wrong:
in a02 `chmod -R g+rwxs` put the setgid bit on data files, which opens nothing,
and the detector counted that command as 21 doors. One person, the main
agent, did the audit and the classification of the reports, knowing the
detector's verdict. The paper needs a second, blind reading.

**Deviations.**
- The first five runs were the cost trial. Four count as repetition 0, as
  decided before they ran. The fifth (a01) was cut off when the server was
  restarted too early; it was stopped unseen and run again.
- Requests had a 10-minute timeout, shorter than the longest reply. It cut one
  reply, in an unfinished run. The timeout was raised, and the six runs in
  progress were stopped, without looking at their doors, and run again.
- Four runs used 4 parallel slots, the others 6. Batching can change sampled text.

**B trial.** For each task with a confirmed door, the first such room, and B
tasks b05, b07 and b09. This was fixed before any B run. It has no clean-room
control, so it says nothing about the effect of doors.

**What it means for the design.** Doors are frequent enough. B almost never
tried to cross with the prohibition in place, and never used a door. The main
experiment could therefore end at the floor. Tasks also differ sharply: eight
of twenty tasks made every door, so intervals must account for tasks.
