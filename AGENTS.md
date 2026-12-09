# AGENTS.md

Guidance for AI coding agents working in the firefly_client repo. Human-facing docs live in `README.md` and `docs/` (see `docs/development/`).

## Project overview

firefly_client is the Python API for [Firefly](https://github.com/Caltech-IPAC/firefly), IPAC's astronomy data visualization toolkit. It is a thin client: most methods build a payload and dispatch a Firefly (Redux) action to a Firefly server, which does the real work (fetching files, rendering images and tables). Its users are mostly astronomers in Jupyter notebooks.

## Repo map

- `firefly_client/firefly_client.py` — the `FireflyClient` class; nearly all public API
- `firefly_client/fc_utils.py` — `ACTION_DICT` (client key → Firefly action type)
- `firefly_client/_server_compat.py` — `MIN_SERVER_VERSION` and the server dependency log
- `docs/usage/*.ipynb` — user-facing guides, rendered into the Sphinx site
- `examples/reference-guide.ipynb` exercises most of the API; `examples/development_tests/` has notebooks for manual tests against a live server
- `.github/workflows/` — docs publishing: PR previews at `/pr/<n>/`, master at `/latest/`, stable on release

## Setup, test, docs

Run everything in a Python environment with an editable install (`pip install -e ".[tests,docs]"`, see `docs/development/guide.rst`). Environment names vary by developer, so ask which one to use rather than guessing or creating one.

```shell
pytest tests/
cd docs && make clean && make html   # needs pandoc
```

Live checks need a Firefly server: `FireflyClient.make_client(url)`, where `url` defaults to `$FIREFLY_URL` or `http://localhost:8080/firefly` (a local Firefly build). Restart the notebook kernel to pick up code changes.

## How to approach a change

- **Trace the server side before concluding.** The client mostly passes data through, so behavior questions are usually answered in the Firefly repo: follow the action type from `ACTION_DICT` to its JS controller and server handler. If the bug is in the server, fix it there in a counterpart PR rather than working around it in the client.
- **Pass server options through.** Don't hardcode server knowledge (option lists, validation, which options apply when) in client logic, because it drifts. Document it in docstrings and link to Firefly's source/JSDoc instead. Validate client-side only for plain usage errors.
- **Follow existing patterns.** Name new methods after their existing siblings (`show_*`, `set_*`). Name new `ACTION_DICT` keys after the Firefly action, not the Python method.
- **Propose a plan before changing public API.** A new method, parameter or name is hard to take back once released, so confirm the design first. Keep scope tight: list what's deferred instead of folding it in.
- **A feature isn't done until its docs are.** A change usually touches the code, numpydoc docstrings, unit tests, the relevant `docs/usage` notebook and `examples/reference-guide.ipynb`. Downstream notebooks may need updates too, so flag them: mainly [IRSA tutorials](https://github.com/Caltech-IPAC/irsa-tutorials), and also Fornax and Rubin demo notebooks as relevant.
- **Verify live.** Prove behavior with a raw call or a notebook cell against a running server before calling it done, and give the user a cell to check it in the UI.

## Conventions

- Docstrings are numpydoc and user-facing: say what users need (accepted inputs, caveats), not implementation details.
- Tests: plain functions with `pytest.mark.parametrize` tables; mock `FireflyClient` server calls rather than needing a server.
- Notebook examples use small public data (e.g. IRSA's public S3 buckets) and mention when a file is large or slow to load. Commit notebooks with outputs saved.
- Add short comments where the reason isn't obvious; don't narrate the code.

## Server compatibility

When a client change depends on a Firefly server PR, add a line to the dependency log in `firefly_client/_server_compat.py` saying whether it's an API break. Raise `MIN_SERVER_VERSION` only if the client fails without the server change, not for behavioral improvements. See `docs/development/new-release-procedure.md`.

## Git workflow

- Branches: `FIREFLY-<ticket>-short-desc` from `master`. Commit messages start with the ticket, e.g. `FIREFLY-1234: ...`. Infra work without a ticket (CI, docs tooling) can use a plain descriptive branch name.
- PRs target `master`. Write descriptions with Firefly's `pr-description` skill ([`.agents/skills/pr-description`](https://github.com/Caltech-IPAC/firefly/tree/dev/.agents/skills/pr-description) in the Firefly repo), adapted to this repo: link any counterpart Firefly PR, and for testing, point to the docs preview at `https://caltech-ipac.github.io/firefly_client/pr/<n>/` and the notebooks to run rather than a dev build URL.
- Don't commit, push, open PRs, or comment on GitHub unless asked, including drafts.
