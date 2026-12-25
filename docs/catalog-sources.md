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

## Add a library

1. The package name rule is `pyrmath<name>`.
2. Add a table to `tools/libraries.toml` with `package`, `version` and `title`.
3. Run the tool with `--only <library>`, then commit the new files.
