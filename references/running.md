# Running, probing and reproducing

## Contents
- Before you run anything
- Baseline: build, tests, static checks
- Use it as documented
- Probe checklist
- Reproducing a suspected issue
- Checking dependencies and APIs that may not exist
- Testing the tests
- Measuring performance
- When the code cannot be run
- Record the coverage

---

## Before you run anything

You are about to execute code you have not read on someone's machine. Spend two minutes on the entry points and the scan output first, and look for these:

- **Does a run change or destroy anything?** Deleting or overwriting files, writing to a database, moving or renaming things outside the project folder.
- **Does a run reach other people or cost money?** Sending email, chat messages or webhooks; calling paid APIs; creating cloud resources; placing orders.
- **Does it pick up real credentials?** A `.env` file or key file next to the code means a plain run will act with the owner's real accounts.

If any of these is true, do not run that path for real. Use one of these, in order of preference:
1. Point it at something harmless: a temporary directory, a temporary database file, `localhost`, sample data that ships with the project.
2. Exercise the logic below the side effect: call the functions that compute the result and stop before the one that sends or writes it.
3. A dry-run option, after you have read the code and confirmed that it is really implemented. A documented dry-run flag that the code ignores is a common defect and would send for real.
4. Otherwise leave that path unrun, review it by reading, and say so.

Do not print, copy or quote secret values. Never read a `.env` file into the report.

**Work in a scratch copy by default.** Almost every run writes something into the project directory: output folders, database files, logs, and also the caches that tests and checkers leave behind (`__pycache__`, `.pytest_cache`, `.mypy_cache`, coverage files, `node_modules`). Copy the project without its dependency folders and virtual environments, run there, and say in the report that you ran a copy. If the project is too large to copy or only works with its installed environment, run in place and remove what your runs created.

**Never run a tool in a mode that edits the code**: `--fix`, `--write`, `npm audit fix`, `dotnet format` without `--verify-no-changes`, `mypy --install-types`, or a setup wizard that writes a configuration file.

**Dependencies.** Installing the project's declared dependencies is part of running it. Do it in an isolated environment (a virtual environment for Python, an install inside the scratch copy for Node), never into the user's global environment. Read the manifest before installing. AI-written manifests sometimes name packages that do not exist, and a name that does not exist today can be registered by anyone tomorrow, so a package you do not recognise gets looked up before it gets installed (see "Checking dependencies" below). If installation is impossible (no network, private packages), record the Dependencies gate as "not checked" or "fail" as appropriate and work with the parts that run without them.

**Tools.** Use the checking tools the scan reports as installed and the ones the project itself configures. Do not install additional tools on your own initiative: it changes the user's machine and takes time they did not ask you to spend. One-shot runners (`npx <tool>`, `uvx <tool>`, `pipx run <tool>`) download and execute a package too, so they count as installing. When a missing tool would have been useful, name it and its command under "Not covered" so the owner can run it.

**Clean up.** Stop every server or background process you started and remove temporary files outside the evidence folder.

**Windows console.** A Python script that prints non-ASCII text can crash on a Windows console with an encoding error. If the project is meant to run on Windows, that is a real issue. If not, set `PYTHONUTF8=1` for your runs and do not report it.

---

## Baseline: build, tests, static checks

Collect these facts before reading the code in depth. For each, record the exact command, the working directory, and the result (counts, exit code, the first error). They fill the gate table.

Prefer the commands the project documents (README, `package.json` scripts, Makefile, CI workflow) over generic ones, because whether the documented commands work is itself a fact you need.

| Language | Parses or builds | Tests | Static checks, when configured or installed |
|---|---|---|---|
| Python | The scan already parses every file and writes nothing; `python -m compileall -q .` in the scratch copy | `python -m pytest -q` or `python -m unittest discover` | `ruff check .`, `mypy .` or `pyright` |
| JavaScript / TypeScript | `node --check file.js`; `npm run build`; `npx tsc --noEmit` for TypeScript | `npm test` (read the script first) | `npx eslint .` |
| Go | `go build ./...` | `go test ./...` | `go vet ./...` |
| Rust | `cargo check` | `cargo test` | `cargo clippy` |
| Java / Kotlin | `mvn -q compile` or `gradle build` | `mvn -q test` or `gradle test` | whatever the build configures |
| C# | `dotnet build` | `dotnet test` | analyzers run with the build |
| Shell | `bash -n script.sh` | - | `shellcheck script.sh` |

