# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_separate_calls (tests.test_app.T.test_separate_calls)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 3 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/tags.py b/tags.py
index 1b096d3..1752c66 100644
--- a/tags.py
+++ b/tags.py
@@ -1,3 +1,4 @@
-def add_tag(tag, tags=[]):
+def add_tag(tag, tags=None):
+    tags = [] if tags is None else tags
     tags.append(tag)
     return tags
```
