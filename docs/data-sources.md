# Data sources

The server can read a SQLite file. This part is off by default.

## Turn it on

Name each file at start:

    ricemath-mcp --sqlite lab=/data/lab.db --sqlite field=/data/field.db

You can use up to 8 sources. You can also set the variable `RICEMATH_SQLITE`:

    RICEMATH_SQLITE="lab=/data/lab.db;field=/data/field.db"

A NAME has letters, digits, `_` or `-`. Without the option, the server does not list these tools.

## What the tools can read

- `list_tables(source)` lists the tables and views.
- `describe_table(source, table)` gives the columns, the types, the row count and 3 sample rows. At most 1000000 rows are counted.
- `read_rows(source, table, columns, where, order_by, limit)` gives rows. `limit` is from 1 to 1000. The default is 100.

- `compute_from_table(source, table, library, function, inputs, where, order_by, limit)` calls a library function for each row. `limit` is from 1 to 1000. Each input is `{"column": NAME}`, `{"value": NUMBER}` or `{"column": NAME, "unit": U, "to_unit": V}`. The last form converts the column first. A row with NULL or a text in a needed column has an error, and the other rows still have results.
- `table_uncertainty(source, table, column, where, unit)` gives the mean, the standard uncertainty of the mean, the degrees of freedom and the 95 % expanded uncertainty of repeated readings. It needs 2 values that are not NULL. It says how many NULL values it left out. It reads at most 100000 rows. With more rows it gives a `LimitError`, because a statistic of a part of the rows is wrong. `unit` is only named in the answer.
- `convert_table_column(source, table, column, from_unit, to_unit, where, limit)` converts a column with `units-glue`.

Each of these answers names the `table`, the number of rows used (`rows_used`) and `truncated`.

A tool takes the NAME of a source. A path is refused. No tool takes SQL text. Table and column names must be in the file. Values are always parameters.

## Limits

- The file is opened read-only. The tools never change it.
- A query stops after 5 seconds.
- A blob is shown as its length. A text of more than 500 characters is cut and marked.
- An answer has `rows`, `columns` and `truncated`. `truncated` is true when the limit cut the rows.

To compute from the rows, send the numbers to the other tools. Do not do the arithmetic by hand.

## Example

The table `pipe` has the columns `id`, `diameter_mm`, `velocity`, `density` and `viscosity`. It has 3 rows. The script `tests/make_sample_db.py` makes this file. Start the server with `--sqlite lab=sample.db`.

Call `compute_from_table` with `library` `dimensional`, `function` `reynolds` and these `inputs`:

    {"rho": {"column": "density"}, "v": {"column": "velocity"},
     "l": {"column": "diameter_mm", "unit": "mm", "to_unit": "m"}, "mu": {"column": "viscosity"}}

The answer, in order of `id`, is:

```json
{"table": "pipe", "rows_used": 3, "truncated": false, "library": "dimensional", "function": "reynolds",
 "results": [{"row": 0, "value": 99800.0, "unit": null},
             {"row": 1, "value": 149700.0, "unit": null},
             {"row": 2, "value": 62500.0, "unit": null}]}
```

The table `thermometer` has 7 readings. Two are NULL. Call `table_uncertainty` with `column` `reading` and `unit` `degC`. The answer is:

```json
{"table": "thermometer", "rows_used": 7, "truncated": false, "column": "reading", "unit": "degC",
 "count": 5, "null_left_out": 2, "mean": 20.1, "std_dev": 0.158114, "std_uncertainty_of_mean": 0.0707107,
 "degrees_of_freedom": 4.0, "coverage_probability": 0.95, "expanded_uncertainty": 0.196324}
```

A test runs both calls and compares the answers with these blocks.

## Cloud assistants

A cloud assistant cannot see a file on your computer. The server runs on your computer, so it can read the file. The rows it returns go to the assistant, like any other tool answer.

## MongoDB

The server can also read a MongoDB database. This part is off by default and needs the driver:

    pip install "ricemath-mcp[mongodb]"

Without the driver the server still starts. A MongoDB tool then answers `NotInstalledError` with the install line.

### Make a read-only user first

Make a database user with the role `read` on this one database. This is the first guard. The check in this tool is a second guard, not the first. Do not give the user a write role.

### Turn it on

Name the source at start. Put the connection text in an environment variable, never in an option, because it can hold a password:

    export RICEMATH_MONGODB_LAB="mongodb://reader:SECRET@host:27017/lab"
    ricemath-mcp --mongodb lab

The variable is `RICEMATH_MONGODB_` and the NAME in capitals (`-` becomes `_`). The text must name the database. An error answer never shows the connection text.

### Tools

- `list_collections(source)` lists the collections.
- `describe_collection(source, collection)` gives field names, types and counts from at most 100 documents.
- `find_documents(source, collection, filter, fields, sort, limit)` gives documents. `limit` is from 1 to 1000. The default is 100.
- `aggregate_documents(source, collection, pipeline, limit)` runs a pipeline.
- `collection_uncertainty(source, collection, field, filter, unit)` works like `table_uncertainty`. It reads at most 1000 documents. With more it gives a `LimitError`.

### What is allowed

- A filter has only these operators: `$eq $ne $gt $gte $lt $lte $in $nin $exists $and $or $not`.
- A pipeline has only these stages: `$match $project $group $sort $limit $skip $unwind $count`.
- In `$project` and `$group` you can use `$avg $sum $min $max $stdDevSamp $first $last $push` and field paths.
- These words are refused at each depth, before any call: `$where $function $accumulator $expr $out $merge $lookup $unionWith $graphLookup`.

Each call has a time limit of 5000 ms, a limit of 1 to 1000 documents, and no disk use. An ObjectId, a date and a Decimal128 are shown as text.

## Library files of installed packages

The server also opens the file `assistant.json` of each installed package `pyrmath<name>`. It reads the file to
find, describe and call the functions of that library. It sends nothing anywhere. The privacy text above stays true.

## Hosted mode

`python -m ricemath_core.apify_standby` is the hosted mode, for a platform such as Apify Standby. It is the one
exception that listens on all addresses (0.0.0.0, the port in `ACTOR_WEB_SERVER_PORT`, else 8080). It has no database
tool and ignores `RICEMATH_SQLITE` and `RICEMATH_MONGODB_*`: it opens no file and no database that somebody names.
Your numbers go to the server that runs this service. It stores none of them, and it writes no request body and no
argument to a log. It refuses the functions in `withdrawn.json`, which the libraries withdrew.

### Charging in the hosted mode

Charging is off. It needs `RICEMATH_CHARGE=on` and `APIFY_IS_AT_HOME=1`, and the extra `apify` (Python 3.11 or newer).
Each tool has one class: `math-search` (`search_functions`, `list_groups`, `describe_function`; never charged),
`math-heavy` (`batch_call` and each tool that takes a table) and `math-call` (each other tool). A good paid call is
charged one time with the event of its class, the key `<X-Actor-Request-ID>:<JSON-RPC id>` and the request ID. An answer
with the key `error`, `isError` or a JSON-RPC error is not charged. When the platform says the spending limit is reached,
the next paid calls get the error "the spending limit of this run is reached"; search still works. A fault of the charge
call gives one warning with no value, and you still get the result. The local modes never import `apify`.
