# Worker notes: hosted mode (apify_standby)
- Plan: add withdrawn.py (flag + check, reads withdrawn.json), hook it in catalog.find_function/search/list and named_tools.register.
- Add apify_standby.py: ASGI wrapper around mcp.streamable_http_app, probe on GET /, request-id ContextVar.
- Hosted INSTRUCTIONS text replaced at start; no sqlite/mongo registration.
- Tests in tests/test_apify_standby.py; docs, AGENTS.md rule 5, CHANGELOG.
- 2026-12-26T22:37:27Z launcher: no commit for 60 s; 245 s elapsed. Files changed so far: AGENTS.md, CHANGELOG.md, docs/data-sources.md, docs/worker-notes/demand-8bc3cb0a340a48f5af8bcb3d5a0ec9af.md, python/ricemath_core/apify_standby.py, python/ricemath_core/calls.py, python/ricemath_core/catalog.py, python/ricemath_core/withdrawn.json, python/ricemath_core/withdrawn.py, tests/test_apify_standby.py.
