# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

# Make local extension modules under _ext/ importable
import json
import os
import sys
sys.path.insert(0, os.path.abspath('_ext'))

project = 'firefly_client'
copyright = '2026, Caltech/IPAC Firefly Developers'
author = 'Caltech/IPAC Firefly Developers'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    'sphinx_automodapi.automodapi',
    'numpydoc', # renders the numpydoc sections (Parameters, Returns, ...) of docstrings
    'myst_parser',
    'nbsphinx',
    'script_pages', # custom extension for auto-generating RST files for examples/*.py scripts
]

templates_path = ['_templates']
exclude_patterns = [
    '_build', 'Thumbs.db', '.DS_Store',
    # exclude any docs in subdirectories under usage/examples/ since they are
    # not included in any toctree and are for internal use only
    'usage/examples/*/**'
]


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'pydata_sphinx_theme'
html_static_path = ['_static']
html_js_files = ["custom-icon.js"]

html_last_updated_fmt = ''

# See https://pydata-sphinx-theme.readthedocs.io/en/stable/user_guide/layout.html
html_theme_options = {
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/Caltech-IPAC/firefly_client",
            "icon": "fa-brands fa-github",
        },
        {
            "name": "PyPI",
            "url": "https://pypi.org/project/firefly-client",
            "icon": "fa-custom fa-pypi",
        },
    ],
    "footer_start": ["copyright", "last-updated"],
    "footer_end": ["sphinx-version", "theme-version"],
}


# -- Options for extensions -------------------------------------------------
myst_heading_anchors = 3

# automodapi already lists the class members, so don't add numpydoc's own table
numpydoc_show_class_members = False

# nbsphinx configuration: render notebooks and Python scripts
# Execute the usage notebooks (committed without outputs) on every build, so a
# notebook that raises fails the build. Set NBSPHINX_EXECUTE=never for a quick
# local build without outputs.
nbsphinx_execute = os.environ.get('NBSPHINX_EXECUTE', 'always')
nbsphinx_allow_errors = False
nbsphinx_timeout = 180  # seconds per cell

# Notebooks call make_client(), which opens a browser tab by default; the
# 'true' command makes that a no-op for the notebook kernels
os.environ.setdefault('BROWSER', 'true')

# Ensure Pygments syntax highlighting for Jupyter code cells.
nbsphinx_codecell_lexer = 'ipython'

# Remove the .txt suffix that gets added to source files
html_sourcelink_suffix = ''


def _never_execute_examples(app, docname, source):
    """Render notebooks under examples/ from their stored outputs, without executing them.

    They are unmaintained demos, so unlike the usage notebooks they aren't expected to run.
    nbsphinx has no per-directory option, so set its per-notebook metadata here.
    """
    if docname.startswith('usage/examples/') and str(app.env.doc2path(docname)).endswith('.ipynb'):
        notebook = json.loads(source[0])
        notebook['metadata'].setdefault('nbsphinx', {})['execute'] = 'never'
        source[0] = json.dumps(notebook)


def setup(app):
    app.connect('source-read', _never_execute_examples)
