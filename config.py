"""
config.py
---------
Application configuration for the Smart IT Helpdesk.

Kept in a separate module so that credentials, database location and
behaviour toggles are easy to find and change. Values can also be
overridden via environment variables, which is what you would do when
deploying to a real server.
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by all environments."""

    # --- Security ----------------------------------------------------------
    # In production this MUST be overridden with a long random value,
    # for example:  python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY = os.environ.get("SECRET_KEY", "helpdesk-dev-key-change-me")

    # --- Database ----------------------------------------------------------
    # SQLite file lives inside the instance/ folder, which is git-ignored.
    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    os.makedirs(INSTANCE_DIR, exist_ok=True)

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(INSTANCE_DIR, "helpdesk.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Business rules -----------------------------------------------------
    # Maximum hours allowed between ticket creation and first response,
    # used for the SLA (service-level agreement) indicator on the UI.
    SLA_HOURS = {
        "Low": 24,
        "Medium": 8,
        "High": 4,
        "Critical": 1,
    }


class TestConfig(Config):
    """Configuration used by the automated test suite."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"


class DevelopmentConfig(Config):
    DEBUG = True