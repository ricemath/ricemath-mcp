# Catalog sources

The tool `tools/fetch_sources.py` collects the stubs and summaries of the ricemath libraries.
It needs the network. The gate never runs it. A person runs it and commits the result.

## Run it

- `python tools/fetch_sources.py --list` prints the packages.
- `python tools/fetch_sources.py` fetches all libraries.
- `python tools/fetch_sources.py --only gum` fetches one library.
- `python tools/fetch_sources.py --index <file or address>` also writes `summaries.json`.
  The index is a JSON list. Each entry has five texts: library, function, summary, group, page.
  A library with no entry is listed at the end.

- `python tools/fetch_sources.py --only gum` also copies `assistant.json` from the wheel to
  `catalog/sources/gum/assistant.json` when the wheel has it, after a check of its form.
- `python tools/fetch_sources.py --folder NAME=PATH` (can be repeated) takes the stubs and `assistant.json`
  from `PATH/python/` of a checkout, not from PyPI. INDEX.json then has `"released": false` and no version,
  wheel or hash. No path is written to a file. A library from a wheel has `"released": true`.
  A library that is not released says "not released yet" in search and describe and has no install line.

The result is in `catalog/sources/<library>/stubs/`, `catalog/sources/<library>/summaries.json`
and `catalog/sources/INDEX.json`. A second run with the same versions gives the same bytes.
The code is 1 when one library failed. The other libraries still run.

## Two forms of stubs

- Form `pyi`: the wheel has `.pyi` files. The tool copies them. INDEX.json has `"stub_source": "pyi"`.
- Form `source`: the wheel has `py.typed` and no `.pyi` file. The tool reads each public `.py` module
  with the standard library `ast` module. It never imports or runs the code. It writes one stub per
  module as `stubs/<package>/<module>.pyi`. Each public name (from `__all__`, or names without a
  leading underscore) keeps its arguments, types and defaults, and its first docstring line.
  A name imported from a private module of the same package keeps that definition, including an
  `as` name. The tool follows at most three relative imports. Missing names, cycles and deeper imports
  stay comments. Private modules are read for these names but get no stub of their own.
  A function with no return annotation gets no return type. INDEX.json has `"stub_source": "source"`.
- A wheel with neither form fails with `no .pyi file in the wheel`.

## Add a library

1. The normal way: the workflow `.github/workflows/propose-libraries.yml` runs `tools/new_libraries.py --write` once a day
   and by hand. The tool reads the `pyrmath...` names from the PyPI index and asks PyPI for each package. It lists
   new packages and newer versions. It leaves out a yanked release and each package whose repository is not under
   `https://github.com/ricemath/`. It does not add a library with 0 callable functions; the report names it.
   With `--write` it changes `tools/libraries.toml` and the pins of the extra `all` in `python/pyproject.toml`,
   fetches the sources, runs the generators and sets the numbers in the pages and in `tests/test_callable_counts.py`.
   When files changed, the workflow runs `tools/gate.sh` and opens or updates one pull request from the branch
   `propose-libraries`. It never merges, publishes or deploys.
   A person merges the pull request and then builds the hosted server again.
2. By hand: the package name rule is `pyrmath<name>`. Add a table to `tools/libraries.toml` with `package`,
   `version` and `title`, run the tool with `--only <library>`, then commit the new files.
3. To look without a change, run `python tools/new_libraries.py` (it needs the network), or give a list of names
   with `--names FILE`.

## Files that the installed packages carry

A package `pyrmath<name>` can hold a file `assistant.json` beside its `__init__.py`. At the first search the
server lists the installed distributions with a name that starts with `pyrmath` (`importlib.metadata`). It does
not import them. It reads each file (at most 4 MB). A library that is also in the committed catalog uses the
file of the installed package, because that file has the installed version. A file that is damaged, too large or
of another form is left out, and one line on stderr names the package. The server never runs text of the file as
code. It calls only names that the package exports.

## Mapping arguments and object results

`Mapping[str, object]` takes a JSON object with text keys. Its values may be finite numbers,
text, booleans, lists or more objects. `Sequence[Mapping[str, object]]` takes a list of these objects.
Null, tuples and other Python values are refused as inputs.

Each such argument has at most four container levels and 1000 entries in total. The outer object
or list is level one. Every object member and list item counts as one entry. Keys and text values
have at most 200 characters. Numbers use the usual call limits. A structured error names the field
or list item that failed. `describe_function` shows these limits. It shows a source example when
one is given; otherwise it links to the library page for the key names.

A return type of `object` accepts a number, text, list, tuple, dictionary with text keys, or record
of a class from the called package. Records show their public fields. Nested values use the same
result forms. Non-finite numbers use the existing text form and note. Result conversion has at most
six levels and 10000 values. Unsupported results give `ResultError` for `result`; no Python
representation is shown. The catalog, search, description and calls use the same callable rule.

The source reader and call support are ready for nufft and helmholtz. Their entries are not added to
`tools/libraries.toml` by this change. The owner fetches their released source files in a later step.
