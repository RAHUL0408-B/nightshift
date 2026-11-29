# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_text_prices (tests.test_app.T.test_text_prices)`

## Proof
1 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- none

## Patch
```diff
diff --git a/billing.py b/billing.py
index aa11c87..64efa95 100644
--- a/billing.py
+++ b/billing.py
@@ -1,2 +1,2 @@
 def total(prices):
-    return sum(prices)
+    return sum(int(p) for p in prices)
```
