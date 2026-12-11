"""Run the skill examples through PyMongo's BSON codec, without a server."""

from datetime import datetime, timezone
from pathlib import Path
import re

from bson import BSON
from bson.codec_options import CodecOptions
from bson.decimal128 import Decimal128
from bson.int64 import Int64
import pytest


SKILL = Path(__file__).resolve().parents[4] / "skills" / "data-modeling"


def example(rule):
    path = SKILL / f"{rule}.md"
    correct = path.read_text(encoding="utf-8").split("## Correct\n", 1)[1]
    blocks = re.findall(r"^```python\n(.*?)^```$", correct, re.MULTILINE | re.DOTALL)
    assert blocks, f"No Python example in {path}"
    scope = {}
    for code in blocks:
        exec(compile(code, str(path), "exec"), scope)
    return scope


def round_trip(doc):
    return BSON.encode(doc).decode(codec_options=CodecOptions(tz_aware=True))


def test_money_documents_and_update_operand():
    money = example("model-monetary-values")
    assert round_trip(money["payment"]) == {"amount": Decimal128("25.10"), "currency": "USD"}
    assert round_trip(money["debit"]) == {"$inc": {"amount": Decimal128("-2.05")}}
    minor = round_trip(money["minor_payment"])
    assert minor == {"amountMinor": 2510, "currency": "USD"}
    assert isinstance(minor["amountMinor"], Int64)  # even when the value fits in int32


def test_decimal_input_does_not_pass_through_double():
    amount = example("model-monetary-values")["decimal_amount"]
    text = "9007199254740993.01"  # float(text) loses both the units and the cents
    assert round_trip({"x": amount(text)})["x"] == Decimal128(text)
    with pytest.raises(TypeError):
        amount(25.10)
    with pytest.raises(ValueError):
        amount("NaN")


def test_event_and_range_bounds_are_bson_dates():
    dates = example("model-dates-bson-utc")
    instant = round_trip(dates["event"])["createdAt"]
    assert instant == datetime(2025, 2, 1, 4, 30, tzinfo=timezone.utc)
    assert round_trip(dates["february_utc"])["createdAt"] == {
        "$gte": datetime(2025, 2, 1, tzinfo=timezone.utc),
        "$lt": datetime(2025, 3, 1, tzinfo=timezone.utc),
    }


def test_offset_required_and_precision_is_milliseconds():
    utc_instant = example("model-dates-bson-utc")["utc_instant"]
    with pytest.raises(ValueError):
        utc_instant(datetime(2025, 1, 1))
    value = datetime.fromisoformat("2025-01-01T00:05:00.123999+05:30")
    assert round_trip({"x": utc_instant(value)})["x"] == datetime(
        2024, 12, 31, 18, 35, 0, 123000, tzinfo=timezone.utc
    )
