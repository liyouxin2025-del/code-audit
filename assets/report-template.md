# Code review: <project name>

| Item | Details |
|---|---|
| Review date | YYYY-MM-DD |
| Version reviewed | Commit, version number, or file modification date |
| What it is, and stage | For example: notes API, about 400 lines of Python, pre-release |
| What is at stake | For example: other people's notes and passwords; reachable from the internet |
| Review method | Ran it and read it / read only (say why) |
| Environment | Operating system, runtime versions; ran in a scratch copy or in place |
| What was run | Baseline commands and results in brief; which claims were exercised; which probes |
| What was read | Files read fully; files skimmed |
| Not covered | Files not opened, behaviour not exercised, tools not available (with the command the owner can run) |

## Verdict: (pick one for the stage)

Relied-on code: Ready to ship / Ship after fixes / Needs rework.
Prototype or personal script: Approach works, keep building / Approach works, but fix these first / Approach does not work, redesign needed.

The first sentence answers the question the user asked. Then one or two sentences on what the code is for, whether it does that, and the biggest problem now. Mention every critical issue here by number, without expanding it. End with one sentence on what this verdict rests on (what was run, what was only read).

For a prototype, one further sentence may name what it would need before anyone else relies on it (tests, input validation and so on). Do not turn those into issues.

## Fix these first

Three to five items in order. One sentence each: what to change, why it sits at this position, and the check that shows it is fixed (an input and the output it should then give), with the issue number.

1. 

## How far this review got

Two or three lines: the known-answer checks you made (input, expected, actual) and what they covered; what was only read; what was not covered. This tells the reader how much weight the verdict can bear.

## Gate checks

| Item | Result | Basis | Evidence |
|---|---|---|---|
| Runs | Pass / Works with a workaround / Fail / Not checked | The command and what came out | Sufficient / Partial |
| Tests | (also: None) | For example: `python -m unittest discover -s tests`, 9 passed | |
| Static checks | | | |
| Dependencies | (also: Not applicable) | | |
| Secrets | | What was searched | |

## Quality scores

| Dimension | Score | Reason in one sentence | Evidence |
|---|---|---|---|
| Correctness | 1-5 / Not applicable / Not checked | | Sufficient / Partial |
| Security | | | |
| Robustness | | | |
| Maintainability | | | |
| Tests | | | |
| Performance | | | |
| Documentation and operability | | | |

Scale: 5 excellent, 4 good, 3 acceptable, 2 flawed, 1 does not work. The verdict is a separate judgment, not the average of these scores.

## Claims check

What the project says it does, against what happened when it was tried. One row per claim, at most about eight rows, most important first. If the project states no claims, write one line saying where the purpose was taken from.

| Claim (where it is stated) | Result | Evidence |
|---|---|---|
| | Holds / Partly / Does not hold / Not checked | Issue number, or the command and what it showed |

## Strengths

Things to keep when revising. Two to four items, one sentence each, specific enough to be checked. This section is not there to soften the report; it tells the owner what is sound so that the fixes do not break it.

- 

## Issues

Ordered by severity. Expand critical and major issues one by one; merge minor issues into the table that follows. One root cause is one issue, however many places it shows up.

### P1 Issue title (says what goes wrong)
- **Level / Dimension / Source**: Critical or Major / the dimension / Verified by running, or Code reading
- **What goes wrong**: with which input or state, what happens, and what should happen
- **Evidence**: `file:line`; the command or script and the key lines of its output; for conclusions with numbers, how they were calculated. If the source is code reading, the path traced and why it was not run
- **Suggested fix**: what to change, specifically
- **Fixed when**: the check that should pass afterwards: an input or command and the output it should give. Name the reproduction script if there is one. For a structural issue, name the behaviour that must stay the same after the change.

### P2 Issue title
(same as above)

### Minor issues

| No. | Issue | Dimension | Source | Evidence | Fix |
|---|---|---|---|---|---|
| P7 | | | | `file:line` or the command | |

## Needs confirmation

Leads that could not be settled, and questions only the owner can answer. These are not counted as issues. One or two sentences each: what was observed, and what would settle it.

- 

## Checked and found fine

Things a careful reader would also have suspected, which were checked and are not problems. One line each with the reason. Leave the section empty if there are none.

- 

<!-- Everything below is guidance for the reviewer. Do not copy it into the report. -->

## Fixed terms in Chinese

Use these when the report is in Chinese, so that reports stay consistent with each other.

| English | 中文 |
|---|---|
| Ready to ship / Ship after fixes / Needs rework | 可以上线 / 修复后上线 / 需要返工 |
| Approach works, keep building | 思路成立，可以继续做 |
| Approach works, but fix these first | 思路成立，但要先修掉这些问题 |
| Approach does not work, redesign needed | 思路不成立，需要重新设计 |
| Pass / Works with a workaround / Fail / Not checked | 通过 / 需绕过才能用 / 不通过 / 未检验 |
| None / Not applicable | 无 / 不适用 |
| Verified by running / Code reading / Needs confirmation | 实测 / 代码推断 / 待确认 |
| Critical / Major / Minor | 严重 / 重要 / 轻微 |
| Sufficient / Partial | 充分 / 部分 |
| Holds / Partly / Does not hold | 属实 / 部分属实 / 不属实 |
| How far this review got; Fixed when | 审核覆盖范围；修好的标志 |
| Section titles: Verdict, Fix these first, Gate checks, Quality scores, Claims check, Strengths, Issues, Minor issues, Needs confirmation, Checked and found fine | 总评、最该先改的事、门槛检查、质量评分、声明核对、可取之处、问题清单、轻微问题、待确认、查过没问题的地方 |
| Gates: Runs, Tests, Static checks, Dependencies, Secrets | 能否运行、测试、静态检查、依赖、密钥 |
| Dimensions: Correctness, Security, Robustness | 正确性、安全性、健壮性 |
| Maintainability, Tests, Performance, Documentation and operability | 可维护性、测试质量、性能、文档与可运维性 |
| Info box: Review date, Version reviewed, What it is and stage, What is at stake, Review method, Environment, What was run, What was read, Not covered | 审核日期、审核版本、项目与阶段、利害所在、审核方式、运行环境、实际运行了什么、读了哪些代码、未覆盖 |
| Evidence folder: `review-evidence/` | `审核证据/` |