Where the table says `python`, use `python3` on systems that have no `python` command (common on macOS and Linux), or the interpreter in the project's virtual environment.

Notes on tests:
- Run Python tests with warnings visible (`python -W default -m pytest`). Deprecation warnings point at outdated API use, which is common in AI-written code.
- Record totals: passed, failed, errored, skipped, and how long it took. A skipped test is not a passed test, and "no tests collected" is not a pass.
- Warnings and errors in the test output can be findings in their own right.
- A run of the whole test suite gives you a baseline. It does not prove or disprove any single issue; for that you need a targeted reproduction.

**Reading what the tools say.** Tool results fall into three kinds, and only the first can go into the report as they are:

- **Facts**: the code does not compile or parse; a test fails; a declared version matches a published vulnerability; a measured time, size or count. State them with the command.
- **Leads**: linter and bug-finder warnings, unused code and dependencies, duplicated blocks, strings that look like secrets. Give the count per kind in one line, pick out the items that point at a real defect (undefined names, wrong argument counts, unreachable code, ignored results of important calls), and verify those like any other candidate. Leave the style items as a count. Never paste a tool's list into the issue list.
- **What tools cannot see**: whether the logic is right for its purpose, whether the design fits, whether names mislead. A clean tool run says little about these. In one study three widely used bug finders together caught under 5% of a set of real bugs.

Three habits keep tool results honest:
- **Record the tool's version and which rules it ran with**: the project's own configuration, or the tool's defaults. Defaults change a lot between versions, and some linters check nothing at all without a configuration file. The project's configuration answers "does it meet its own standard", which is the question for the gate.
- **Read the output, not the exit code.** Several scanners exit with success while reporting findings, and some exit codes mean "nothing was checked".
- **Check what a dependency scanner actually scanned.** Point it at the project's manifest or lockfile; run with no arguments, some of them audit whatever environment they happen to be running in.

---

## Use it as documented

Go through the README from the top in the scratch copy, as someone who has never seen the project.

- Do the install and start steps work as written? Note each place you had to guess or deviate.
- Do each thing on your claims list. For each: what did you run, what happened, does it match the claim?
- **Look at the artefact, not the message.** Open the output file, query the table, read the response body. Programs that print "done" after producing an empty or wrong result are common.
- **Recompute something.** Pick one or two results and work them out independently, by hand or with a few lines of script that do not reuse the project's functions. Agreement between the project and itself proves nothing.
- Change each documented option or configuration key once and check that the behaviour changes. An option with no effect is a defect.
- Compare the `--help` output and the documented commands with what the code actually parses.

---

## Probe checklist

Pick what fits the kind of project. The aim is to find wrong results, crashes and silent failures.

**Input**
- Empty input, a missing file, a missing field, null values
- Boundary values: 0, 1, a negative number, the largest allowed, one past the limit, the first and last page
- Wrong type, bad encoding, non-ASCII text, very long values
- Embedded quotes, commas, newlines and separators inside fields
- Numbers written in the formats real data uses: thousands separators, decimals, currency symbols, full-width digits
- Duplicates

**State and time**
- The same action twice; a rerun after a failure halfway
- Leftover state from a previous run
- Time zones, the end of a month, midnight, daylight saving changes

**Failure**
- Network unreachable or slow; the remote service returns an error or malformed data
- Wrong or expired credentials
- A missing directory, a read-only file, a full or missing output path
- For each: is the failure reported, or does the program carry on with a default and print success?

**Access** (services with users)
- No token, a malformed token, an expired token
- A valid user asking for another user's record by its id: read, change, delete
- Input meant to break out of a query, a path or a page: a quote, `../`, a script tag

