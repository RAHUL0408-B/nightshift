# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_boundary (tests.test_app.T.test_boundary)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/shipping.py b/shipping.py
index 6f317e1..bfc6e2e 100644
--- a/shipping.py
+++ b/shipping.py
@@ -3,4 +3,4 @@ FEE = 40
 
 
 def shipping(amount):
-    return 0 if amount > FREE_FROM else FEE
+    return 0 if amount >= FREE_FROM else FEE
```
