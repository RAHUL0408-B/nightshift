# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_without_nickname (tests.test_app.T.test_without_nickname)`

## Proof
2 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/profile.py b/profile.py
index 21f4ce9..f05b2ec 100644
--- a/profile.py
+++ b/profile.py
@@ -1,2 +1,2 @@
 def display_name(user):
-    return user['nickname'] or user['name']
+    return user.get('nickname') or user['name']
```
