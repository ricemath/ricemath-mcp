# Worker notes: RMCP-BATCH-CALL-WITH-A-ROW-LIMIT (post-check fix)

- Plan: fix the four post-check findings only. Add the pyright ignore comments that the other test files use for ricemath_core and pytest_bdd imports.
- Plan: reuse tests/test_tools_generic.py::error_of instead of the copy in tests/test_batch.py.
- Plan: replace dict(GOOD) with GOOD.copy() (refurb FURB123).
- Plan: move the root commit-message file out of the repo root, then run tools/gate.sh.
