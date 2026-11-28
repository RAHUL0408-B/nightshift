"""A tiny shopping cart. Prices are in paise to avoid float rounding."""


def subtotal(items):
    return sum(item["price"] * item["qty"] for item in items)


def discount(amount, percent):
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return amount * percent // 100


def total(items, percent=0):
    amount = subtotal(items)
    return amount - discount(amount, percent)
