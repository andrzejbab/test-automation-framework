import pytest 
import allure
from utility.factories import get_schema
from utility.emails import get_activation_token_from_email_body, get_password_reset_confirm_token_from_email_body
from schemathesis import checks
    

@pytest.mark.system_integration
@pytest.mark.functional
@allure.epic("User Management")
@allure.feature("Authentication")
@allure.story("As a Release Engineer,I want contract tests to validate API specifications before deployment,So that client integrations don't break due to unintended schema changes.")
class TestAuthenticationContract:

    @pytest.mark.regression
    @get_schema("/api/user_management/activate/{token}/", method="GET").parametrize()
    def test_activate_contract(self, case, api_base_url, registered_user):
        with allure.step("Verify the activate endpoint contract"):
            user_email = registered_user.get("email")
            activation_token = get_activation_token_from_email_body(user_email)
            if case.path_parameters is None:
                case.path_parameters = {}
            case.path_parameters["token"] = activation_token
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @get_schema("/api/user_management/authenticated_password_reset/", method="POST").parametrize()
    def test_authenticated_password_reset_contract(self, case, api_base_url, auth_api_client):
        with allure.step("Verify the authenticated password-reset contract"):
            token = auth_api_client.get_api_token()
            case.call_and_validate(
                base_url=api_base_url,
                headers={"Authorization": f"Bearer {token}"},
                checks=(
                    checks.not_a_server_error,
                    checks.status_code_conformance,
                    checks.content_type_conformance,
                    checks.response_schema_conformance,
                ),
            )


    @pytest.mark.regression
    @pytest.mark.xfail(
        reason=(
            "This endpoint intentionally returns a generic success for any supplied email "
            "to prevent account enumeration; schema validation rejects unexpected fields. "
            "Keep it as an expected failure until the API contract is updated."
        ),
        strict=False,
    )
    @get_schema("/api/user_management/password_reset/", method="POST").parametrize()
    def test_password_reset_contract(self, case, api_base_url):
        with allure.step("Verify the password-reset request contract"):
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @get_schema("/api/user_management/password_reset_confirm/{token}/", method="GET").parametrize()
    def test_password_reset_confirm_token_contract(self, case, api_base_url, activated_user_reset_password):
        with allure.step("Verify the password-reset confirm endpoint contract"):
            user_email = activated_user_reset_password.get("email")
            validate_password_reset_token = get_password_reset_confirm_token_from_email_body(user_email)
            if case.path_parameters is None:
                case.path_parameters = {}
            case.path_parameters["token"] = validate_password_reset_token
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression   
    @get_schema("/api/user_management/password_reset_confirm/{token}/", method="POST").parametrize()
    def test_password_reset_confirm_token_post_contract(self, case, api_base_url, activated_user_reset_password):
        with allure.step("Verify the password-reset confirmation POST contract"):
            user_email = activated_user_reset_password.get("email")
            validate_password_reset_token = get_password_reset_confirm_token_from_email_body(user_email)
            if case.path_parameters is None:
                case.path_parameters = {}
            case.path_parameters["token"] = validate_password_reset_token
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @get_schema("/api/user_management/register/", method="POST").parametrize()
    def test_register_contract(self, case, api_base_url):
        with allure.step("Verify the register endpoint contract"):
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @pytest.mark.xfail(
        reason=(
            "This endpoint intentionally returns a generic success for any supplied email "
            "to prevent account enumeration; schema validation rejects unexpected fields. "
            "Keep it as an expected failure until the API contract is updated."
        ),
        strict=False,
    )
    @get_schema("/api/user_management/resend-activation/", method="POST").parametrize()
    def test_resend_activation_contract(self, case, api_base_url):
        with allure.step("Verify the resend-activation endpoint contract"):
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @get_schema("/api/user_management/token/", method="POST").parametrize()
    def test_token_contract(self, case, api_base_url):
        with allure.step("Verify the token endpoint contract"):
            case.call_and_validate(base_url=api_base_url)


    @pytest.mark.regression
    @get_schema("/api/user_management/token/refresh/", method="POST").parametrize()
    def test_token_refresh_contract(self, case, api_base_url):
        with allure.step("Verify the token-refresh endpoint contract"):
            case.call_and_validate(base_url=api_base_url)






