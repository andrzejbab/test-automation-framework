import allure
import pytest
from utility.assertions import assert_response
from utility.emails import get_password_reset_confirm_token_from_email_body
from system.api.constants import TEST_STRONG_PASSWORD



@allure.epic("User Management")
@allure.feature("Authentication password reset")
@pytest.mark.system_integration
@pytest.mark.functional

class TestPasswordReset:

    @pytest.mark.smoke
    @allure.story("As a activated user, I want to change my password.")
    def test_authenticated_user_password_reser_returns_200(self, auth_api_client, api_client) :
        with allure.step("Change password for an authenticated user"):
            assert_response(auth_api_client.authenticated_password_reset(TEST_STRONG_PASSWORD), expected_status=200)
            response = assert_response(auth_api_client.get_profile(), expected_status=200)
            assert_response(api_client.obtain_tokens(response.get("email"), TEST_STRONG_PASSWORD), expected_status=200)


    @pytest.mark.smoke
    @allure.story("As a new user, I want to change my password over email, so I have again access to my account")
    def test_not_authenticated_user__password_change_returns_200(self, api_client, new_user_account):
        with allure.step("Change password for an unauthenticated user"):
            user_email = new_user_account.get("email")
            assert_response(api_client.api_password_reset(user_email), expected_status=200)
            reset_token = get_password_reset_confirm_token_from_email_body(user_email)
            assert_response(api_client.api_password_reset_confirm_get(reset_token), expected_status=200)
        # Reset password with reset token
        assert_response(api_client.api_password_reset_confirm(reset_token, TEST_STRONG_PASSWORD), expected_status=200)
        # Check if password changed successfully
        assert_response(api_client.obtain_tokens(user_email, TEST_STRONG_PASSWORD), expected_status=200)



        