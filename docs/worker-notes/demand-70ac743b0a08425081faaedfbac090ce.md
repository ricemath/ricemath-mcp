# Worker notes: RMCP-BATCH-CALL-WITH-A-ROW-LIMIT

- Plan: batch.py, the batch CLI and the tests already exist on this branch. Move the root commit-message file into docs/, then run the gate and fix what it reports.
- Post-check finding: new root file .git-msg-batch.txt. Fix: copy it to docs/ and remove the root copy with one literal rm.
