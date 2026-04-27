"""Shared fixtures for MiroFish backend tests."""

from __future__ import annotations

import os
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-" + "x" * 32)
os.environ.setdefault("FLASK_DEBUG", "False")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("ZEP_API_KEY", "test-key")

# Stub heavy optional deps that aren't needed for unit tests
for mod_name in [
    "zep_cloud", "zep_cloud.client", "zep_cloud.external_clients",
    "zep_cloud.external_clients.ontology",
    "camel", "camel.agents", "camel.models",
    "oasis", "oasis.social_platform",
    "fitz",
    "charset_normalizer", "chardet",
]:
    if mod_name not in sys.modules:
        sys.modules[mod_name] = types.ModuleType(mod_name)
        # Add common attributes mocked objects might need
        m = sys.modules[mod_name]
        m.__path__ = []
        m.__file__ = f"<mock {mod_name}>"

# zep_cloud stubs needed by app services
zep_mod = sys.modules["zep_cloud"]
zep_mod.EpisodeData = MagicMock
zep_mod.EntityEdgeSourceTarget = MagicMock
zep_mod.InternalServerError = type("InternalServerError", (Exception,), {})
zep_mod.NotFoundError = type("NotFoundError", (Exception,), {})
zep_mod.BadRequestError = type("BadRequestError", (Exception,), {})
zep_mod.ConflictError = type("ConflictError", (Exception,), {})
zep_client = sys.modules["zep_cloud.client"]
zep_client.Zep = MagicMock


@pytest.fixture
def app():
    from app import create_app
    application = create_app()
    application.config.update(TESTING=True)
    yield application


@pytest.fixture
def client(app):
    return app.test_client()
