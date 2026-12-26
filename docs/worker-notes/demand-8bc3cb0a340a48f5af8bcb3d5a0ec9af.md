# Worker notes: hosted mode (apify_standby)
- Plan: add withdrawn.py (flag + check, reads withdrawn.json), hook it in catalog.find_function/search/list and named_tools.register.
- Add apify_standby.py: ASGI wrapper around mcp.streamable_http_app, probe on GET /, request-id ContextVar.
- Hosted INSTRUCTIONS text replaced at start; no sqlite/mongo registration.
- Tests in tests/test_apify_standby.py; docs, AGENTS.md rule 5, CHANGELOG.
