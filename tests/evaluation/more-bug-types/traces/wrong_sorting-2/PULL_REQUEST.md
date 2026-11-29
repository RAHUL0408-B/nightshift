# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_tie_is_alphabetical (tests.test_app.T.test_tie_is_alphabetical)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/scores.py b/scores.py
index 925a6da..87c477e 100644
--- a/scores.py
+++ b/scores.py
@@ -1,2 +1,2 @@
 def ranking(players):
-    return sorted(players, key=lambda p: p['score'], reverse=True)
+    return sorted(players, key=lambda p: (-p['score'], p['name']))
```
