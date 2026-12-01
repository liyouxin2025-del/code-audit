# Scoring standard

Scoring has two layers. The gate layer holds facts collected by running things and gets a judgment with no score. The quality layer is scored 1 to 5.

## Contents
- Gate layer: runs, tests, static checks, dependencies, secrets
- Shared levels for the quality layer
- Quality dimensions: correctness, security, robustness, maintainability, tests, performance, documentation and operability
- Evidence level
- Severity of issues

---

## Gate layer

Give each item one of four results:

| Result | Meaning |
|---|---|
| Pass | No problem found |
| Works with a workaround | There is a problem, but a user can get past it with a step the project does not document |
| Fail | There is a problem that blocks normal use, or that a user cannot get past |
| Not checked | Could not be checked (for example, the code could not be run, or there was no network). Say why |

A gate result needs "what was run, in what environment, and what came out" beside it. A bare conclusion is not enough. Record the runtime version and the operating system once in the info box.

For a prototype or personal script, check the gates as usual and record the results truthfully, but they do not constrain the verdict.

### Runs
Check: does it install or build from its own instructions in a clean copy; does it start; does the main documented path complete; does it end with a normal exit code, with no crash, hang or traceback in normal use.

- **Fail**: does not install, build or start; the main path crashes, hangs or cannot be completed.
- **Works with a workaround**: runs only after a step the documentation does not mention (an undeclared dependency, an environment variable, a directory created by hand, a particular runtime version).
- **Pass**: installs and runs as documented and the main path completes.

A crash that only appears with unusual input does not fail this gate. List it as an issue.

### Tests
Check: are there tests; do they run with the documented command; how many passed, failed, errored and were skipped; do they print warnings.

- **Fail**: tests fail or error, or the documented test command does not work.
- **Works with a workaround**: they pass only after undocumented setup, or only on a second run.
- **Pass**: the suite runs as documented and everything passes.
- If there are no tests at all, write "none" as the result. That is not a failure of this gate. Its weight is judged in the Tests dimension: an issue for relied-on code, not applicable for a prototype.

A pass here says nothing about whether the tests are any good. That is scored in the Tests dimension.

### Static checks
Check: does every source file parse or compile; do imports resolve; does the type checker report errors, if the project configures one; does the project's linter report errors (errors, not style warnings).

- **Fail**: syntax errors, unresolved imports, undefined names or type errors in code that ships.
- **Works with a workaround**: errors only in files that do not ship (old scripts, examples), or the configured tool needs its configuration repaired before it runs.
- **Pass**: clean, or style-level warnings only. Give the count in one line and do not list them.

The minimum is a parse or compile check with the language's own runtime (see `running.md`). Use a linter or type checker when the project configures one or it is already installed. Do not install tools to fill this row; write "not checked beyond a parse check" and name the command the owner could run.

### Dependencies
Check: are third-party packages declared in a manifest; does every declared package and pinned version exist in the registry; does a clean install work; does the code import only what is declared; does a vulnerability scanner report anything, if one is available.

- **Fail**: a declared package or version does not exist or cannot be installed; the code imports something undeclared, so a clean install does not run; a known vulnerability that the project's use of the package actually reaches.
- **Works with a workaround**: runs after adding undeclared packages by hand, or only with versions the manifest does not pin.
- **Pass**: a clean install from the manifest runs the project.
- Write "not applicable" for code that uses only the standard library, and "not checked" when there was no network.

A declared package that is never imported is a minor issue, not a gate failure.

### Secrets
Check: live-looking credentials in source, configuration, examples, tests, notebook outputs or git history; secret files (`.env`, keys) tracked by git or not ignored; secrets printed to the console or logs; secrets shipped to the browser.

- **Fail**: a real-looking credential in the code or the git history; a secrets file tracked by git; a secret sent to the client side.
- **Works with a workaround**: secret files that are untracked but also not ignored (one `git add .` from being committed), or secrets echoed to logs.
- **Pass**: secrets come from the environment or from ignored files, and none were found where you searched.

Say what was searched (working tree only, or history too). Never copy a secret into the report: give the `file:line` and the kind of secret. If a real credential was committed, the fix includes revoking it, because deleting the line leaves it in the history.

---

## Shared levels for the quality layer

