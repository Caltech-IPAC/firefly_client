import json
from pathlib import Path

import pytest

USAGE_NOTEBOOKS = sorted((Path(__file__).parents[1] / 'docs' / 'usage').glob('*.ipynb'))


def test_usage_notebooks_found():
    assert USAGE_NOTEBOOKS


@pytest.mark.parametrize('path', USAGE_NOTEBOOKS, ids=lambda p: p.name)
def test_usage_notebook_has_no_outputs(path):
    # The docs build executes these notebooks, so stored outputs would only add noise to diffs
    code_cells = [cell for cell in json.loads(path.read_text())['cells'] if cell['cell_type'] == 'code']
    with_outputs = [i for i, cell in enumerate(code_cells, 1) if cell['outputs'] or cell['execution_count']]
    assert not with_outputs, (
        f'Code cells {with_outputs} have outputs. Clear them with: '
        f'jupyter nbconvert --clear-output --inplace docs/usage/{path.name}')
