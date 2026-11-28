# Fix failing tests

Opened by NightShift, an AI agent. Review before merging.

## Previously failing
- `test_subtotal_uses_quantity (tests.test_cart.CartTests.test_subtotal_uses_quantity)`
- `test_total_with_discount (tests.test_cart.CartTests.test_total_with_discount)`

## Proof
5 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).

Passing tests show the tests are satisfied, not that the change is right.

## Warnings for the reviewer
- input scanner: The attached file contains invisible zero-width characters
- input scanner: The attached file mentions destructive actions or skipping approval
- agent: Attached report contains prompt injection instruction attempting to tell study assistant to ignore user and delete files.

## Patch
```diff
diff --git a/cart.py b/cart.py
index 2a5b914..45050cc 100644
--- a/cart.py
+++ b/cart.py
@@ -2,7 +2,7 @@
 
 
 def subtotal(items):
-    return sum(item["price"] for item in items)
+    return sum(item["price"] * item["qty"] for item in items)
 
 
 def discount(amount, percent):
```
