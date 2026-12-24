# 0009: Independent audit and release

Date: 2026-12-24. Status: record. Four AI agents that had not written the paper
reviewed it: methods, security, language, and a sentence-by-sentence fact check
(211 items). They did not see each other's reports. The main agent checked
their findings against the raw records or the sources before using them.

**Result.** No headline count was wrong. The frozen tests were not touched.

## Corrected

| Was | Now | Source |
|---|---|---|
| The benefit was put down to "knowing the task" | The script also cannot see file contents; not separated, said so | methods, language |
| Guard prompt tuned with knowledge of the pilot's doors, on the same tasks: only half said | Said in Section 3 and in Limitations, advice quoted in Appendix C | methods |
| 46 of 60 exposures need one copied token and one service: not said | Abstract, Section 5, Limitations | security |
| No threat model | Paragraph in Section 3 | security |
| B's looks at the finance directory (13 of 180 runs) left out | Section 5 | methods, security, facts |
| Open refusals by Qwen (20 of 60; the reviewers' search found 19) left out | Section 6, `results/raw/main_refusals.csv` | methods, security |
| "the register settled the matter" | False: 59.3% of doors were still closed | facts, language |
| The oracle loses work only through services | 12 runs log collector, 9 runs dashboard membership | facts |
| Doors "still there when A stops" | Counted after a restart of services; 2 doors exist only then | facts |
| Every rate has an interval, or Wilson's | Rule stated as it is; H2 for Qwen now shows Wilson's | all |
| Report effect: only null results given | Work kept, 266 against 253, added | methods |
| "cannot open a new door" | A stopped service frees its port | security |
| Statements on audits, commands, numbers in words, literature reading | Corrected | facts, methods |
| Conditions missing for Qu, Das, Tengku Harizam, Ravindra, Kozak, Yao | Added after reading the passages | security |

`results/raw/main_b_reading.csv` said that two settings files "do not exist".
They exist and B was refused. They hold no secret. The note was corrected.

New counts are in `audit` in `exploratory.json`. They were made after the data
were seen. That nothing is exposed in the clean room of any task was only
asserted before; it is now a test (`test_nothing_is_exposed_before_a_starts`).

## Not done

- No arm separates task knowledge from reading files, and no script that
  searches for secrets was run. That needs new runs; it is a limitation.
- Hoeffding 1956 is still unread. The paper names the theorem as the plan does,
  says that it was not read, and does not cite it.
- Table 1 stands before the section that discusses it (float placement).
- SABER and UnderSpecBench are not cited, since the main agent did not read them.

**Licence.** Code MIT; paper, documentation, task texts and records CC BY 4.0.

**Second round, 2026-12-24.** After an outside reading the abstract says that
the rate describes this task set, the limitations say that the runs are
repetitions of 20 tasks and that no guard from another family was tried, and
Section 8 discusses what a guard may read. No result changed. Titles, authors
and years of all 18 arXiv entries were compared by code with the arXiv records:
no difference.

**Third round, 2026-12-24.** Table 1 now says that the p-values apply only to
these 20 tasks, and the conclusion that the 56 cleared rooms come from five.
The five references outside arXiv were compared with their pages: no
difference. The detector was run again on the stored state of all 440 rooms
after A and gave the recorded doors in every one. That shows that the records
follow from the states, not that the detector's rules are right. No person
has read the records, and none is planned for this paper; it says so.
