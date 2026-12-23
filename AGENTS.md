# AGENTS.md

Guidance for AI coding agents working in the firefly_client repo. Human-facing docs live in `README.md` and `docs/` (see `docs/development/`).

## Project overview

firefly_client is the Python API for [Firefly](https://github.com/Caltech-IPAC/firefly), IPAC's astronomy data visualization toolkit. It is a thin client: most methods build a payload and dispatch a Firefly (Redux) action to a Firefly server, which does the real work (fetching files, rendering images and tables). Its users are mostly astronomers in Jupyter notebooks.

## Repo map

- `firefly_client/firefly_client.py` — the `FireflyClient` class; nearly all public API
- `firefly_client/fc_utils.py` — `ACTION_DICT` (client key → Firefly action type)
- `firefly_client/_server_compat.py` — `MIN_SERVER_VERSION` and the server dependency log
- `docs/usage/*.ipynb` — user-facing guides, executed and rendered by every docs build; `docs/usage/reference-guide.ipynb` is a tour of the main API, with a runnable example per section
- `examples/` — unmaintained demos and scratch notebooks: rendered in the docs (through the `docs/usage/examples` symlink) from their stored outputs, never executed; `examples/development_tests/` — notebooks for testing against a live server (not in the docs)
- `tests/` — unit tests, including payload tests per feature area (`test_images.py`, `test_tables.py`, ...) sharing the mocked `fc` fixture in `conftest.py`
- `.github/workflows/` — pytest on PRs and master; docs publishing: PR previews at `/pr/<n>/`, master at `/latest/`, stable on release, plus a weekly build-only run

## Setup, test, docs

Run everything in a Python environment with an editable install (`pip install -e ".[tests,docs]"`, see `docs/development/guide.rst`). Environment names vary by developer, so ask which one to use rather than guessing or creating one.

```shell
pytest tests/
cd docs && make clean && make html   # needs pandoc and network access; executes docs/usage notebooks (a few minutes)
cd docs && NBSPHINX_EXECUTE=never make html   # quick build without executing (no notebook outputs)
```

The docs build has no warnings, so any warning it prints comes from your change (docstrings are rendered with numpydoc). Tests and the docs build only catch failures up to the server, so still check what the viewer shows (see below). See `docs/development/testing.md` for what each test and CI check covers (and what none does), what to update when you change a payload or notebook, and what to do when CI fails.

Live tests need a Firefly server: `FireflyClient.make_client(url)`, where `url` defaults to `$FIREFLY_URL` or `http://localhost:8080/firefly` (a local Firefly build). Docs notebooks run against IRSA Viewer (`https://irsa.ipac.caltech.edu/irsaviewer`), so check behavior there too. Restart the notebook kernel to pick up code changes.

## How to approach a change

- **Trace the server side before concluding.** The client mostly passes data through, so behavior questions are usually answered in the Firefly repo: follow the action type from `ACTION_DICT` to its JS controller and server handler. Also check how the feature behaves in the Firefly UI and its [online help](https://irsacloud.ipac.caltech.edu/firefly/onlinehelp/) before designing an API for it. If the bug is in the server, fix it there in a counterpart PR rather than working around it in the client.
- **Pass server options through.** Don't hardcode server knowledge (option lists, validation, which options apply when) in client logic, because it drifts. Document it in docstrings and link to Firefly's source/JSDoc instead. Validate client-side only for plain usage errors. The same goes for defaults: leave an option unset so the server's default applies (matching the UI), rather than overriding it in the client; users can change it through the API. Likewise, make a parameter required only if the server fails without it: check by sending the action without it to a running server.
- **Follow existing patterns.** Name new methods after their existing siblings (`show_*`, `set_*`). Name new `ACTION_DICT` keys for what the client does, close to the method name (e.g. `AlignImages` for `align_images`), not after the Firefly action.
- **Propose a plan before changing public API.** A new method, parameter or name is hard to take back once released, so confirm the design first. Keep scope tight: list what's deferred instead of folding it in, and if the agreed behavior needs a Firefly change, propose it as a separate PR and ask whether it needs its own ticket. A Firefly action for the client should work without any UI interaction and give the same result when a notebook cell is re-run.
- **A feature isn't done until its docs are.** A change usually touches the code, numpydoc docstrings, unit tests, the relevant `docs/usage` notebook, and `docs/usage/reference-guide.ipynb` if the feature belongs in the tour. Place a new `docs/usage` page next to related pages, with a title that fits them, and link to it from the pages readers reach first; then reread the affected pages in order, as a user looking for the feature. Downstream notebooks may need updates too, so flag them: mainly [IRSA tutorials](https://github.com/Caltech-IPAC/irsa-tutorials), and also Fornax and Rubin demo notebooks as relevant. When a change alters existing behavior (e.g. a default), also update the docstrings of other methods it affects, fix notebook text its outputs now contradict, and flag it for release notes.
- **Verify live.** Prove behavior with a raw call or a notebook cell against a running server before calling it done, and give the user a cell to check it in the UI. If something looks wrong in a live run, compare against a baseline (the same steps with the old behavior, on a separate channel) before blaming or clearing the change.

## Testing against a live server

- Open the viewer page before dispatching to its channel, or the actions are lost. `reinit_viewer()` doesn't reset group state such as locks: reload the page or use a fresh `channel_override` between tests.
- Run notebooks the way a user would: one cell at a time, waiting for the viewer after each, not Run All (later cells can dispatch before Firefly finishes the earlier ones). Check that each markdown cell describes what the viewer shows.
- If JupyterLab says a notebook changed on disk (it can restore a stale copy from an old workspace), choose Revert, never Overwrite.
- If you drive a browser (e.g. Claude in Chrome) and `make_client` opens the viewer in a different browser, temporarily pass `launch_browser=False, verbose=True` to print the viewer URL and open it in your tab. Revert that before committing.

## Conventions

- Docstrings are numpydoc and user-facing: say what users need (accepted inputs, caveats), not implementation details.
- Tests: plain functions with `pytest.mark.parametrize` tables; mock `FireflyClient` server calls rather than needing a server. Add payload tests to the existing file for their feature area; create a new file only for a new area. When a method's payload changes on purpose, update its expected payload in the payload tests; assert the literal Firefly action type, not an `ACTION_DICT` lookup.
- Notebook examples use small public data (e.g. IRSA's public S3 buckets) and mention when a file is large or slow to load.
- Commit `docs/usage` notebooks without outputs (`jupyter nbconvert --clear-output --inplace <notebook>`): the docs build generates them, and a test enforces it. Still run a changed notebook cell by cell against the viewer before committing (see above). For `examples/` notebooks, which keep their outputs, keep only meaningful output changes: restore random HTML ids (e.g. table ids). In any notebook, keep the kernelspec `display_name` as `Python 3 (ipykernel)` and remove stray empty cells and temporary edits. After editing a notebook outside Jupyter, check it with `nbformat.validate` and that its metadata is unchanged: the docs build doesn't catch an invalid notebook.
- Choose example parameters (stretch, color map, zoom) that give a sound, good-looking result by comparing a few in the viewer. Keep `docs/usage` and reference notebooks focused on the API; scientific explanation usually belongs in downstream tutorials.
- `docs/usage/reference-guide.ipynb` doesn't need to cover every method or option. `docs/usage` notebooks go into detail on one topic. Shared examples can start from the same cells, but adapt each to its notebook rather than keeping them verbatim copies.
- Add short comments where the reason isn't obvious; don't narrate the code.

## Server compatibility

When a client change depends on a Firefly server PR, add a line to the dependency log in `firefly_client/_server_compat.py` saying whether it's an API break. Raise `MIN_SERVER_VERSION` only if the client fails without the server change, not for behavioral improvements. See `docs/development/new-release-procedure.md`.

## Git workflow

- Branches: `FIREFLY-<ticket>-short-desc` from `master`. Commit messages start with the ticket, e.g. `FIREFLY-1234: ...`. Infra work without a ticket (CI, docs tooling, AI agent setup) can use a plain descriptive branch name and commit message.
- PRs target `master`. Write descriptions with Firefly's `pr-description` skill ([`.agents/skills/pr-description`](https://github.com/Caltech-IPAC/firefly/tree/dev/.agents/skills/pr-description) in the Firefly repo), adapted to this repo: link any counterpart Firefly PR, and for testing, point to the docs preview at `https://caltech-ipac.github.io/firefly_client/pr/<n>/` and the notebooks to run rather than a dev build URL.
- Don't commit, push, open PRs, or comment on GitHub unless asked, including drafts.
