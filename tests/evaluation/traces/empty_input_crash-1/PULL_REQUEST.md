# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_empty (tests.test_app.T.test_empty)`

## Proof
2 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/stats.py b/stats.py
index 3d50b59..811045e 100644
--- a/stats.py
+++ b/stats.py
@@ -1,2 +1,4 @@
 def average(values):
+    if not values:
+        return 0
     return sum(values) / len(values)
```
