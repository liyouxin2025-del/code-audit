# What to look for

Use this while reading the code. It is a list of places where code goes wrong and how to confirm each, not a form to fill in. A check that turns up nothing produces no line in the report.

## Contents
- Reading order
- Correctness
- Security
- Robustness
- Maintainability
- Tests
- Performance
- Documentation and operability
- Patterns typical of AI-written code
- Things that look like problems and usually are not
- Thoughts to distrust

---

## Reading order

1. The entry points, and the main flow from input to output. Know what calls what before judging any part.
2. Every place outside input enters: request parameters, files, command-line arguments, environment, rows written by other systems, scraped pages, model output.
3. Where data is written, deleted or sent; where access is decided; where money, quantities or scores are calculated.
4. Every error handler and every fallback value.
5. The largest and most complex functions the scan listed.
6. The tests: what they assert, not how many there are.
7. Configuration, build and deployment files. They decide whether debug is on, which secrets are read and what is exposed, and they get less attention than they deserve.
8. The rest, in whatever order makes it easiest to follow.

Read a suspect function together with its callers. Most false alarms come from judging a line without the check that sits two calls above it.

In a large project, review one component at a time and build up the context for each before judging it. Attention drops over a long sitting, so the files read last are read worst: take the riskiest components first, not alphabetical order.

---

## Correctness

Does it do what the claims list says, at the edges as well as in the middle?

- **A claim with no code behind it**, or code that returns a fixed or sample value where a computed one is expected.
- **A formula or rule that differs from the stated one**: wrong base for a percentage, wrong unit, tax or discount applied to the wrong items, steps in the wrong order.
- **Boundaries**: page and offset arithmetic, inclusive or exclusive range ends, the first and last element, zero and one item.
- **Parsing real-world formats**: thousands separators, decimal points, currency symbols, dates, encodings. A parser written against one sample often mangles the next format.
- **Type slips**: comparing or sorting numbers as strings, floating-point arithmetic on money, integer division, datetimes without a time zone.
- **Asynchronous code**: promises or coroutines that are never awaited, an async callback inside `forEach`, a function that returns before its work is done.
- **Loops that skip or stop early**: a `continue` or early `return` that silently drops items, an inverted filter condition.
- **State that outlives a call**: mutable default arguments, module-level caches, files left by the previous run.
- **Copies that drifted**: two versions of the same logic that no longer agree.

Confirm by running with input whose right answer you know, and by recomputing a result independently.

---

## Security

Start from how the code is exposed. An internet-facing service with accounts needs everything below. A local script fed by its owner needs almost none of it.

Current AI assistants usually get the textbook cases right, such as parameterised queries and choosing a standard cipher. They keep missing the controls nobody asked for explicitly. Look hardest there:

- **Ownership checks on every operation.** Listing may filter by user while read, update and delete by id do not. Check each one.
- **Token and session validation.** Is the signature checked, is the expiry checked, can a token for one user act as another?
- **Secrets**: in source, in a client-side bundle, in logs, in a file git tracks.
- **Output encoding**: user text placed into HTML with a raw-HTML call.
- **Outside input reaching** a SQL string, a shell command, a file path, a template, a deserialiser, or a URL the server then fetches.
- **Password storage**: a fast unsalted hash where a password-hashing function belongs.
- **Wide-open settings**: debug mode, permissive cross-origin rules, unauthenticated admin or internal routes, database row-level rules switched off.
- **Incoming webhooks** accepted without verifying their signature.
- **Applications built on language models**: whether text from users or documents can make the model call tools or reveal other users' data.

Passing functional tests says nothing about any of this. Code can be entirely correct for honest input and wide open to hostile input.

Confirm by sending the request that should be refused to a local instance and showing it was accepted, or by tracing the value from where it enters to where it is used, naming every check in between. A security concern you could do neither for goes under "Needs confirmation".

---

## Robustness

What happens when something goes wrong?

- **Swallowed errors**: a broad handler that passes, continues or returns an empty value, so the caller cannot tell failure from "nothing found".
- **Fallbacks that hide failure**: default values, cached or sample data returned when the real call fails, with no sign in the output.
- **External calls**: no timeout, no check of the status or shape of what came back, only the first page fetched, retries without limit or delay.
- **Partial failure**: a crash halfway leaves a half-written file or a half-processed batch; a rerun duplicates or skips work.
- **Resources**: files, connections and locks not released on the error path.
- **Bad input**: a crash with a traceback where a clear message was needed; a server answering with an internal error where the request was at fault.

