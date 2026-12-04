# model-monetary-values

**Category:** Data Modeling · **Priority:** HIGH

## Why it matters

Binary floating point cannot represent many decimal amounts exactly. Choose one representation per field: Decimal128 for decimal amounts, or a BSON `long` for integer minor units. Store the currency with either; don't sum across currencies without an explicit conversion.

## Incorrect

`{"amount": float("25.10"), "currency": "USD"}` writes a BSON double. Converting that double to decimal later cannot recover digits already lost.

## Correct

With PyMongo, construct Decimal128 directly from a decimal string. When updating a balance, match the account and its currency and use a Decimal128 `$inc` operand:

```python
from bson.decimal128 import Decimal128
from bson.int64 import Int64

def decimal_amount(text: str) -> Decimal128:
    if not isinstance(text, str):
        raise TypeError("Expected a decimal string")
    amount = Decimal128(text)
    if not amount.to_decimal().is_finite():
        raise ValueError("Money must be finite")
    return amount

payment = {"amount": decimal_amount("25.10"), "currency": "USD"}
debit = {"$inc": {"amount": decimal_amount("-2.05")}}  # for a USD balance

# Alternative representation: the input is already an integer count of cents.
minor_payment = {"amountMinor": Int64(2510), "currency": "USD"}
```

For minor units, use the currency's scale: 2510 represents 25.10 USD but 2510 JPY. Don't compute cents by multiplying a float by 100. Check the signed 64-bit range before writing a `long`. At a JSON boundary, return decimal amounts as strings; send minor units as integers only if the consumer can represent them exactly.

## References

- [Model Monetary Data (MongoDB)](https://www.mongodb.com/docs/manual/tutorial/model-monetary-data/)
- [PyMongo Decimal128](https://pymongo.readthedocs.io/en/stable/api/bson/decimal128.html)
- [ISO 4217 currency codes and minor units (SIX, XML)](https://www.six-group.com/dam/download/financial-information/data-center/iso-currrency/lists/list-one.xml)
