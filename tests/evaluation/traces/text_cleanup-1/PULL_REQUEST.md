# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_punctuation (tests.test_app.T.test_punctuation)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 5 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/slug.py b/slug.py
index 07a1b7e..0871110 100644
--- a/slug.py
+++ b/slug.py
@@ -1,2 +1,5 @@
+import re
+
+
 def slug(title):
-    return title.lower().replace(' ', '-')
+    return re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
```
