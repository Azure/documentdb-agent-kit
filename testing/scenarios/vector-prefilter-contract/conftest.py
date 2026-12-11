"""Vector rule contracts are offline; never request a live container."""

import pytest


@pytest.fixture(scope="session", autouse=True)
def require_container():
    """Override the shared fixture, including older autouse versions."""
    return None
