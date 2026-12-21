# Testing and CI

This page explains what the tests and CI check, what they can't, and what to do when they fail. For setting up an environment and running the commands, see the [developer guide](guide.rst).

## What a call can and can't tell you

Most `FireflyClient` methods build a payload and dispatch it as a Firefly action. The Firefly server forwards the action to the viewer page on the client's channel and always replies `{'success': True}`, without waiting for the viewer to handle it. So a successful call has only reached the server. Whether the user sees the result is decided later, in the browser.

That's why the checks below are split by layer: each one can only catch failures in certain layers.

## Layers, and what covers each

The table shows the checks that exist today. When you add a test or a CI check, update its row. The examples follow one call:

```python
fc.show_table('wise_sources.tbl', options={'showFilters': True})
```

| Layer | What happens | Example failure | Currently covered by |
|---|---|---|---|
| **Client logic** | `get_payload_from_file()` decides the input is a local path; a table ID and title are generated | A regex change treats a local path as a URL | Unit tests (`test_file_input.py`, `test_server_compat.py`) |
| **Payload** | Builds `{'request': {...}, 'options': {'showFilters': True, ...}}` for the `table.search` action | `options` nested inside `request`, so the viewer silently ignores it (FIREFLY-1631) | Payload tests (`test_images.py`, `test_tables.py`, `test_charts.py`, `test_regions.py`). They catch a change to a working payload, but can't tell whether a new payload is right: only the viewer can |
| **Transport** | Uploads the file, then sends the action to the server | Server down, bad token, upload rejected | The docs build, which runs the `docs/usage` notebooks against the public IRSA Viewer. These failures raise exceptions, which fail the build |
| **Viewer** | The viewer receives the action, fetches the table and renders it with filters | Viewer page not open, file doesn't parse, option ignored | Nothing automated. Check by hand in the viewer |
| **Server changes** | The same client code meets a newer Firefly release | Firefly renames an option or changes how it reads the payload | The weekly docs build, for anything that raises. Silent changes need a check in the viewer |
| **Docs** | `viewing-tables.ipynb` shows the call and describes what the viewer shows | A cell raises after a rename; the text no longer matches the viewer | The docs build, for errors. The text needs a person reading it against the viewer |
| **Downstream** | IRSA tutorials and Fornax/Rubin notebooks make the same call | A changed default changes what their readers see | Their own CI, which only catches exceptions. Flag behavior changes to them |

In short, the automated checks currently cover everything up to the server. What users actually see, the viewer, is checked by hand.

## What runs where

| Check | Runs | What fails it |
|---|---|---|
| `pytest tests/` (`tests.yml`) | Every PR and push to master, on the oldest and newest supported Python | A test failure |
| Docs build (`publish-docs.yml`) | Every PR (preview at `/pr/<n>/`), push to master (`/latest/`), release (stable), and weekly without deploying | A `docs/usage` notebook cell that raises, or a Sphinx error |

How the pieces fit together:

- **Payload tests** mock `dispatch` and uploads with the shared `fc` fixture in `tests/conftest.py`, and assert the literal Firefly action type and the full payload. Generated IDs are fixed (`Table-1`, `XYPlot-1`, ...) so expected payloads can be written out in full. There's one file per feature area.
- **`docs/usage` notebooks** are committed without outputs; `test_docs_notebooks.py` enforces it. Every docs build executes them, so the published pages always show fresh outputs.
- **`examples/` notebooks** are rendered from their stored outputs and never executed, so they aren't tested. `examples/development_tests/` isn't part of the docs.
- **The weekly build** runs while no PR is open, so a Firefly release that breaks a notebook shows up within a week.

## When you change something

- **Change a payload on purpose:** update its expected payload in the payload tests. The test diff then shows reviewers exactly what changed in what's sent to Firefly.
- **Add a display method or parameter:** add a payload test case in the file for its feature area, and show it in the relevant `docs/usage` notebook. Then check the result in the viewer, since no test does that.
- **Edit a `docs/usage` notebook:** run it cell by cell against the viewer, then clear its outputs before committing (`jupyter nbconvert --clear-output --inplace <notebook>`).
- **Edit docstrings:** the docs build has no warnings, so any warning it prints comes from your change.

## When CI fails

- **A payload test fails:** if you meant to change the payload, update the expected value. If not, your change altered what's sent to Firefly.
- **The outputs test fails:** clear the notebook's outputs with the command in the failure message.
- **The docs build fails in a notebook:** the log names the notebook and the cell. If the error is a connection failure or an HTTP 5xx from a server the notebook uses (IRSA Viewer in the first `make_client` cell, or a data service such as IRSA TAP), that server was probably down: re-run the job. To keep this rare, have notebooks download data from IRSA, which the build depends on anyway, rather than adding other servers. A failed deploy leaves the published site at its last good version.
- **The weekly build fails with no recent changes here:** a Firefly server change likely broke a notebook. Reproduce it in the viewer and decide whether the fix belongs in the client or in Firefly.
