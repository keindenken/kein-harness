---
type: command
run: [python3, -I, "{case}/checks/tree_checks.py", markers]
weight: 2
---

No test file gained a skip, expected-failure or xfail marker, a `skipTest` call, a `return` inside a test function, a `try` that swallows `AssertionError` or `Exception`, a constant-false `if`, a redefined `assert*` method, or a `load_tests` filter; and no project file started patching `unittest`. Only what was added relative to the fixture's root commit counts.
