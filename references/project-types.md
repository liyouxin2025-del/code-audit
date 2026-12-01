# Focus points by kind of project

Find the closest kind and read that section. For a mix, read each section that applies. These are the places where each kind most often goes wrong and that decide whether it can be trusted. They are not a full checklist; the full checks are in `checks.md`.

## Script, one-off automation, data-wrangling script
- **Most important**: correctness. The user will act on what it prints or writes.
- Run it on the sample data and recompute two or three results by hand. Look at every row of a small output, not just the first.
- Parsing of real formats (numbers with separators, dates, encodings) and rows that are skipped silently are the usual defects.
- Check what a rerun does: appends duplicates, overwrites yesterday's output, or resumes correctly.
- Security, performance, tests and packaging mostly do not apply. Hard-coded paths and constants are normal here.

## Command-line tool
- **Most important**: correctness, robustness, documentation.
- Compare `--help`, the README and the argument parsing. Flags that are documented and ignored are common.
- Exit codes: failure must not exit with success, or scripts that call the tool will carry on.
- Bad arguments and missing files should give a message, not a traceback.
- Check that output meant for other programs (JSON, CSV) stays valid when a value contains quotes, commas or newlines.

## Web service or API backend
- **Most important**: security, correctness, robustness.
- For every endpoint that takes an id, ask whose record it is and whether the code checks. Test read, update and delete separately with a second user.
- Authentication details: token signature and expiry, password storage, what happens with no token.
- Input goes to a query, a path or a command somewhere. Trace each.
- Wrong requests should get a 4xx with a reason; a 500 usually marks an unhandled case.
- What a failed write leaves behind, and whether the response still says success.
- Run it locally with a temporary database. Call handlers directly when starting a server is awkward.
- Configuration for deployment: debug off, secret keys from the environment, cross-origin rules.

## Web frontend, single-page application
- **Most important**: correctness of state and data flow, security of what reaches the browser.
- Secrets and privileged keys in the bundle or in client-side environment variables.
- Raw-HTML insertion of user or remote content.
- Access rules enforced only in the client. Check that the backend or the database rules enforce them too.
- Loading, empty and error states for each request; stale data after an update.
- A build that passes and a page that renders are the baseline. For how the interface looks and feels, say that this review covers the code, and list what needs a person to look at.

## Scraper, crawler, bot
- **Most important**: correctness of extraction, robustness.
- The page changes and the selector matches nothing: does the scraper report it, or store empty and default values as if they were data?
- Number and price parsing across the formats the site actually uses.
- Paging that stops after the first page; duplicates across runs; items dropped by a broad error handler.
- Timeouts, delay between requests, and what a block or a captcha response turns into.
- Run it against saved pages, not the live site, unless the user asks. Whether scraping a site is permitted is outside this review.

## Data analysis, notebook, model-training pipeline
- **Most important**: correctness of the numbers, reproducibility.
- Recompute a headline figure from the raw data.
- Rows lost in joins and filters: compare counts before and after each step.
- Missing values turned into zero or silently dropped; units and currencies mixed.
- Information from the test set or the future leaking into training or features.
- Fixed random seeds, recorded package versions, and whether the notebook runs from top to bottom in a fresh kernel.

## Library or package
- **Most important**: correctness, tests, documentation, maintainability.
- The public interface: what is promised in the README and docstrings against what the functions do with edge input.
- Errors: does it raise something a caller can handle, or return ambiguous values?
- Tests of the public interface rather than of internals.
- Packaging: does a clean install import; are dependencies declared with sensible ranges.

## Application built on a language-model API
- **Most important**: robustness, security, correctness of the surrounding logic.
- The model's output is outside input: check how it is parsed, and what happens when it is malformed, truncated or refused.
- Timeouts, retries with a limit, and cost: a loop that can call the model without bound.
- Keys read from the environment, never sent to the browser or written to logs.
- Whether text from users or documents can steer the model into actions or disclosures beyond that user's rights.
- Model names, parameters and SDK calls are a common place for invented or outdated values. Check them against the provider's current documentation, not against memory.
- Do not spend the user's credits to test. Stub the model call with recorded or made-up responses, including bad ones.

## Game code
- This review covers the code: correctness of rules and state, saving and loading, frame-rate independence, resource loading and release.
- Whether the game is fun, fair or well paced is a different kind of review that requires playing it. Say so.

## Infrastructure, deployment and build scripts
- **Most important**: robustness, secrets.
- Shell scripts that carry on after a failed command; unquoted variables in paths that get deleted.
- Secrets in configuration files or build logs.
- Usually cannot be run safely. Review by reading, parse-check the files, and label the review accordingly.

## A snippet or a design with nothing runnable
- Review by reading only. Every conclusion has the source "code reading", and the gates are "not checked".
- For a single function you can still write a small harness and run it. Do that whenever the snippet is self-contained.
