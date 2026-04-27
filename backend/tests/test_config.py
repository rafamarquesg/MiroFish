"""Configuration tests."""

import os


def test_secret_key_not_default_fallback(app):
    assert app.config["SECRET_KEY"] != "mirofish-secret-key"
    assert len(app.config["SECRET_KEY"]) >= 32


def test_debug_disabled_by_default(app):
    assert app.config["DEBUG"] is False


def test_cors_origins_is_list(app):
    origins = app.config["CORS_ORIGINS"]
    assert isinstance(origins, list)
    assert all(isinstance(o, str) for o in origins)
    assert "*" not in origins


def test_ratelimit_default_configured(app):
    assert app.config.get("RATELIMIT_DEFAULT")
