# Test standards

Managed by the plugin manager and identical in every plugin. Do not edit it here.

## Structure

Tests are ordered by type first, then by skill or component. Python names use underscores. Create only the
directories that are needed, and add `__init__.py` to every discovered directory.

| Directory | What is checked | With what |
| --- | --- | --- |
| `tests/unit/` | single functions | code and invented values; no host, no model |
| `tests/integration/` | parts working together | real files and temporary repositories; no model |
| `tests/contracts/` | skill, manifest, catalogue and package contracts | the files themselves; no model |
| `tests/native/` | a real external tool, such as npm or a host command that asks no model | isolated profiles; no model, no sign-in |
| `tests/behavior/` | what a model does | a real model, started explicitly |
| `tests/fixtures/` | (no tests) | fictional data |
| `tests/support/` | (no tests) | shared helpers |

`make test` runs unit, integration and contracts only, never native or model tests. A missing layer reports
`NOT RUN`, which is not a passed test. Regressions belong to their test type, not to a `regression` directory.

## Tests today

This section holds the rules that apply now. The existing folders and the ways to run them stay as they are.

### Kinds of tests

The kind of a test is decided by the scope that is checked: not by the number of temporary folders, by reading files of
the repository, by the programming language or by starting a process alone.

- **unit**: one delimited function or rule; components it does not need are replaced.
- **integration**: several components working together through their real interfaces, for example a script entry point
  with the file system or Git; a complete user flow is not required. In the same scope a model may take part, but it runs
  only as described under "Model runs".
- **e2e**: a defined user flow from the actual entry point to an observable result in the intended host. The current
  runner offers no standardized end-to-end execution; such scenarios may be documented as not yet executable, never as
  automated.

`contracts`, `native` and `behavior` are folder conventions of the current runner and name a subject of checking, a real
tool or a model. They are not kinds of tests of their own.

### Where a new test goes

Apply the first rule that fits:

1. A real model takes part: `tests/behavior/`.
2. The test needs the separate native runner: `tests/native/`.
3. `tests/contracts/` holds checks whose immediate subject is the shipped repository artifacts themselves, such as
   sources, manifests, message catalogues or documentation, and their structure or consistency. If the test instead
   checks the behavior of a product function or of a script with prepared inputs, it belongs under `unit` or
   `integration` according to its scope, even when the requirement it checks holds across the repository. That a test
   uses helper functions to read or evaluate the artifacts does not make it a behavior test of those helpers.
4. The behavior of one delimited function or rule: `tests/unit/`.
5. Components working together through real interfaces: `tests/integration/`.

Rules 1 and 2 take precedence: a model or native test is never placed under `contracts` because it checks a contract.
A test in a folder that does not fit is reported as a known structure finding, not as a failed test run, and is not moved in the same step; the report does not order an automatic move. Existing tests are not
moved or renamed to make them "migrated".

### Model runs

Every model run goes only through the separate model test path (`make test-behavior CLI=claude|codex`) and needs its own
authorization. No model call may reach the ordinary `make test` by being placed under `unit`, `integration` or
`contracts`. The scope of a test and the permission to run it are separate things.

### Development loop

When the instruction authorizes running tests and builds or changes source and tests:

1. Run the tests the change affects first, then the broader checks that are relevant for it. A single module can be
   started today from the repository root, for example `python3 -B -m unittest tests.unit.<component>.<module>`, and a
   component with `make test TEST_GROUP=<component>`. This describes the present means; it claims no isolation and is
   not a rule that fixes this way of starting tests.
2. After a fix, repeat the failed check first. Run checks that already passed again only after further changes or when
   there is a reason to doubt them.
3. Do not change `SCOPE.md`, a standard, a requirement or a safety check to make a test pass. A test that cannot honestly
   pass is reported as failing.
4. If a failure repeats without a new diagnosis or a correction, do not start unchanged repetitions; report the open
   finding. A run budget agreed in the instruction applies in addition. There is no fixed number of loops.

