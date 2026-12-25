Plan: add python/ricemath_core/formula.py (safe AST walker), tools uncertainty_propagate and dimensionless_number in measure.py/server.py.
Why: propagate_uncertainty only has five fixed expressions.
Tests in tests/test_formula.py; two examples in docs/ai-assistants.md; CHANGELOG line.
- Start: read AGENTS.md, server.py, measure.py. Next: look at uncertain and dimensional APIs.
- Found: derivative on correlated values is mixed, so sensitivities come from an independent second evaluation. Exact inputs are built outside correlated_values.
- Wrote code, tests, docs, changelog. tools/gate.sh: 153 passed, GATE GREEN. Committing.
