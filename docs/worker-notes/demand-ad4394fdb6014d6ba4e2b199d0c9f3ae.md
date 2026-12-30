# Worker notes: propose-libraries workflow
- Workflow `run: |` block already present on branch; test file tests/test_workflow_files.py exists.
- Gate error: ModuleNotFoundError yaml in the gate env (tools/make_env.sh does not install pyyaml).
- Plan: add pyyaml to make_env.sh pip list, check tests with system python yaml, add CHANGELOG line if missing, run ruff.
- pyyaml added to make_env.sh; tests/test_workflow_files.py: 5 passed (system python). Next: commit.
