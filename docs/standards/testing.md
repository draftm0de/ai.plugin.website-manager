# Test standards / Test-Standards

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

Run tests only as a separately authorized step and report the actual result. Local success does not certify a
published or host acceptance.
