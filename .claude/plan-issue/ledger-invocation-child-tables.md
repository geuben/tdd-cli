- A new table whose rows reference `invocation(id)` (like `failure_detail`, or #354's
  `suite_time`) breaks every test that deletes `invocation` rows by hand once production
  writes child rows for them: `sqlite3.IntegrityError: FOREIGN KEY constraint failed`. Find them
  with `grep -rn "DELETE FROM invocation" tests src`, and give the cycle that starts writing the
  rows a `modifies_tests` entry that deletes the child rows first. Rows a test inserted itself
  have no children and are safe (#354: one test broke, `tests/test_suite_scope.py`).
