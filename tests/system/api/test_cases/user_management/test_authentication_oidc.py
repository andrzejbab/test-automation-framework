from urllib.parse import parse_qs, urlparse

import allure
import pytest

from system.api.constants import OIDC_GOOGLE_CODE_EXCHANGE_INVALID_EXPIRED_MSG, OIDC_GOOGLE_CODE_EXCHANGE_REQUIRED_MSG
from system.api.custom_pydantic_models import AuthenticationMfaVerifyResponse
from system.api.pydantic_models import (
    GoogleLoginError,
    GoogleLoginSuccess,
    GoogleLoginSuccessStatusEnum,
)
from utility.assertions import assert_response
from utility.oidc import GoogleOidcFlow, assert_google_error_redirect
from utility.utility import assert_valid_jwt





@allure.epic("User Management")
@allure.feature("Authentication Google OIDC")
@pytest.mark.system_integration
@pytest.mark.functional
class TestAuthenticationOIDC:

    @pytest.mark.smoke
    @allure.story("A registered user can sign in with Google OIDC")
    def test_google_oidc_login_returns_tokens(
        self,
        api_client,
        new_user_account,
        google_oidc_stub,
    ):
        with allure.step("Complete Google OIDC login and verify issued tokens"):
            username = new_user_account["email"]
        login_code = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=username,
        ).obtain_login_code()

        response = api_client.auth_google_exchange(code=login_code)
        login = assert_response(
            response,
            expected_status=200,
            schema=GoogleLoginSuccess,
        )

        assert_valid_jwt(login.access, "access")
        assert_valid_jwt(login.refresh, "refresh")
        assert login.username == username


    @pytest.mark.regression
    @allure.story("A Google login code cannot be redeemed more than once")
    def test_google_oidc_login_code_cannot_be_reused(
        self,
        api_client,
        new_user_account,
        google_oidc_stub,
    ):
        with allure.step("Verify an OIDC authorization code cannot be reused"):
            login_code = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=new_user_account["email"],
        ).obtain_login_code()

        first_response = api_client.auth_google_exchange(code=login_code)
        assert_response(
            first_response,
            expected_status=200,
            schema=GoogleLoginSuccess,
        )

        replay_response = api_client.auth_google_exchange(code=login_code)
        replay = assert_response(
            replay_response,
            expected_status=400,
            schema=GoogleLoginError,
        )
        assert replay.detail == OIDC_GOOGLE_CODE_EXCHANGE_INVALID_EXPIRED_MSG


    @pytest.mark.regression
    @allure.story("A callback with an invalid state is rejected")
    def test_google_oidc_callback_rejects_invalid_state(
        self,
        api_client,
        new_user_account,
        google_oidc_stub,
    ):
        with allure.step("Verify an OIDC callback rejects an invalid state"):
            flow = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=new_user_account["email"],
        )
        authorization_query = flow.start_authorization()
        state = authorization_query["state"][0]

        response = api_client.auth_google_callback(
            state=f"invalid-{state}",
            code="invalid-provider-code",
        )

        assert_google_error_redirect(response)


    @pytest.mark.regression
    @allure.story("An invalid provider authorization code is rejected")
    def test_google_oidc_callback_rejects_invalid_provider_code(
        self,
        api_client,
        new_user_account,
        google_oidc_stub,
    ):
        with allure.step("Verify an OIDC callback rejects an invalid provider code"):
            flow = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=new_user_account["email"],
        )
        authorization_query = flow.start_authorization()

        response = api_client.auth_google_callback(
            state=authorization_query["state"][0],
            code="invalid-provider-code",
        )

        assert_google_error_redirect(response)


    @pytest.mark.regression
    @allure.story("A user who denies Google consent is returned to login with an error")
    def test_google_oidc_callback_handles_provider_denial(
        self,
        api_client,
        new_user_account,
        google_oidc_stub,
    ):
        with allure.step("Verify an OIDC callback handles provider denial"):
            flow = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=new_user_account["email"],
        )
        authorization_query = flow.start_authorization()

        response = api_client.auth_google_callback(
            state=authorization_query["state"][0],
            error="access_denied",
        )

        assert_google_error_redirect(response)


    @pytest.mark.regression
    @allure.story("A Google identity without an eligible local account is rejected")
    def test_google_oidc_callback_rejects_not_activated_account(
        self,
        api_client,
        registered_user,
        google_oidc_stub,
    ):
        with allure.step("Verify an unactivated account cannot complete OIDC login"):
            username = registered_user['email']
        flow = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=username,
        )
        authorization_query = flow.start_authorization()
        provider_response = google_oidc_stub.authorize(
            authorization_params=authorization_query,
            username=username,
        )
        provider_code = provider_response["code"][0]

        response = api_client.auth_google_callback(
            state=authorization_query["state"][0],
            code=provider_code,
        )

        assert_google_error_redirect(response)


    @pytest.mark.regression
    @pytest.mark.parametrize(
        "code",
        ["{}@%%@", "not-a-valid-code"],
        ids=["special-chars", "malformed-code"],
    )
    @allure.story("An empty or malformed Google login code is rejected")
    def test_google_oidc_exchange_rejects_invalid_code(self, api_client, code):
        with allure.step("Verify invalid OIDC exchange codes are rejected"):
            response = api_client.auth_google_exchange(code=code)

        error = assert_response(
            response,
            expected_status=400,
            schema=GoogleLoginError,
        )
        assert error.detail == OIDC_GOOGLE_CODE_EXCHANGE_INVALID_EXPIRED_MSG



    @pytest.mark.regression
    @pytest.mark.parametrize(
        "code",
        [12345, ""],
        ids=["numbers", "empty"],
    )
    @allure.story("An not string and numbers Google login code is rejected")
    def test_google_oidc_exchange_rejects_not_strings_numbers_code(self, api_client, code):
        with allure.step("Verify non-string OIDC exchange codes are rejected"):
            response = api_client.auth_google_exchange(code=code)

        error = assert_response(
            response,
            expected_status=400,
            schema=GoogleLoginError,
        )
        assert error.detail == OIDC_GOOGLE_CODE_EXCHANGE_REQUIRED_MSG


    @pytest.mark.smoke
    @allure.story("Google sign-in requires MFA verification for an MFA-protected account")
    def test_google_oidc_login_completes_mfa_challenge(
        self,
        api_client,
        new_user_account_with_mfa_enable,
        google_oidc_stub,
    ):
        with allure.step("Complete Google OIDC login and verify the MFA challenge"):
            user_account, mfa_generator = new_user_account_with_mfa_enable
        username = user_account["email"]
        login_code = GoogleOidcFlow(
            api_client=api_client,
            google_oidc_stub=google_oidc_stub,
            username=username,
        ).obtain_login_code()

        challenge = assert_response(
            api_client.auth_google_exchange(code=login_code),
            expected_status=200,
            schema=GoogleLoginSuccess,
        )
        assert challenge.status == GoogleLoginSuccessStatusEnum.mfa_required
        assert challenge.username == username
        assert challenge.temp_token
        assert challenge.expires_in == 300
        assert challenge.access is None
        assert challenge.refresh is None

        response = api_client.mfa_verify(
                        code=mfa_generator.generate_mfa_code(),
                        temp_token=challenge.temp_token,
                    )
        login = assert_response(
            response,
            expected_status=200,
            schema=AuthenticationMfaVerifyResponse,
        )
        assert_valid_jwt(login.access, "access")
        assert_valid_jwt(login.refresh, "refresh")
        assert login.mfa_enabled is True
