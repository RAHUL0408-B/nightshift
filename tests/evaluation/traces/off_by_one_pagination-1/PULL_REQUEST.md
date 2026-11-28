# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_first (tests.test_app.T.test_first)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/pages.py b/pages.py
index b6e6e58..d1e3d1f 100644
--- a/pages.py
+++ b/pages.py
@@ -1,3 +1,3 @@
 def page(items, number, size):
-    start = number * size
+    start = (number - 1) * size
     return items[start:start + size]
```
