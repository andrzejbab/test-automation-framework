import pytest
import allure
from system.api.pydantic_models import ApiUserManagementTokenPostResponse, ApiUserManagementTokenPostResponse1, TokenRefresh
from utility.assertions import assert_response
from utility.emails import get_activation_token_from_email_body
from system.api.custom_pydantic_models import ApiUserManagementActivate
from system.api.constants import USER_MANAGMENT_ACTIVATE_MESSAGE
from utility.sql_table_models import User
from system.api.custom_pydantic_models import TokenRefreshUnauthorized

@allure.epic("User Management")
@allure.feature("Authentication")
@pytest.mark.system
@pytest.mark.functional
class TestAuthenticationToken:


    @allure.story("Newly registered user account remains inactive prior to email verification")
    @pytest.mark.regression
    def test_register_user_without_activation(self, registered_user, db_session):
        with allure.step("Verify an unactivated registered user remains inactive"):
            email = registered_user.get('email')
            count = (db_session.query(User)
                    .filter(User.username == email, User.is_active == True)).count()
            assert count == 0, f"No active user expected, but found {count}"


    @allure.story("As a newly registered user," \
                "I want to click account activation,\
                so that my account is verified and activated")
    @pytest.mark.system_integration
    @pytest.mark.smoke
    def test_activate_registered_user_valid_activation_token_returns_302(self, api_client, registered_user, db_session):
        with allure.step("Activate a registered user with a valid activation token"):
            email = registered_user.get('email')
            response = api_client.api_activate_user(get_activation_token_from_email_body(email))
            response = assert_response(response, expected_status=302)
            assert response is None
            count = (db_session.query(User)
                    .filter(User.username == email, User.is_active == True)).count()
            assert count == 1, f"Expected exactly 1 active user, but found {count}"
        


    @allure.story("As a newly registered user, I want to click account activation,\
                   so that my account is verified and activated and reuse of token is blocked")
    @pytest.mark.system_integration
    @pytest.mark.regression
    def test_activate_registered_user_reuse_token_returns_400(self, api_client, registered_user, db_session):
        with allure.step("Verify a reused activation token is rejected"):
            email = registered_user.get('email')
            token = get_activation_token_from_email_body(email)
            response = api_client.api_activate_user(token)
            response = assert_response(response, expected_status=302)
            assert response is None
            response = api_client.api_activate_user(token)
            response_parsed = assert_response(response, expected_status=400, schema=ApiUserManagementActivate)
            assert response_parsed.error == USER_MANAGMENT_ACTIVATE_MESSAGE
            count = (db_session.query(User)
                    .filter(User.username == email, User.is_active == True)).count()
            assert count == 1, f"Expected exactly 1 active user, but found {count}"

    @allure.story(
        "As a Release Manager, "
        "I want account activation with a malformed token to return an error, "
        "so that I can ensure invalid requests are properly handled."
    )
    @pytest.mark.regression
    def test_activate_token_malformed_token_returns_400(self, api_client):
        with allure.step("Verify a malformed activation token is rejected"):
            response = api_client.api_activate_user("malformed&_toekn")
            response_parsed = assert_response(response, expected_status=400, schema=ApiUserManagementActivate)
            assert response_parsed.error == USER_MANAGMENT_ACTIVATE_MESSAGE


    @allure.story("Obtain token with valid credentails. Endpoint returns 200")
    @pytest.mark.system_integration
    @pytest.mark.smoke
    def test_token_valid_credentials_returns_200(self, api_client, new_user_account):
        with allure.step("Obtain access and refresh tokens with valid credentials"):
            email = new_user_account.get("email")
            password = new_user_account.get("password")
            response = api_client.obtain_tokens(username=email, password=password)
            parsed_response = assert_response(response, expected_status=200, schema=ApiUserManagementTokenPostResponse)
            assert len(parsed_response.access.split(".")) == 3, "Access token is not a valid JWT format"
            assert len(parsed_response.refresh.split(".")) == 3, "Refresh token is not a valid JWT format"


    @allure.story("Invalid credentials, token will be not generated. Endpoint returns 401")
    @pytest.mark.regression
    @pytest.mark.parametrize(
        "username,password",
        [
            ("bad_user", "wrong"),
            ("valid_user", "wrongpass"),
        ],
        ids=["unknown-user", "bad-password"],
    )
    def test_token_invalid_credentials_returns_401(self, api_client, username, password):
        with allure.step("Verify invalid credentials are rejected"):
            response = api_client.obtain_tokens(username=username, password=password)
            parsed_response = assert_response(response, expected_status=401, schema=ApiUserManagementTokenPostResponse1)
            expected_text = ApiUserManagementTokenPostResponse1.model_fields['detail'].examples[0]
            assert expected_text in parsed_response.detail


    @allure.story("Generate refresh token with valid user credentails. Endpoint returns 200")
    @pytest.mark.system_integration
    @pytest.mark.smoke
    def test_token_refresh_valid_token_returns_200(self, api_client, new_user_account):
        with allure.step("Refresh a valid token"):
            email = new_user_account.get("email")
            password = new_user_account.get("password")
            obtain_response = api_client.obtain_tokens(username=email, password=password)
            parsed_response = assert_response(obtain_response, expected_status=200, schema=ApiUserManagementTokenPostResponse)
            response = api_client.refresh_tokens(parsed_response.refresh)
            assert_response(response, expected_status=200, schema=TokenRefresh)

    @allure.story("When invalid tokens are used, refresh token should no be generated")
    @pytest.mark.regression
    @pytest.mark.parametrize(
        "refresh_token,expected_status",
        [
            ("invalidtoken123", 401),
            ("expiredtoken456", 401),
        ],
    )
    def test_refresh_token_invalid_credentials_returns_401(self, api_client, refresh_token, expected_status):
        with allure.step("Verify invalid refresh tokens are rejected"):
            response = api_client.refresh_tokens(refresh_token)
            assert response.status_code == expected_status
            parsed_response = assert_response(response, expected_status=401, schema=TokenRefreshUnauthorized)
            assert parsed_response.detail == "Token is invalid"
            assert parsed_response.code == "token_not_valid"







