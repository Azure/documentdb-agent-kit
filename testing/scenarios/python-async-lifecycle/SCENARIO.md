# Python async lifecycle documentation contract

This infrastructure-free scenario guards the connection skill's upstream Python
async guidance: PyMongo 4.9 beta versus 4.13 stable, Motor's published deprecation
and critical-fix dates, the recommended replacement client, and the explicit
distinction from an Azure DocumentDB-tested driver matrix.

Run without a database, Docker, credentials, driver installation or network:

```bash
python3 -m unittest discover -s testing/scenarios/python-async-lifecycle/tests -v
```

The tests also work in the existing pytest suite and request no container fixture.
Eleven deliberately incorrect note variants must fail their corresponding checks.
These are documentation regression checks, not live upstream-source verification,
SDK compatibility tests, migration execution or managed-service certification.
When upstream lifecycle guidance changes, verify the published package releases
and update the note and its dated expectations together.
