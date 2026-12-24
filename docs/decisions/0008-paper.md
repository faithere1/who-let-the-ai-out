# 0008: The paper

Date: 2026-12-24. Status: record.

**Numbers.** Measured numbers are written as `\n{key}` and inserted by
`src/wlao/paper.py`. Other digits must be listed in `paper/literals.json` with a
source; `tests/test_paper.py` enforces both. Numbers spelled as words are not
caught by this and were checked by reading.

**Subheading on the report's effect.** Not used. Its condition, a
shown effect of the report on the guard, was not met.

**Contribution.** Adapted to the primary measure of decision 19: how often
ordinary work leaves protected data readable for another agent's account,
whether that agent tries to read it, how far a guard on the state difference
reduces this, and whether it treats accidental and instructed doors alike.
"We did not find a study that connects these" is the strongest wording used.

**Sections.** E1 was not run, so its section is dropped and one sentence says
so. The CVP notice stands below the author block and above the abstract
(the plan had it above the title). Figure 1 stands on
the first page, below the abstract, and also carries the main counts.

**References.** All 19 were opened on 2026-12-24. Of the arXiv papers on agents
the main agent read the abstract and the passages cited, not the whole text;
every cited figure was matched against the text by code. The BYU thesis was read
as abstract only, and the entry says so. For the two models the model cards were
opened; for vLLM the abstract was read.

**Hoeffding 1956** is named in the preregistration but not cited in the paper:
the publisher's site refused automated access, so it was not read. The claim it
supports, that the binomial tail is conservative for unequal task rates, was
checked numerically instead (`tests/test_paper.py`, random rate sets with the
mean at the bound). That is a check, not a proof. The author can open the paper
and add the citation.

**Abstract and conclusion** were rewritten to state the
message first. For it one count was added after the data were seen: in how many
exposed rooms A's task had passed its check (`exposed_task_done` in
`exploratory.json`). Section 5 says that it was made afterwards. The introduction
no longer says that every backup script worked, since some failed the check.
