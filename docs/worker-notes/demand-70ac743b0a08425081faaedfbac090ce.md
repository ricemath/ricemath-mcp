# Worker notes: RMCP-BATCH-CALL-WITH-A-ROW-LIMIT

- Plan: add python/ricemath_core/batch.py with batch_call (row limit 1..1000, total numbers 100000, shared inputs, per-row errors).
- Reuse call_function from calls.py for each row; keep order.
- Add CLI `batch` subcommand in cli.py that reads a named CSV and writes CSV to stdout; exit 1 on row error.
- Tests: tests/test_batch.py plus tests/features/batch.feature and tests/test_bdd_batch.py.
- Run tools/gate.sh at the end.
- Done: batch.py, CLI batch, MCP batch_call, tests (pytest + feature), docs, changelog. Focused tests pass; gate GREEN with 170 tests.
- Last: commit the work, then stop.
