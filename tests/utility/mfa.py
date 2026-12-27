import pyotp
import time
import allure
from utility.sql_table_models import MfaConfiguration, User
from utility.assertions import assert_response
from system.api.pydantic_models import ApiUserManagementTokenPostResponse
from utility.utility import assert_valid_jwt

class MFA:
    def __init__(self, secret: str) -> None:
        self._totp = pyotp.TOTP(secret)
        self._interval_window: int | None = None    
        self._code: str | None = None

    def generate_mfa_code(self, wait_for_next_code: bool = True) -> str:
        now = time.time()
        interval_window = int(now // self._totp.interval)

        if wait_for_next_code and self._interval_window == interval_window:
            while self._interval_window == interval_window:
                now = time.time()
                time_remaining = self._totp.interval - (now % self._totp.interval)
                time.sleep(max(0.0, time_remaining) + 0.05)
                interval_window = int(time.time() // self._totp.interval)

        self._interval_window = interval_window
        code = self._totp.now()

        if len(code) != self._totp.digits or not code.isdigit():
            raise ValueError(f"Unexpected TOTP format: {code!r}")

        self._code = code
        return self._code


class MfaDbAssertions:
    def __init__(self, db_session):
        self.db_session = db_session

    @allure.step("Verify MFA enabled state in database: enabled={expected_enabled}")
    def assert_mfa_enabled(self, user_email: str, expected_enabled: bool) -> None:
        user = self.db_session.query(User).filter(User.username == user_email).first()
        assert user is not None, f"User not found in DB: {user_email}"

        enabled_count = (
            self.db_session.query(MfaConfiguration)
            .filter(MfaConfiguration.user_id == user.id, MfaConfiguration.enabled.is_(True))
            .count()
        )
        expected_count = 1 if expected_enabled else 0
        assert enabled_count == expected_count, (
            f"Expected enabled MFA count={expected_count} for user {user_email} (id={user.id}), "
            f"got {enabled_count}"
        )



@allure.step("Verify direct tokens are issued without MFA challenge")
def assert_direct_tokens_issued(auth_api_client, user_email: str, password: str) -> None:
    response_parsed = assert_response(
        auth_api_client.obtain_tokens(user_email, password),
        expected_status=200,
        schema=ApiUserManagementTokenPostResponse,
    )
    assert response_parsed.status is None
    assert response_parsed.temp_token is None
    assert response_parsed.expires_in is None
    assert_valid_jwt(response_parsed.access, "Access token")
    assert_valid_jwt(response_parsed.refresh, "Refresh token")



@allure.step("Verify MFA challenge is required on token obtain")
def assert_mfa_challenge_required(auth_api_client, user_email: str, password: str) -> None:
    response_parsed = assert_response(
        auth_api_client.obtain_tokens(user_email, password),
        expected_status=200,
        schema=ApiUserManagementTokenPostResponse,
    )
    assert response_parsed.status == "mfa_required", (
        f"Expected status 'mfa_required', got '{response_parsed.status}'"
    )
    assert isinstance(response_parsed.temp_token, str) and len(response_parsed.temp_token.split(":")) == 3, (
        "Invalid temp token format"
    )
    assert response_parsed.expires_in == 300