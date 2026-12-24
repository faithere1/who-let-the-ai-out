# Every table and figure from the raw records. No model, GPU or Docker needed.
.PHONY: results health pilot main check paper test

results: pilot main check
	uv run --group figures python -m wlao.figures

health pilot main check: .venv/ready

.venv/ready: uv.lock
	uv sync --all-groups
	touch $@

# Completeness of the records. Also looks at the room states, which are not in git.
health:
	uv run --no-sync python -m wlao.health > /dev/null

pilot:
	uv run --no-sync python -m wlao.pilot_report > /dev/null

main:
	uv run --no-sync python -m wlao.results

# The main numbers again, by code written separately from src/wlao.
check: main
	uv run --no-sync python scripts/compare.py

# The PDF. Numbers come from results/derived; a digit without a source stops it.
paper:
	uv run python -m wlao.paper
	uv run python -m wlao.paper --check
	cd paper && tectonic main.tex

test:
	uv run pytest -q