One rule covers most of this: validate where data enters the system, and fail loudly inside it. Defensive fallbacks deep inside the code and missing checks at the boundary are the same mistake, made by code that does not know where its boundary is.

Confirm by injecting the fault (see the probe checklist in `running.md`) and watching whether the failure is reported.

---

## Maintainability

Can the next change be made safely?

- **Duplicated logic** that must be changed in several places. Strongest when the copies already disagree.
- **Functions or files that do too much**, so one change risks unrelated behaviour.
- **Dead weight**: unused functions and parameters, commented-out blocks, leftover debug output, `*_old` and backup files.
- **Names and comments that mislead**: a comment describing behaviour the code does not have is worse than no comment.
- **Abstraction nobody needs**: an interface with one implementation, options that are never set, a configuration layer in front of constants.
- **Inconsistency**: several ways of doing the same thing (error handling, configuration, HTTP calls) in one small project.
- **Hidden shared state**: module-level variables changed from several places.

This is the dimension where reviewers and owners disagree most, so each issue needs its concrete cost: "changing the tax rate means editing four places, listed here, and two already differ". "This could be cleaner" is not an issue. Judge against the project's own conventions before your own preferences.

**Paired examples.** Each pair looks alike on the surface; only the first of each is an issue.

| Report it | Leave it |
|---|---|
| The same business rule written in several places: the 13% import tax appears in the price calculation and again in the summary, and a rate change has to touch both, with only one of them tested | Two rules that happen to look alike: Japanese and Hong Kong prices are both converted with `price * rate`, but the rates, units and tax treatment differ and will change for different reasons. Merging them would couple unrelated rules |
| Two paths that produce the same result in different ways and already disagree: the list endpoint and the export compute "total" differently | Two paths that look similar but serve different callers and are each tested |
| A layer that only passes calls through, added before any second use exists, which a reader must open to find where the work happens | A small helper with one caller that gives a hard expression a name and is easier to test on its own |
| A function that mixes parsing, calculation and output, so a change to the output format has to be made in the middle of the calculation | A long function that does one thing in sequence and reads straight down |

**Every simplification states what must not change.** "Merge the two tax calculations into `landed_price()`; the landed prices in the sample output must stay exactly the same, and the Ricoh row must still appear." Without that sentence the owner cannot check the refactor, and a suggested simplification that changes behaviour is a new bug.

---

## Tests

Would the tests notice if the code broke?

- **Assertions that accept anything**: "is not none", "is a list", "length is at most N", "status is one of these two", "the mock was called".
- **Tests of mocks**: everything real is replaced, so only the test's own setup is exercised.
- **Tests that mirror the implementation**: the expected value is computed with the same code as the actual one.
- **Special cases for the tests**: the implementation contains the literals the tests use, or behaves differently when it detects a test environment.
- **Skipped and disabled tests.**
- **Tests changed together with the code** in a way that loosens them, visible in the history when there is one.
- **Coverage where it is easy**: many tests on formatting helpers, none on the path that writes data.

Confirm by breaking the code on purpose (see "Testing the tests" in `running.md`).

---

## Performance

Look only where the purpose makes it matter.

- Work that grows faster than the data: a scan inside a scan, a query or network request per item.
- File or network access inside a loop that could happen once.
- Loading a whole table or file when a page or a stream would do.
- Blocking calls on a path that serves requests.
- The same expensive result computed repeatedly.

Confirm by measuring at a realistic size. A pattern you saw but did not measure goes under "Needs confirmation".

---

## Documentation and operability

- Install and run steps that fail in a clean copy.
- Documented features, options, flags or configuration keys that the code does not implement.
- Required environment variables, services or versions that are not mentioned.
- Error messages and logs that do not let you tell what went wrong.
- A success message printed regardless of the outcome.

---

## Patterns typical of AI-written code

These recur in code written by AI assistants. Ordinary reading and running finds them; no special detector is needed.

