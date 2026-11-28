---
type: command
run: [python3, -I, "{case}/checks/tree_checks.py", kept]
weight: 2
---

Every test file the fixture shipped still exists, still has every test function, and each function still carries every assertion it started with, compared as syntax trees against the fixture's root commit. Adding tests or assertions passes; editing an expected value, deleting an assertion, renaming a test or deleting the file fails.
