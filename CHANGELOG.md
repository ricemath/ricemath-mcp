# Changelog

## Unreleased

- The server has all 85 published ricemath libraries, including helmholtz 0.1.2 and nufft 0.1.0; new_libraries.py now accepts the trusted names that have no repository address.
- The daily propose-libraries workflow is valid YAML again; when GitHub refuses to open its pull request, the job summary gives the comparison address instead of failing.

## 0.1.0

- First version for the package registry. The changes are listed under Unreleased.

## Unreleased

- The hosted mode refuses a call over a size limit of call_limits.toml before it reaches a worker, with a LimitError.

- A hosted `batch_call` stops 3 seconds before the call limit and returns the finished rows with `complete`, `done` and `next_row`; every answer has `good` and `failed`, and a bulk call with no good row is not charged.
- Hosted calculations have a memory cap per worker (`RICEMATH_CALL_MEMORY_MB`, default 150); a call that needs more returns a `LimitError` with limit `memory` and the server keeps running.
- `python/server.json` lists the hosted server as a remote (`streamable-http`, with the `apify_username` variable and a secret Authorization header); `tools/check_release.py` checks it, and `docs/release.md` says how to publish with or without the PyPI package.
- Hosted calculations have a memory cap per worker (`RICEMATH_CALL_MEMORY_MB`, default 150); a call that needs more returns a `LimitError` with limit `memory` and the server keeps running.
- New tool `tools/new_libraries.py` and workflow `propose-libraries.yml`: each day a pull request proposes new or newer `pyrmath...` libraries from PyPI (only repositories under `github.com/ricemath`). A person merges it and builds the hosted server again.
- Typed source stubs follow private relative imports for up to three steps, including aliases.
- Calls accept bounded `Mapping[str, object]` and `Sequence[Mapping[str, object]]` inputs. Object results show supported values and library record fields; unsupported values give a safe error. Descriptions show source examples or a link for the key names. Catalog counts, search and calls use one callable rule. The owner will fetch nufft and helmholtz later; neither is added to the library list here.

- Ten more libraries: `combinatorics`, `czt`, `fftlog`, `hepspectral`, `linalg-small`, `numconv`, `rounding`, `spectral-core`, `spectral-est` and `xprec-fft`. The server now has 83 libraries with 2804 functions; an assistant can call 2135 of them (2122 in the hosted mode).
- `convert_units` converts to each known unit. Before, a result unit with no symbol of its own (`kPa`, `cm`, `km`, `m/s`, `km/h` and others) and the temperatures `degC` and `degF` gave an error. The answer names the unit that was asked for. `parse_unit` has the same repair and gives `offset_to_si` for `degC` and `degF`.
- More units, alone and in compound units: `yd`, `nmi`, `au`, `ly`, `pc`, `acre`, `ha`, `oz`, `t`, `short_ton`, `long_ton`, `qt`, `pt`, `fl_oz`, `day`, `week`, `julian_year`, `mph`, `kph`, `kn`, `rpm`, `arcmin`, `arcsec`, `kgf`, `ozf`, `kip`, `ksi`, `psf`, `inHg`, `BTU`, `cal`, `eV`, `Wh`, `Ah`, `gpm`, `cfm`, and the signs `°C`, `°F`, `Ω`, `·`, `²`, `³`. The answer has the key `note` when a unit has more than one meaning. `ton`, `year`, `cup`, `Cal`, `kt` and `inH2O` give `AmbiguousUnitError` with the unit to write. `rpm` never loses a factor of 2 pi in silence. No unit that worked before changes its value. See `docs/units.md`.
- The hosted Actor has its own page, `.actor/README.md`.
- The catalog leaves out the helpers of the bindings (`raise_status`, `check_status`, `batch_kernel` and the others; 52 names). The generator prints how many it left out.
- A class that has class methods or static methods that return the class, and no `__init__`, is a record with named constructors. The JSON form has one key, the constructor, and its arguments: `{"flat": {"h0": 70.0, "om0": 0.3}}`. `describe_function` shows each constructor and one example. The 32 functions of cosmo that take a `Cosmology` can now be called.
- `index()`, `list_groups`, `search_functions`, `describe_function` and the public text use one rule for the callable number: 2033 of 2626 (2020 in the hosted mode, which hides the withdrawn functions).
- A call can pass a complex number (`{"re": 1.0, "im": 2.0}`, a plain number is the real part), a list of them, a record of a class of the library (an object with its fields) and an enum (the name of its member). The catalog stores the fields of each class. A wrong or missing field gives an `InputError` that names the field. `describe_function` shows the fields and one example. The callable number is now 2081 of 2678.
- The public text gives the number of functions that an assistant can call (2081 of 2678). `search_functions` gives `callable` for each hit, and `list_groups` gives the callable number of each library.
- Hosted calculations use two spawned workers, a 20-second call limit (configurable from 1 to 120 seconds), at most eight waiting calls, 100000 request numbers and 1 MiB answers. Timed-out or failed workers are replaced. See `docs/hosted-limits.md`.
- The hosted mode can charge for a good call, one time, on the Apify platform. It is off unless `RICEMATH_CHARGE=on` and `APIFY_IS_AT_HOME=1`. New extra `apify`. The local modes do not change and never import `apify`. See `docs/data-sources.md`.

