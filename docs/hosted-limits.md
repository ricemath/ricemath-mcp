# Hosted calculation limits

These limits apply to `python -m ricemath_core.apify_standby`.
Each calculation runs in one of two persistent worker processes. Workers use
Python's `spawn` start method. Search, list and describe run in the server.
The server starts both workers before it answers requests.

A calculation has 20 seconds. Set `RICEMATH_CALL_SECONDS` to an integer from
1 to 120 to change this limit. An invalid value uses 20 seconds.
The timer starts when a worker takes the call; time in the queue is separate.
A timeout kills the worker and starts a replacement. Its structured error says
`the calculation took more than N seconds; ask for less`.
A worker that stops unexpectedly returns a structured error with field `call`.
A cancelled calculation also causes its worker to be replaced.

At most eight calls can wait while two calls run. The next call gets
`busy, try again`, with field `waiting` and a limit of 8.
The probe and catalog queries can still run while calculations wait.

Before a calculation enters the queue, its arguments must contain at most
100000 numbers in total. Nested lists and objects count; booleans do not.
An excess returns a structured error with field `arguments` and limit name
`numbers`. Each tool also keeps its own smaller limits, such as 1000 batch rows.
The HTTP request body limit remains 1 MiB.

Each worker also has a memory limit. After its libraries load, the worker
caps its address space (`RLIMIT_AS`) at its present use plus
`RICEMATH_CALL_MEMORY_MB` megabytes. The default is 150 MB. An integer from
50 to 4000 is valid; any other value, such as `abc`, uses 150 MB. Where the
platform has no `resource` module, no cap is set.
A call that raises `MemoryError`, or a worker that dies during a call, returns
a structured error with field `call`, limit name `memory` and the text
`the calculation needs more than N MB of memory; ask for a smaller size`.
The worker is replaced, as after a timeout. The server and the other worker
keep running.

An answer must fit in 1048576 bytes (1 MiB) of UTF-8 JSON. The worker checks
this before it sends the answer to the server. The count includes MCP tool
content and structured content, when present. An excess returns a structured
error with field `answer` and the byte limit. HTTP headers and the outer
JSON-RPC envelope are outside this count.

## Measurements

A Linux run on 2026-12-26 used Python 3.14.4 and all four packages installed in
the test environment: `pyrmathdimensional`, `pyrmathgum`, `pyrmathuncertain` and
`pyrmathunitsglue`. Each package was loaded in the server and both workers.

| Resident memory | KiB | MiB |
| --- | ---: | ---: |
| Server | 88232 | 86.2 |
| Worker 1 | 88532 | 86.5 |
| Worker 2 | 88508 | 86.4 |
| Sum | 265272 | 259.1 |

This is a loaded server baseline without an HTTP listener. RSS includes shared
pages in each process, so the sum can count a shared page more than once.
It excludes the small multiprocessing resource tracker. It is not a peak
memory measurement or a container memory limit.

After four warmup calls, 100 small `convert_units` calls (metres to metres)
had these median times. Both paths include MCP result conversion.

| Path | Median |
| --- | ---: |
| Direct call | 115.3 microseconds |
| Worker call | 611.1 microseconds |
| Added worker time | 495.8 microseconds (0.496 milliseconds) |

The worker time includes pipe transfer and scheduling. It excludes HTTP,
queue waiting and worker startup. These measurements describe this run;
other platforms and installed packages can change them.

To repeat from the repository root, use the gate's Python environment:

```sh
PYTHONPATH=python "$RICEMATH_MCP_ENV/bin/python" docs/measure-hosted-workers.py
```

The measurement script prints to standard output and stores no request data.
The worker fault tests use a private callable hook, never catalog entries.
The focused worker and hosted HTTP tests ran in less than one minute together.

## Size limits of slow functions

The file `python/ricemath_core/call_limits.toml` lists inputs of slow functions
with their largest permitted value. A limit is on a number, or on the length of
a list. The hosted mode checks it before a call goes to a worker, and for each
row of `batch_call`. A call over a limit gets a `LimitError` that names the
input, the permitted value and the given value. It is not charged. The local
modes do not use the file. `describe_function` shows the limits in the hosted
mode. For packages that the test environment lacks, the value is careful and the
reason says so.

Measure again with `python tools/measure_calls.py`. It prints the functions
with no limit entry that took more than 5 seconds. The gate does not run it.

## Platform limits

A hosted request must give its first answer in 5 minutes. Our limit of 20
seconds is far below that.
