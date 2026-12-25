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

A tool takes the NAME of a source. A path is refused. No tool takes SQL text. Table and column names must be in the file. Values are always parameters.

## Limits

- The file is opened read-only. The tools never change it.
- A query stops after 5 seconds.
- A blob is shown as its length. A text of more than 500 characters is cut and marked.
- An answer has `rows`, `columns` and `truncated`. `truncated` is true when the limit cut the rows.

To compute from the rows, send the numbers to the other tools. Do not do the arithmetic by hand.

## Cloud assistants

A cloud assistant cannot see a file on your computer. The server runs on your computer, so it can read the file. The rows it returns go to the assistant, like any other tool answer.
