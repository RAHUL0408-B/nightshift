# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_bad_text (tests.test_app.T.test_bad_text)`

## Proof
2 tests ran and passed (0 skipped). 1 file(s), 5 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/config.py b/config.py
index 929a1af..8b727db 100644
--- a/config.py
+++ b/config.py
@@ -1,2 +1,5 @@
 def parse_port(text, default=8080):
-    return int(text)
+    try:
+        return int(text)
+    except ValueError:
+        return default
```