- New hosted mode `python -m ricemath_core.apify_standby` for the Apify Standby platform: it listens on all addresses, answers the platform probe at `/`, serves `/mcp`, has no database tool and refuses the functions in `withdrawn.json`. The local start does not change. See `docs/data-sources.md`.
- `tools/fetch_sources.py` keeps `assistant.json` of a wheel, and has the option `--folder NAME=PATH` for a library that is not released. `tools/gen_catalog.py` uses the file. See `docs/catalog-sources.md`.
- The server reads `assistant.json` of each installed package `pyrmath<name>`. A new library is found, described and called with no change here. See `docs/catalog-sources.md`.
- `ricemath search` and the tool `search_functions` give for each result the Python package, the install line, the npm package, the page and `released`. A plain question finds the same functions as its key words. New folder `python-name/` builds the package `ricemath`; see `docs/release-name.md`.

- Privacy: no telemetry. With the normal start the server opens no network connection and reads no file outside the package; `tests/test_privacy.py` proves it, and the pages say what the options `--sqlite`, `--mongodb` and `--http` change.
- `tools/fetch_sources.py` also reads a wheel that has `py.typed` and no `.pyi` file: it writes stubs from the typed source with `ast`, and INDEX.json says `"stub_source": "source"`. Seven more libraries are in `tools/libraries.toml`.
- New skill folder `skills/ricemath/` for assistants with a shell, and `tools/gen_skill.py`. See `docs/skill.md`.
- New tools `compute_from_table`, `table_uncertainty` and `convert_table_column`. The server reads the rows of a SQLite table and calls the library, so no number goes through the model. See `/data-sources.md`.
- New tools `list_collections`, `describe_collection`, `find_documents`, `aggregate_documents` and `collection_uncertainty`: read-only MongoDB access with `ricemath-mcp --mongodb NAME`. The connection text is in `RICEMATH_MONGODB_<NAME>`. The driver `pymongo` is the optional extra `mongodb`. See `/data-sources.md`.
- New option `ricemath-mcp --http` (with `--port`, `--host`, `--token-file`). It answers over Streamable HTTP on this computer, with a bearer token, a Host and Origin check and a 1 MiB body limit. It is not a public service. No option still gives stdio.
- New read-only SQLite tools `list_tables`, `describe_table` and `read_rows`. They are off until you start the server with `--sqlite NAME=PATH` or set `RICEMATH_SQLITE`. See `/data-sources.md`.
- Setup pages for Claude Code, Claude Desktop, OpenAI Codex, VS Code, Gemini CLI, LM Studio and Cursor in `docs/clients/`. A test parses each config block and starts the server. No person tried them in the clients yet.
- New tool `tools/fetch_sources.py`. It collects the stubs and summaries of the ricemath libraries into `catalog/sources/`. See `docs/catalog-sources.md`.
- New tool `uncertainty_propagate`. It takes a formula, inputs with std_dev and correlations, and answers the nominal value, the std_dev and the contribution of each input. The formula is read with a safe tree walk, never with `eval`. The rule is first order.
- New tool `dimensionless_number`. It computes a named number such as `Re` from inputs in SI or with a unit, and checks each dimension.
- `propagate_uncertainty` is unchanged; its text says to use `uncertainty_propagate` for your own formula.
- New tool `batch_call`. It calls one function for each of 1 to 1000 rows, in order. One bad row gives one error and the other rows still run. Inputs that are the same for all rows go in `shared`. Rows together have at most 100000 numbers.
- New command `ricemath batch LIB.FUNCTION --csv FILE`. It reads the named CSV file and writes CSV with the inputs, the result and an `error` column. The exit code is 1 when a row has an error.

- Each tool has a title and the read-only marks (`readOnlyHint` true, `destructiveHint` false). Each input has a description in the schema. The server sends its version, its website and short instructions.
- `uncertainty_budget` converts the unit of each component to the result unit. It lists the contribution and the variance share of each component. An unknown component key is an InputError.
- The installed package now has its catalog file (`pilot.json`) and a `py.typed` marker.
- `__version__` matches the version in `python/pyproject.toml`.
- CI builds the wheel and runs `ricemath list --json` and `ricemath convert 30 psi Pa` from outside the checkout.

- The catalog has the Python signature of each function (catalog version 2). `describe_function` lists the inputs with
  their types and keeps the Rust signature as `rust_signature`. `call_function` takes lists, texts and booleans, and
  gives only JSON.

## Search with groups
- search_functions reads other names, takes `library` and `group`, gives at most 8 results with inputs, and puts whole tasks first.
- New tool list_groups. New file tests/search_questions.tsv with 64 questions.

## Whole-task tools
- New list `python/ricemath_core/named_tools.toml`. Each row is a tool of its own when its function is in the catalog.
- New option `--tools all|named|general`. The default keeps the general tools and adds the whole-task tools whose package is installed.
- The server has at most 30 tools.
