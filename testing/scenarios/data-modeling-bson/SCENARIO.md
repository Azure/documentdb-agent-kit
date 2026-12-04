# Scenario: data-modeling BSON examples (offline)

> **Fixed scenario.** Do not edit the assertions, or the Python examples in the
> rules, just to make a failing test pass. Investigate whether a failure is a bug
> or an intended behavior change, then update the implementation or contract
> deliberately.

## Goal

Guard the executable Python examples in two data-modeling rules against
regressions by running them through PyMongo's BSON codec. The tests extract the
Python code blocks under each rule's `Correct` section rather than maintain a
second copy of the examples.

| Rule | What the tests check |
|------|----------------------|
| [`model-monetary-values`](../../../skills/data-modeling/model-monetary-values.md) | Amounts encode as Decimal128 directly from decimal strings, including a value beyond binary floating-point precision; the `$inc` operand is Decimal128; minor units retain the BSON 64-bit `long` type even when the value fits in 32 bits. Representative invalid inputs — a float and the string `"NaN"` — are rejected. |
| [`model-dates-bson-utc`](../../../skills/data-modeling/model-dates-bson-utc.md) | Offset-aware times convert to the expected UTC instant, including a date rollover; a naive datetime is rejected; range bounds encode as BSON dates with `$gte`/`$lt`; a sub-millisecond example loses its extra precision in the BSON round trip. |

## Not covered

No database is involved. These tests check BSON encoding and the documented
Python examples, not server-side `$inc` execution or date-range query results.
Local DocumentDB integration tests would cover only the tested local engine and
version; managed Azure DocumentDB (with MongoDB compatibility) behavior requires
separate, authorized verification against that service. Neither is run here.

The invalid-input cases are representative, not exhaustive. These tests do not
establish financial application correctness, currency-conversion policy, or that
an agent selected or followed these rules.

## Run

From the repository root, using a Python virtual environment:

```bash
cd testing
python -m pip install -r requirements.txt
python -m pytest scenarios/data-modeling-bson
```

The requirements pin `pymongo==4.18.3` for its BSON codec. Installing dependencies
can require network access; the four test methods themselves do not require a
database, Docker, credentials, or network access and do not request the shared
`require_container` fixture.