Every quality dimension uses these levels. Each dimension then has its own, more specific wording.

| Score | Name | Meaning |
|---|---|---|
| 5 | Excellent | You tried hard to find a problem in this dimension and could not. Rare; do not give it lightly. |
| 4 | Good | Done well, with small flaws that do not affect use. |
| 3 | Acceptable | Works, with no serious problem and nothing notable. Most dimensions of most projects belong here. |
| 2 | Flawed | Clear problems that will bite in realistic use. |
| 1 | Does not work | The dimension was basically not achieved and undermines the whole project. |

3 means "acceptable", not "bad". Do not crowd the scores into 4 and 5: if every dimension is a 4, the scores no longer show what to fix first. Whole numbers only.

A dimension that does not apply is recorded as "not applicable", and one you did not check as "not checked". Neither gets a score.

Only confirmed issues move a score. Items under "Needs confirmation" do not lower it; mark the evidence level "partial".

A score follows the most serious confirmed issue in the dimension, not the number of issues. One open critical issue means the dimension is at most 2, however clean the rest is. Major issues with nothing critical mean at most 3. A dimension with only minor issues can still be a 4. Counting misleads in both directions: twenty remarks about style do not make code worse than one bug that loses data.

---

## Quality dimensions

### Correctness
The question: does it do what it is for, at the edges as well as in the middle?

Check: does each item on the claims list hold when you exercise it; do results match an independent calculation; edge cases (empty, one item, boundary values, duplicates, negative numbers, non-ASCII text, time zones, units, rounding of money); state across repeated runs; whether error paths end in the right outcome.

- 5: every claim you checked holds, edge cases are handled on purpose, and your probing found nothing.
- 4: the main behaviour is right; small deviations at the edges that do not affect normal use.
- 3: right for typical input; some edge cases are wrong or undefined, none of them silently.
- 2: wrong results or missing behaviour in realistic use, or a claimed feature that is absent.
- 1: the core function does not work or does not exist.

### Security
The question: in the way this code is deployed, can someone make it do what they should not be able to?

Check, in proportion to exposure: outside input reaching SQL, a shell, a file path, HTML, a template or a deserialiser; authentication (tokens, sessions, expiry, password storage); authorisation and ownership on every operation, not only on listing; where secrets live; what responses, errors and logs give away; server-side requests to user-supplied addresses; cross-site request forgery and cross-origin settings; trust placed in the client; debug modes left on.

Record "not applicable" for code with no outside input and no shared data, such as a local script fed only by its owner.

- 5: boundaries are validated consistently, access is enforced on every operation, and the standard attacks for this kind of application all failed when you tried them.
- 4: no exploitable weakness found; small hardening gaps.
- 3: no direct hole found, but protection is uneven or depends on callers behaving.
- 2: an exploitable weakness that needs a precondition (a logged-in user, the local network) or exposes limited data.
- 1: a hole that any user or an anonymous visitor can reach: reading, changing or deleting other people's data, running commands, or getting past login.

### Robustness
The question: what happens when something goes wrong?

Check: are errors surfaced or swallowed; do fallbacks and default values hide failures; do external calls have timeouts and check what came back; what a failure halfway leaves behind (half-written files, half-processed batches) and whether a rerun is safe; are files, connections and locks released; is outside input validated where it enters, with a clear message; is there enough logging to work out what happened.

- 5: failures are detected, reported clearly, and leave the state consistent; you injected faults and each was handled sensibly.
- 4: failures are reported; small gaps such as a missing timeout or an unclear message.
- 3: the normal path is solid; failures mostly end in a traceback or a generic error, but nothing is silently wrong.
- 2: failures are swallowed or replaced by defaults, so the output looks fine when it is not; or a failure leaves data half-written.
- 1: any hiccup corrupts the state or produces plausible wrong output with no sign.

### Maintainability
The question: can someone, including an AI assistant next month, change this safely?

Check: can you find where a behaviour lives; duplicated logic that must be changed in several places; functions and files that do too much; dead code, leftover debug output and commented-out blocks; names and comments that mislead; consistency with the project's own conventions; hidden shared state; abstractions with a single user and options nobody sets.

