import pytest
import allure
from system.api.pydantic_models import ApiUserManagementTokenPostResponse
from utility.assertions import assert_response
from utility.sql_table_models import User
from system.api.custom_pydantic_models import AuthenticationMfaVerifyResponse, AuthenticationMfaDisableResponse, AuthenticationMfaDisableResponseInvalid
from utility.sql_table_models import MfaConfiguration, User
from utility.mfa import MFA, assert_direct_tokens_issued, assert_mfa_challenge_required
from system.api.constants import DISABLE_MFA_INVALID_TOTP_CODE_MSG, DISABLE_MFA_UNATHENTICATED_USER_MSG
from utility.utility import assert_valid_jwt


@allure.epic("User Management")
@allure.feature("Authentication MFA")
@pytest.mark.system
@pytest.mark.functional
class TestAuthenticationMFA:

    @pytest.mark.smoke
    @allure.story("As a newly activated and authenticated user, I want to turn on mfa security, \
                   so that login to account is additional secured with 6-digit TOTP code")
    def test__mfa_setup_with_authenticated_user__set_verify_code__returns_200_mfa_is_activated(
        self,
        activated_user,
        auth_api_client,
        mfa_db
    ):
        user_email = activated_user.get("email")
        password = activated_user.get("password")
        with allure.step("Send MFA setup request"):
            response = assert_response(auth_api_client.mfa_setup({"password": password}), expected_status=200)
            secret = response.get('secret')
        code = MFA(secret).generate_mfa_code()
        with allure.step("Verify MFA code and turn on MFA"):
            response_mfa_verify = assert_response(auth_api_client.mfa_verify_authorized(code), 200, AuthenticationMfaVerifyResponse)
            assert_valid_jwt(response_mfa_verify.access, "access")
            assert_valid_jwt(response_mfa_verify.refresh, "refresh")
            assert response_mfa_verify.mfa_enabled is True 
        assert_mfa_challenge_required(auth_api_client, user_email, password)
        mfa_db.assert_mfa_enabled(user_email, expected_enabled=True)


    @pytest.mark.smoke
    @allure.story("As a authenticated user with mfa, I want to turn off mfa security," \
                " so that login to account is proceed without mfa code")
    def test__authenticated_user_with_mfa__mfa_disable__returns_200_mfa_is_deactivated(
        self,
        new_user_account_with_mfa_enable,
        auth_api_client, 
        mfa_db
    ):
        user_account, mfa_generator = new_user_account_with_mfa_enable
        password = user_account.get("password")
        user_email = user_account.get("email")
        totp_code = mfa_generator.generate_mfa_code()
        with allure.step("Dectivate mfa"):
            response_parsed = assert_response(auth_api_client.mfa_disable(password, totp_code),
                                               200, AuthenticationMfaDisableResponse)
            assert response_parsed.mfa_enabled is False
        assert_direct_tokens_issued(auth_api_client, user_email=user_email, password=password)
        mfa_db.assert_mfa_enabled(user_email, expected_enabled=False)      


    @pytest.mark.regression
    @allure.story(
        "As an authenticated user with MFA enabled, when I submit an invalid TOTP code "
        "to disable MFA, the request is rejected so that my account stays protected"
    )
    @pytest.mark.parametrize(("totp_code"), [1234, "wrong"], ids=["totp_code_invalid_int", "totp_code_invalid_str"]  )
    def test__authenticated_user_with_mfa__mfa_disable_totp_code_invalid__returns_400_mfa_remains_enabled(
        self, 
        new_user_account_with_mfa_enable,
        auth_api_client,
        mfa_db, 
        totp_code
    ):
        user_account, _ = new_user_account_with_mfa_enable
        password = user_account.get("password")
        user_email = user_account.get("email")
        with allure.step(f"Dectivate mfa with invalid paramter: {totp_code}"):
            response_parsed = assert_response(auth_api_client.mfa_disable(password, totp_code), 
                                              400, AuthenticationMfaDisableResponseInvalid)
            assert response_parsed.detail == DISABLE_MFA_INVALID_TOTP_CODE_MSG
        mfa_db.assert_mfa_enabled(user_email, expected_enabled=True) 


    @pytest.mark.regression
    @allure.story("As an unauthenticated user with mfa, I want to disable mfa protection, " \
                    "the request is rejeted so that my accounts stays protected ")
    def test__unauthenticated_user_with_mfa__mfa_disable__returns_401_mfa_remains_enabled(
        self, 
        new_user_account_with_mfa_enable,
        no_auth_api_client,
        mfa_db
    ):
        user_account, mfa_generator = new_user_account_with_mfa_enable
        password = user_account.get("password")
        user_email = user_account.get("email")
        totp_code = mfa_generator.generate_mfa_code()
        with allure.step(f"Dectivate mfa with as unatheticated user"):
            response_parsed = assert_response(no_auth_api_client.mfa_disable(password, totp_code), 
                                              401, AuthenticationMfaDisableResponseInvalid)
            assert response_parsed.detail == DISABLE_MFA_UNATHENTICATED_USER_MSG
        mfa_db.assert_mfa_enabled(user_email, expected_enabled=True) 
        