**Concurrency and size**
- Two requests at once against shared state
- Ten and a hundred times the sample data, timed

---

## Reproducing a suspected issue

A reproduction is the smallest run that shows the wrong behaviour.

- **Go below the user interface when that is simpler.** Import the module and call the function with the input that triggers the problem. For a web service, call the handler or send one request to a local instance. Use a temporary data store.
- **A run is proof only when three things hold:** the environment was set up correctly (it did not fail for an unrelated reason); the suspect code actually executed (it was not mocked or skipped); and the wrong behaviour is visible in the output next to what it should have been.
- **Print the evidence plainly.** Have the script print the input, the actual result and the expected result on adjacent lines.
- **Keep it.** Quote the command and the key output lines in the report. Save any script longer than a few lines, and long output, in the evidence folder with a name that says what it shows, such as `02-delete-other-users-note.py`. The owner can turn these into regression tests.
- **If the reproduction does not show the problem, believe the run.** Either you misread the code (drop the candidate), or the trigger is different from what you thought (trace again), or it needs conditions you cannot create (move it to "Needs confirmation"). Do not keep an issue alive on the strength of how the code looks.
- Security issues are reproduced the same way, against a local instance with made-up data: send the request that should be refused and show that it was accepted.

---

## Checking dependencies and APIs that may not exist

AI-written code invents package names, versions, functions, parameters, configuration keys and command-line flags that look plausible.

- **Packages and versions.** For any dependency you do not recognise, look it up before installing: `python -m pip index versions <name>` or the registry page for Python; `npm view <name> version time.created` for Node. A package that does not exist, or that was first published very recently with few releases under a name that reads like two real names glued together, should not be installed. Report it.
- **Declared versus used.** The scan lists packages imported but not declared and declared but never imported. Check each by hand; distribution and import names often differ.
- **Functions and parameters.** Running the path that calls them is the cheapest check: a missing attribute or a wrong argument fails immediately. Watch for the failure being caught by a broad error handler and turned into a default, which hides it. For calls on rarely used branches, check the library's own documentation or inspect the installed module.
- **Flags and configuration keys.** Compare with `--help` output and with what the code reads. Remove or change the key and see whether anything changes.
- **Known vulnerabilities.** If a scanner is installed (`pip-audit`, `npm audit`, `osv-scanner`), run it and record the count. A reported vulnerability is an issue only if the project uses the affected part of the package; otherwise note it in one line.

---

## Testing the tests

Passing tests show that the tests pass. To learn whether they would catch a defect:

1. Read the assertions. Does each test compare a result or a state with an expected value? Assertions such as "is not none", "is a list", "status is one of two codes" or "the mock was called" accept almost any behaviour.
2. In the scratch copy, break the code under test on purpose: flip a comparison, return a constant, remove a check. Run the tests again. If they stay green, they do not cover that behaviour. Record what you changed and the result, then restore it.
3. Check whether each defect you confirmed has a test anywhere near it. Tests concentrated on the easy paths are the usual pattern.

Two or three well-chosen breaks are enough to characterise a small suite.

---

## Measuring performance

Measure only when the purpose makes speed or memory matter.

- Use sizes the project will really meet, and one size ten times larger to see the trend.
- Time the operation and state the size, the machine and the figure. For database code, count the queries.
- Report "slow" only with a number and the size it was measured at. Without a measurement, describe the pattern you saw in the code and put it under "Needs confirmation".

---

## When the code cannot be run

No runtime, missing services or credentials, dependencies that will not install, or a platform you do not have.

- Run whatever part does run: a parse check, the pure functions, the tests that need no external service.
- Review the rest by reading. Every conclusion from that part has the source "code reading".
- In the info box write "not run" or "partly run", why, and the commands you would have run.
- Gates you could not check are "not checked", never "pass".

---

## Record the coverage

The info box of the report needs these, so note them as you go:
- Environment: operating system, runtime versions
- What you ran: the baseline commands and their results, the claims you exercised, the probes you tried
- What you read: files read fully, files skimmed, files and directories not opened
- What you could not do, and why
