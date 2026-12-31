import pytest
from utility.utility import load_env_files
# Fixtures are loaded at top-level via tests/conftest.py


def pytest_runtest_setup(item: pytest.Item) -> None:
    markers = sorted({marker.name for marker in item.iter_markers()})
    item.user_properties.append(("markers", ",".join(markers)))


# Pytest hook to add CLI options
def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--api-base-url",
        action="store",
        default=None,
        help="Base URL for API tests (overrides TEST_API_BASE_URL)",
    )
    parser.addoption(
        "--use-mock-client",
        action="store_true",
        default=False,
        help="Force mock client")
    
    parser.addoption(
        "--api-admin-username",
        action="store",
        default=None,
        help="Admin username for API tests (overrides TEST_API_ADMIN_USERNAME)",
    )
    parser.addoption(
        "--api-admin-password",
        action="store",
        default=None,
        help="Admin password for API tests (overrides TEST_API_ADMIN_PASSWORD)",
    )

    parser.addoption(
        "--ui-browser",
        action="store",
        default=None,
        help="Browser for UI tests (chrome|firefox), overrides UI_BROWSER env",
    )

    parser.addoption(
        "--ui-headless",
        action="store",
        default=None,
        help="Run UI tests headless (true|false), overrides UI_HEADLESS env",
    )

    parser.addoption(
        "--ui-base-url",
        action="store",
        default=None,
        help="Base URL for UI tests (overrides TEST_UI_BASE_URL)",
    )

    parser.addoption(
        "--api-mailpit-host",
        action="store",
        default=None,
        help="Base URL for UI tests (overrides MAILPIT_HOST)",
    )

    parser.addoption(
        "--mobile",
        action="store",
        default=None,
        help="Option to run tests for mobile devices (true|false)",
    )

    parser.addoption(
        "--vusers",
        action="store",
        default=None,
        help="Set number of concurrent virtual users (overrides VUSERS)",
    )

    parser.addoption(
        "--rampup",
        action="store",
        default=None,
        help="Set duration required to reach the target concurrency level (overrides RAMPUP)",
    )

    parser.addoption(
        "--holdfor",
        action="store",
        default=None,
        help="Set duration for which the target load is sustained(overrides HOLDFOR)",
    )

    parser.addoption(
        "--postgres_db",
        action="store",
        default=None,
        help="Postgres database name (overrides POSTGRES_DB)",
    )

    parser.addoption(
        "--postgres_user",
        action="store",
        default=None,
        help="Postgres database user name (overrides POSTGRES_USER)",
    )

    parser.addoption(
        "--postgres_password",
        action="store",
        default=None,
        help="Postgres database password (overrides POSTGRES_PASSWORD)",
    )

    parser.addoption(
        "--mock_oauth2_server_url",
        action="store",
        default=None,
        help="MOCK OAuth2 Server url (overrides MOCK_OAUTH2_SERVER_URL)",
    )

    parser.addoption(
        "--postgres-host",
        action="store",
        default=None,
        help="Postgres host url (overrides POSTGRES_HOST)",
    )

    parser.addoption(
        "--postgres-port",
        action="store",
        default=None,
        help="Postgres port (overrides POSTGRES_PORT)",
    )



# Load env files before fixtures run.
load_env_files()

# Register shared fixtures for the entire test suite.
pytest_plugins = ["fixtures.shared_fixtures"]