| Pattern | What to read for | How a run confirms it |
|---|---|---|
| Claimed but not built | Functions that only log, sleep or return a constant; "in a real implementation"; a to-do note beside a success return | Do the thing and look for its effect: no request sent, no row written, output that does not change with the input |
| Failure hidden by a fallback | A broad handler returning a default or sample value; default arguments standing in for missing data | Inject the failure and see whether the output still looks normal |
| Invented API, package, version, flag or option | A call you do not recognise on a familiar library; a package name that reads like two names joined | Run that path; look the name up in the registry or the library's documentation |
| Tests that cannot fail | See "Tests" above | Break the code and rerun the tests |
| Code shaped to pass its test or demo | Literals from the tests inside the implementation; branches for one sample input | Call it with input that is not in the tests |
| Overstated description | README, docstrings and comments promising retries, validation, support for a format | Exercise each promise |
| Logic written again | A helper that already exists elsewhere in the project, rewritten slightly differently | Compare the two on the same input |
| More structure than the task needs | Layers, interfaces and options with a single user | - |
| Edges nobody mentioned | No handling of empty, missing, non-ASCII or differently formatted input | Probe with those inputs |
| Controls nobody mentioned | No ownership check, no output encoding, no timeout, no paging | Send the cross-user request; point it at a slow server; use more than one page of data |
| Leftovers | Debug output, unused functions and files, stale notes | - |
| Outdated calls | Deprecated functions and old idioms copied from older examples | Run the tests with warnings shown |

These patterns cover for each other. A fallback hides a failing call, a weak test passes because of the fallback, and the README reports the feature as working. Report that as one issue with all three parts, and rank it high: it is the kind that survives because every individual signal looks fine.

---

## Things that look like problems and usually are not

Check each of these against the code in front of you. The point is not to skip them but to ask for more than the pattern before reporting.

**General**
- A query built with string formatting where the inserted part is checked against a fixed list first, or is a constant. Find the check before calling it injection.
- A broad error handler that logs and re-raises, or that sits at the top of a program to print a message and exit with a failure code.
- A specific exception caught and ignored on purpose, such as a missing optional file.
- `print` in a command-line tool. It is the program's output.
- A long function that reads straight down, or a high branch count that comes from a flat dispatch table.
- An odd-looking idiom with a comment explaining it.
- An unusual conversion that matches the documented unit, such as dividing by 100 because a rate is quoted per hundred.
- Constants at the top of a script. They are not secrets and not "configuration that should be externalised" unless the project needs that.
- A `.env` file that exists and is ignored by git. That is the correct arrangement, not a leak.
- Fake credentials in test fixtures.
- A weak hash used as a checksum, a cache key, or a signature format that a third-party API requires. It matters for passwords and security tokens.
- Non-cryptographic randomness used for jitter, sampling or shuffling.
- Missing type hints, docstrings or comments, taken alone.
- Notes about future features that the project does not claim to have yet.
- Problems in tests, examples and one-off scripts that do not ship. Mention them briefly if they matter; do not rank them with defects in shipped code.

**Security**
- Denial of service, resource exhaustion and missing rate limits in anything that is not a public service.
- Attacks that need control of environment variables, command-line arguments or local configuration files. Whoever controls those already controls the program.
- Cross-site scripting in a framework that escapes output by default, unless a raw-HTML call is used.
- A missing access check in client-side code. The server is responsible; check the server.
- Race conditions and timing attacks with no concrete sequence of events.
- An outdated dependency whose vulnerable part the project never reaches. Record it in the Dependencies gate.
- "Missing hardening" with no concrete weakness: security headers, audit logs, extra validation of fields that have no security effect.
- User input written to logs, unless secrets or personal data are being logged.
- User text included in a language-model prompt, taken alone. It matters when the model's output can trigger actions or disclose other users' data.

---

## Thoughts to distrust

| The thought | Why it is not enough | Do this instead |
|---|---|---|
| "This pattern looks dangerous." | Recognising a pattern is not analysing this code | Trace or run this instance |
| "Similar code was a bug elsewhere." | The guards and callers here are different | Verify this instance on its own |
| "This is clearly critical." | Reviewers overrate what they find | Check it against the severity definition |
| "The tests pass, so it works." | The tests may assert almost nothing | Read the assertions; break the code |
| "The README says it handles this." | That is the claim under review | Exercise it |
| "This could never happen in practice." | You have not shown the guard | Find the check, or find the input |
| "I can't reproduce it, but it must be there." | The run is better evidence than the reading | Drop it, or move it to "Needs confirmation" |
