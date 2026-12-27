"""Shared pytest fixtures used across API, database, email, and MFA test suites."""

import os
import pytest
from typing import Dict
from sqlalchemy.engine import URL
from system.api.api_clients.api_client_auth_user import ApiClientAuthUser
from system.api.api_clients.api_client_auth_admin import ApiClientAuthAdmin
from system.api.api_clients.api_client_base import ApiClient, MockApiClient
from utility.utility import get_option_env, fetch_and_validate_tokens
from utility.factories import UserData, AbonamentType
from utility.emails import get_activation_token_from_email_body, clear_emails_mailpit
from utility.db_manager import DatabaseManager
from utility.mfa import MFA
from utility.mfa import MfaDbAssertions
from stubs_mocks.mock_oauth2_server import MockOAuth2Server


@pytest.fixture(scope="session")
def api_client(request, api_base_url):  # api_base_url from your existing fixture
    """Return a real or mocked ApiClient depending on CLI flags or markers."""
    use_mock = request.config.getoption("--use-mock-client") or request.node.get_closest_marker("mock")
    if use_mock:
        mocker = request.getfixturevalue("requests_mock")  # only attach mock adapter when requested
        yield MockApiClient(api_base_url, mocker)
    else:
        yield ApiClient(api_base_url)
    # Teardown, cleanup


@pytest.fixture(scope="session")
def auth_api_client_admin(api_base_url, valid_credentials_admin):
    """Return a standalone client configured with admin tokens."""
    client = ApiClientAuthAdmin(base_url=api_base_url)
    client.set_api_tokens(fetch_and_validate_tokens(client=client, credentials=valid_credentials_admin))
    yield client
    # Teardown, cleanup

@pytest.fixture(scope="function")
def auth_api_client(api_base_url, new_user_account):
    """Return a standalone API client configured with authenticated user tokens."""
    client = ApiClientAuthUser(base_url=api_base_url)
    user_credentials = {
        "username": new_user_account.get("email"),
        "password": new_user_account.get("password")
    }
    client.set_api_tokens(fetch_and_validate_tokens(client=client, credentials=user_credentials))
    yield client
    # Teardown, cleanup


@pytest.fixture(scope="function")
def no_auth_api_client(api_base_url, new_user_account):
    """Return a standalone API client without authentication."""
    client = ApiClientAuthUser(base_url=api_base_url)
    yield client
    # Teardown, cleanup


@pytest.fixture(scope="session")
def clean_mailpit(pytestconfig: pytest.Config):
    """Clear all Mailpit messages at the start and end of the test session."""
    mailpit_host = get_option_env(pytestconfig, "--api-mailpit-host", "MAILPIT_HOST")
    clear_emails_mailpit(mailpit_host)
    yield
    clear_emails_mailpit(mailpit_host)

@pytest.fixture(scope="function")
def registered_user(api_client):
    """Register and return a new unactivated test user."""
    user_data = UserData(abonament=AbonamentType.TEST)
    response = api_client.api_register_user(**user_data.data)
    assert response.status_code == 201, f"Failed to register user: {response.text}"
    return user_data.data


@pytest.fixture(scope="function")
def activated_user(api_client, registered_user):
    """Activate a registered test user and return its account data."""
    user_email = registered_user.get("email")
    # Get activation token from Email (Mailpit)
    activation_token = get_activation_token_from_email_body(user_email)
    response = api_client.api_activate_user(activation_token)
    assert response.status_code == 302, f"Failed to activate user: {response.text}"
    return registered_user


@pytest.fixture(scope="function")
def activated_user_reset_password(api_client, activated_user):
    """Request a password reset for an activated test user."""
    user_email = activated_user.get("email")
    response = api_client.api_password_reset(user_email)
    assert response.status_code == 200, f"Failed to reset password: {response.text}"
    return activated_user

@pytest.fixture(scope="function")
def new_user_account(activated_user, auth_api_client_admin):
    """Provide an activated test account and delete it after the test."""
    yield activated_user
    # Cleanup - remove user
    response = auth_api_client_admin.api_delete_user(activated_user.get("email"))
    assert response.status_code == 200, f"Failed to delete user: {response.text}"


@pytest.fixture(scope="function")
def new_user_account_with_mfa_enable(auth_api_client, new_user_account):
    """Enable MFA for a test user and yield the account data with its MFA generator."""
    password = new_user_account.get("password")
    data = {"password": password}
    response = auth_api_client.mfa_setup(data)
    assert response.status_code == 200, f"Failed setup mfa: {response.text}"
    secret = response.json().get('secret')
    mfa_generator = MFA(secret)
    totp_code = mfa_generator.generate_mfa_code()
    response_verify = auth_api_client.mfa_verify_authorized(totp_code).json()
    assert response_verify.get("mfa_enabled")
    auth_api_client.set_api_tokens(api_tokens=response_verify)
    yield new_user_account, mfa_generator


@pytest.fixture(scope="session")
def db_manager(pytestconfig: pytest.Config):
    """Create and yield a PostgreSQL database manager for the test session."""
    postgres_db = get_option_env(pytestconfig, "--postgres_db", "POSTGRES_DB")
    postgres_user = get_option_env(pytestconfig, "--postgres_user", "POSTGRES_USER")
    postgres_password = get_option_env(pytestconfig, "--postgres_password", "POSTGRES_PASSWORD")
    db_url = URL.create(
        "postgresql+psycopg",
        username=postgres_user,
        password=postgres_password,
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=postgres_db,
    )
    db_manager_obj = DatabaseManager(db_url=db_url)
    yield db_manager_obj
    # cleanup
    db_manager_obj.close()

@pytest.fixture(scope="function")
def db_session(db_manager):
    """Create a database session and close it after the test."""
    session_factory = db_manager.get_session_factory()
    session = session_factory()
    yield session
    # Clean up
    session.close()


# def _mock_oauth2_server_url():
#     return os.getenv("MOCK_OAUTH2_SERVER_URL", "http://localhost:8090").rstrip("/")


@pytest.fixture
def google_oidc_stub(pytestconfig):
    """Start and yield a mock OAuth2/OIDC server for authentication tests."""
    mock_oauth2_server_url = get_option_env(pytestconfig, "--mock_oauth2_server_url", "MOCK_OAUTH2_SERVER_URL")
    stub = MockOAuth2Server(mock_oauth2_server_url)
    try:
        yield stub
    finally:
        stub.close()



@pytest.fixture
def mfa_db(db_session) -> MfaDbAssertions:
    """Provide MFA database assertions bound to the current database session."""
    return MfaDbAssertions(db_session)


@pytest.fixture(scope="session")
def api_base_url(pytestconfig: pytest.Config) -> str:
    """Resolve API base URL from CLI options or TEST_API_BASE_URL env variable."""
    return get_option_env(pytestconfig, "--api-base-url", "TEST_API_BASE_URL")


@pytest.fixture(scope="session")
def valid_credentials_admin(pytestconfig: pytest.Config) -> Dict[str, str]:
    """Load admin credentials from CLI options or environment variables."""
    return {
        "username": get_option_env(pytestconfig, "--api-admin-username", "TEST_API_ADMIN_USERNAME"),
        "password": get_option_env(pytestconfig, "--api-admin-password", "TEST_API_ADMIN_PASSWORD"),
    }









