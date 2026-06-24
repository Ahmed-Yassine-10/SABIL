"""Test configuration.

Force the deterministic path during tests: the engine's classification is rule-based and
must be evaluated without live (slow, non-deterministic) LLM calls. We blank the Gemini key
before the app settings are first read, so synthesis falls back to the deterministic summary.
"""

import os

# Disable BOTH LLM providers so tests stay deterministic and offline (Groq is the failover).
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""

# Clear any cached settings/clients in case they were initialised on import.
from app.config import get_settings  # noqa: E402
from app.llm import client  # noqa: E402

get_settings.cache_clear()
client._client.cache_clear()

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client():
    """A TestClient inside the lifespan context so startup (table creation) runs."""
    from app.main import app

    with TestClient(app) as c:
        yield c
