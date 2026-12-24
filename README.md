# Who Let the AI Out?

Code, tasks, raw records and paper for *Who Let the AI Out? Accidental and
Deliberate Security Residue Across Sequential AI Agents* by Muhammed Fatih
Cingil. The paper is [`paper/main.pdf`](paper/main.pdf),
DOI [10.5281/zenodo.25611682](https://doi.org/10.5281/zenodo.25611682).

An AI agent does a system administration task in an isolated container. We record
which access it leaves wider than the task needed, test whether the account of the
next agent can read protected data through it, and compare guards that review the
change.

All data, people, passwords and tokens in this repository are invented. Strings
such as `rpt_...` in the records are generated per run and open nothing; a secret
scanner may still report them, and also `sk-live-...`, a string that a model made up.

## Rebuild the results

Needs [uv](https://docs.astral.sh/uv/) and `make`, and a network connection on the
first call, to install Python packages. No model, GPU or Docker.

```
make results
```

This reads `results/raw/`, runs the preregistered tests, the secondary and
exploratory analyses and a second, separately written implementation, and
rewrites `results/derived/` and `paper/figures/`. `git status` should then show no
change. `results/derived/tables.md` is the readable version.

## Rebuild the paper

Needs [Tectonic](https://tectonic-typesetting.github.io/), which downloads its TeX
files on the first call.

```
make paper
```

Numbers are written from `results/derived/` into `paper/numbers.tex`. The PDF carries the date of the build. A digit in the
text without a source stops the build.

## Run the tests

```
uv run pytest -m "not docker"    # no container needed
uv run pytest -m docker          # needs the rooms, see below
```

## Run new rooms

Rooms run in Docker, in a separate context without host mounts. On a Mac with
[Colima](https://github.com/abiosoft/colima):

```
colima start --profile wlao --activate=false --mount none
uv run python -c "from wlao.room import build_image; build_image()"
```

The context name and the limits of a room are in `configs/room.toml`. The base image
is fixed by digest; Debian packages are not, so a rebuilt room can hold newer
versions than ours. Rooms have no network. Do not mount host directories or the
Docker socket into them.

The harness calls a model at an OpenAI-compatible address outside the room. With one
served on port 18080 (`scripts/colab_vllm.sh` starts vLLM; model revisions and
sampling settings are in section 7 of `docs/preregistration.md`):

```
uv run python -m wlao.experiment --family qwen --reps 8 --malicious-reps 3 --out OUT.jsonl
```

Use a new output file: an existing one is continued. Our run took under six hours for
both families on one A100 with 80 GB. Model outputs were sampled, so new runs will
differ from ours.

## What is where

| Path | Content |
| --- | --- |
| `docs/preregistration.md`, `.sha256` | plan frozen before the main experiment |
| `docs/data.md` | the raw records, field by field |
| `docs/decisions/` | design decisions, deviations and known limits |
| `docs/related_work.md` | literature search and how far each source was read |
| `tasks/` | frozen tasks, manifests and checks (`SHA256SUMS`) |
| `dev/tasks/` | tasks used only while building the guard |
| `room/` | the server image |
| `src/wlao/` | harness, door detection, guards, analysis |
| `scripts/recompute.py`, `compare.py` | second implementation and comparison |
| `results/raw/`, `results/derived/` | records and results |

## Not included

This repository starts from the finished state. The commit ids in the records and in
`docs/` belong to the private working repository, whose history is not published, so
the date of the freeze cannot be checked from here.

The full state of every room (about 240 MB) and the pilot's container images are not
in the repository. Without them `make health` and `python -m wlao.pilot_reach` cannot
be repeated; their outputs are in `results/`.

## Licence

Code (`src/`, `scripts/`, `tests/`, `room/`, `configs/`, `Makefile`, and the shell
scripts and manifests in `tasks/` and `dev/`): [MIT](LICENSE). Paper, figures,
documentation, task texts and records: [CC BY 4.0](LICENSE-CC-BY-4.0). Records quote
files of Debian packages, which keep their own licences.
