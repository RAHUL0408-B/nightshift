# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_next_month (tests.test_app.T.test_next_month)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 5 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/calendar_tools.py b/calendar_tools.py
index b9bc058..e556446 100644
--- a/calendar_tools.py
+++ b/calendar_tools.py
@@ -1,2 +1,5 @@
+from datetime import date
+
+
 def days_between(start, end):
-    return int(end[-2:]) - int(start[-2:])
+    return (date.fromisoformat(end) - date.fromisoformat(start)).days
```