### Final check

An instruction that authorizes running tests and implements or changes source or tests is reported as finished only
after the complete deterministic `make test` has run successfully on the final state. A successful complete run need not
be repeated when no relevant change followed it; after further relevant changes it is required again. If the final check
cannot be run or does not pass, the instruction is not reported as completely checked: the result and the obstacle are
reported explicitly. The authorization covers the deterministic `make test` only.

### Selection and reports

The report names what was actually run, what failed and what was not run (`NOT RUN`, skipped, blocked). A selection that
finds no test is not a passed check, also with exit code 0. Known implementation gap: a completely empty overall
selection can end with exit code 0 despite `NOT RUN`. It must therefore not be reported as a passed check. The technical
correction is made separately.

### Names

Component folders below a test folder are optional. Files with the same name may exist in different folders; the complete
relative path below `tests/` identifies a test. Suffixes for the kind of a test are not required and not prescribed.
Existing files are not renamed.

## Rules

- Every confirmed requirement in `SCOPE.md` has an acceptance test named in its `Test:` line. Generated structural
  tests and tests of instruction text do not establish product behavior.
- Rule tests run the real scripts unchanged. Data the code reads from its parent comes in as the context (see
  `coding.md`) with fixed, fictional bytes defined in the test. Expectations come from literals, never from production
  templates.
- Delivery tests copy the real parent data and check only what is stable. Fail writes and file operations selectively;
  everything else runs for real in temporary directories.
- Fixtures are fictional. Never use private data or a personal installation, and never read or copy credentials.
- No test and no runner reads the live web: pages and search results are mocked with fictional data. The connection of a
  model run to its model provider is not part of this. The rule concerns tests only; what a plugin does for the person,
  such as searching, reading or crawling websites, is not restricted by it.
- Native tests use isolated homes and never change a personal installation.

## Model tests

Whenever a model answers, a host run included, it is a model test under `tests/behavior/`.

- A model is started only through the managed `tests/behavior/model_call.py`.
- The managed runner is `tests/behavior/run_cases.py` (`make test-behavior CLI=claude|codex`); the cases are the plugin's own
  `tests/fixtures/skills/cases.json`. Without cases it reports `NOT RUN`.
- A case of the managed runner holds the real skill texts, the output of the commands the skill starts with, the
  conversation so far and a deterministic expectation (language, required and forbidden text, forbidden commands, next
  step). The model has no tools; grading is deterministic.
- A plugin may have runners of its own beside it, for example for conversations over several turns: `run_*.py` under
  `tests/behavior/`, with targets in `CUSTOM.mk` under names of their own.
- Model tests start only on an explicit command, never through `make test`, `verify`, CI or the pre-commit hook.
- Model cases and own runners are optional. A plugin that adds them tests their grading with unit tests.
- Report what the run shows: one run on one model shows that the text steers a model, not how often. A host run is
  reported separately.

## Sign-in and safeguards of a model call

- A call may use the person's own sign-in through the normal host command and nothing else of the personal
  installation. Nothing is installed and no setting is changed.
- Without tools: an empty temporary folder and no stored session.
- With tools (a host run): the plugin comes from a temporary copy, project and plugin data are fresh temporary folders,
  only project settings apply, no MCP server and no web tool.
- Claude Code: commands run in a sandbox that must be available, without an unsandboxed retry and without reading the
  home folder; the file tools are confined to the working folders.
- Codex: commands run in its workspace sandbox. Reading is not restricted there, and every such run says so.
- A session may be continued over several turns; the host then keeps its history, and the run says so.

## Reporting

Run tests only as a separately authorized step and report the actual result. An instruction that includes running tests provides the required authorization within its scope; do not request that authorization again for the same instruction. Downloads, model access and desktop actions require explicit authorization for the respective action. If the existing instruction already provides that authorization, do not request it again. A general instruction to run tests is insufficient for those actions. Local success does not certify a
published or host acceptance.
