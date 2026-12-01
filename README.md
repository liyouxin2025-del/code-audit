# code-audit

English | [简体中文](README.zh-CN.md)

A Claude skill for reviewing the quality of a codebase. It reads the code, actually runs it, verifies every suspected problem before reporting it, scores the project by dimension, and writes a review report with fixes ordered by priority.

It covers quality only. Licensing, regulatory compliance and penetration testing of live systems are out of scope.

> The skill's instructions are in English. The report is written in the language you use when you ask for the review, with a fixed set of Chinese terms built in for Chinese reports.

## What it does

- Runs before it judges: installs and starts the project, runs its tests, follows the README as a new user would, then probes with hostile and edge-case input.
- Treats what the code says about itself as a claim. README features, comments and a green test suite are checked, not trusted. The report has a table of claims against what actually happened.
- Verifies every candidate issue by reproducing it or tracing it end to end. What cannot be settled is listed separately as "needs confirmation" and is not counted as an issue.
- Labels every issue with how it was established: verified by running, or code reading.
- Scores in two layers:
  - **Gate layer** (runs, tests, static checks, dependencies, secrets): pass or fail, no score.
  - **Quality layer** (correctness, security, robustness, maintainability, tests, performance, documentation and operability): 1 to 5.
- Adjusts the bar to the stage. A review of a prototype or personal script answers "does the approach work and can the results be trusted?"; a review of relied-on code answers "can this ship?"
- Requires any conclusion with a number in it to come from a measurement or a calculation.
- Does not change the code it reviews.

It works on a project folder, a single script, a module, or the changes since a commit. The bundled scan script understands Python and JavaScript/TypeScript best and gives a basic overview of other languages.

## How it differs from a pull-request reviewer

Claude Code's built-in `/code-review` looks for bugs in a diff or pull request by reading. This skill reviews a whole project or folder, runs it, and produces a report file. It needs no git repository. Use the built-in command for inline comments on a change; use this skill for "how good is this code, and what do I fix first".

## Install

**Claude Code, personal (available in all projects)**

```bash
git clone https://github.com/liyouxin2025-del/code-audit.git ~/.claude/skills/code-audit
```

**Claude Code, single project**

```bash
git clone https://github.com/liyouxin2025-del/code-audit.git .claude/skills/code-audit
```

**claude.ai**: zip everything in this repository except `evals/` and `tests/`, rename the extension to `.skill`, and upload it under Skills in Settings.

After installing, start a new session and ask Claude to review a project, or type `/code-audit`.

## Layout

| Path | Contents |
|---|---|
| `SKILL.md` | Main workflow |
| `references/rubric.md` | Gate criteria, text anchors for the 1 to 5 scale, severity levels |
| `references/running.md` | How to run, probe and reproduce safely |
| `references/checks.md` | What to look for per dimension, patterns of AI-written code, common false alarms |
| `references/project-types.md` | What to focus on for each kind of project |
| `assets/report-template.md` | Report template |
| `scripts/code_scan.py` | Project scan script (Python standard library only, read-only) |
| `evals/` | Test projects with grading criteria: three with planted defects, and one corrected project that checks the review does not invent problems. Not needed to use the skill. |
| `tests/` | Regression tests for the scan script (`python -m unittest discover -s tests`). Not needed to use the skill. |

## Design notes

The design follows a round of research into human code-review guidance, public AI review prompts, commercial AI reviewers, measured results of LLM code review, and defects typical of AI-written code. The points that shaped it most:

- Unverified AI review findings are wrong often enough that readers stop trusting the report. Findings backed by a reproduction almost never are. So nothing reaches the issue list without verification, and the source of each conclusion is labelled.
- Almost every public AI review prompt only reads code. Running it is the main thing this skill adds.
- The most common defect in AI-written code is that it does not do what was asked or what it claims. So the review starts by collecting the claims and ends by checking each one.
- Self-reported confidence scores are poorly calibrated. The skill uses evidence, not a confidence threshold, to decide what is reported.

## Known limitations

- A review that finds nothing does not prove the code has no defects. The report says what was run, what was read and what was not covered.
- Reviews of large codebases are sampled by risk, not exhaustive.
- Security is reviewed at the depth of a code review. It is not a substitute for a dedicated security assessment.
- Code that cannot be run in the reviewer's environment gets a static review, labelled as such.
- Testing covered four small projects (three in Python, one in Node.js), one run per configuration, mostly on Claude Opus 5.5. With the skill the reviews passed 33/35 and 20/20 of the grading criteria; without it, 29/35 and 5/9. On a project with no defects, the review without the skill reported the business rules the README states as defects; the review with it put them under "needs confirmation". Large projects and other languages have not been verified.
