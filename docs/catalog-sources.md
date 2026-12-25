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

The result is in `catalog/sources/<library>/stubs/`, `catalog/sources/<library>/summaries.json`
and `catalog/sources/INDEX.json`. A second run with the same versions gives the same bytes.
The code is 1 when one library failed. The other libraries still run.

## Two forms of stubs

- Form `pyi`: the wheel has `.pyi` files. The tool copies them. INDEX.json has `"stub_source": "pyi"`.
- Form `source`: the wheel has `py.typed` and no `.pyi` file. The tool reads each public `.py` module
  with the standard library `ast` module. It never imports or runs the code. It writes one stub per
  module as `stubs/<package>/<module>.pyi`. Each public name (from `__all__`, or names without a
  leading underscore) keeps its arguments, types and defaults, and its first docstring line.
  A function with no return annotation gets no return type. INDEX.json has `"stub_source": "source"`.
- A wheel with neither form fails with `no .pyi file in the wheel`.

## Add a library

1. The package name rule is `pyrmath<name>`.
2. Add a table to `tools/libraries.toml` with `package`, `version` and `title`.
3. Run the tool with `--only <library>`, then commit the new files.
