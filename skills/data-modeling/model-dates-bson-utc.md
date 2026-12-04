# model-dates-bson-utc

**Category:** Data Modeling · **Priority:** MEDIUM

## Why it matters

An event time identifies an instant. BSON `Date` stores UTC milliseconds since the Unix epoch, not the original time zone or a formatted string. If the original zone matters for display or reporting, store its identifier separately.

## Incorrect

`{"createdAt": "2025-01-31T23:30:00-05:00"}` stores text. Two strings can describe the same instant with different offsets and sort differently. A naive local `datetime` is also ambiguous: PyMongo treats it as UTC rather than converting it from local time.

## Correct

Pass PyMongo a time-zone-aware `datetime`, not its `.isoformat()` string. For ranges, use BSON dates at both ends and a half-open interval (`$gte` start, `$lt` end) so adjacent windows do not double-count their boundary:

```python
from datetime import datetime, timezone

def utc_instant(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("Event time needs a UTC offset")
    return value.astimezone(timezone.utc)

event = {"createdAt": utc_instant(datetime.fromisoformat("2025-01-31T23:30:00-05:00"))}
february_utc = {"createdAt": {
    "$gte": datetime(2025, 2, 1, tzinfo=timezone.utc),
    "$lt": datetime(2025, 3, 1, tzinfo=timezone.utc),
}}
```

That January 31 event falls in February in UTC. For the current instant, use `datetime.now(timezone.utc)`. PyMongo reads dates as naive UTC by default; use `CodecOptions(tz_aware=True)` when the reader expects aware datetimes. Sub-millisecond precision does not survive a BSON date round trip.

## References

- [BSON specification: UTC datetime](https://bsonspec.org/spec.html)
- [Dates and Times in PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/data-formats/dates-and-times/)
- [Azure DocumentDB (with MongoDB compatibility) query language support](https://learn.microsoft.com/en-us/azure/documentdb/compatibility-query-language)
