# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_total (tests.test_app.T.test_total)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/durations.py b/durations.py
index 9b9a678..5b07def 100644
--- a/durations.py
+++ b/durations.py
@@ -1,4 +1,4 @@
-UNITS = {'s': 1, 'm': 100, 'h': 3600}
+UNITS = {'s': 1, 'm': 60, 'h': 3600}
 
 
 def seconds(text):
```