Judge how well it is done, not how big it is: a clear 100-line script can score high. The usual limits on function length, nesting and complexity are conventions with little evidence behind them, so use the figures from the scan to choose what to read. A long function that reads straight down may be fine. The issue is never the figure itself; it is what the figure makes hard to change or test, with the figure as evidence.

For a prototype, record "not applicable".

- 5: easy to find things and to change them; consistent; nothing superfluous.
- 4: clear overall, with a few rough spots.
- 3: workable with some effort; some duplication or oversized functions; no traps.
- 2: changes are risky: logic duplicated across places, misleading names or comments, tangled state, or large stretches nobody can tell are live.
- 1: cannot be changed without breaking something.

### Tests
The question: if the code broke, would the tests notice?

Check: are the paths that matter tested; do assertions compare results or state, or only check that something is "not none", "a list" or "was called"; do tests exercise the real code or only mocks; are error paths and edge cases covered; are tests skipped; do tests share state or depend on order. The direct check: break the code on purpose in a scratch copy and see whether a test turns red (see `running.md`).

For a prototype, record "not applicable".

- 5: breaking any important behaviour turns a test red; edges and error paths are covered; the suite is fast and repeatable.
- 4: the main behaviours are properly asserted; gaps at the edges.
- 3: tests check real results on the main path; important paths are untested.
- 2: the tests pass and prove little: weak assertions, mocks only, or nothing on the paths where the defects are.
- 1: relied-on code with no tests, or tests that cannot fail.

### Performance
The question: is it fast and frugal enough for how it is used?

Check only where the purpose makes it matter: work that grows faster than the data (nested scans, a query or request per item, file access inside loops); loading everything into memory; blocking calls on a request path; lists with no paging; the same work repeated with no reuse.

A score here needs a measurement at a realistic size (see `running.md`). Without one, record "not checked", or "not applicable" when the sizes are small by nature.

- 5: measured, and comfortably within what its use needs.
- 4: fine at expected sizes; an inefficiency that does not matter yet.
- 3: acceptable now; will degrade noticeably at a few times the current size.
- 2: already slow or heavy in realistic use.
- 1: unusable at realistic size (timeouts, memory exhausted).

### Documentation and operability
The question: can someone else run, configure and operate it from what is written, and is what is written true?

Check: do the install and run steps work in a clean copy; does every documented feature and option exist (the claims check); are configuration and required environment listed; do error messages and logs let you diagnose a problem; are the things an operator needs written down (ports, data location, how to back up or reset).

For a prototype, record "not applicable". A false claim that leads the user to wrong conclusions is still an issue, under correctness.

- 5: a newcomer gets it running from the README alone, everything documented is true, and problems can be diagnosed from the output.
- 4: accurate and sufficient; small gaps.
- 3: enough to run it with some guessing; nothing false.
- 2: steps that do not work, or documented features and options that do not exist.
- 1: relied-on code with no usable documentation, or documentation that mostly describes things the code does not do.

---

## Evidence level

Mark one beside each gate result and score:

- **Sufficient**: you ran the behaviour this dimension concerns and read the code behind it.
- **Partial**: you covered only part of it, or you read the code and could not run it.
- **Insufficient**: too little evidence. Give no score and record "not checked".

---

## Severity of issues

Set the level by what happens in the way this code is actually used.

| Level | Meaning | Examples |
|---|---|---|
| Critical | The code cannot be relied on until this is fixed | Wrong results someone will act on; lost or corrupted data; data or access exposed to the wrong person; a crash on the main path; a claimed core feature that is a placeholder |
| Major | A real defect or risk that will bite in realistic use, with limited reach or a workaround; or a structural problem that makes the next change dangerous | A failure hidden behind a default value on a secondary path; a documented option that has no effect; tests that cannot fail on the paths that matter; duplicated logic already out of sync |
| Minor | Polish | An unused dependency; leftover debug output with nothing sensitive in it; an unclear error message |

The same defect can sit at different levels in different projects. String-built SQL is critical in a service on the internet and may not be an issue at all in a local script whose only input comes from its owner. Say which conditions the issue needs (a logged-in user, a particular input, a second run) so the reader can see why it has the level it has.

Reviewers tend to see every finding as serious. Before leaving an issue at "critical", check it against the definition above. If most of the list is critical, the levels are not helping the reader choose what to fix first.
