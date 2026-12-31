import pytest
from system.ui.pom.pages.user_management.landing_page import LandingPage
from system.ui.pom.pages.user_management.register_page import RegisterPage
import allure
from utility.factories import UserData


@pytest.mark.system
@pytest.mark.functional
@pytest.mark.smoke
@allure.epic("Authentication & Onboarding")
@allure.feature("User Registration")
class TestRegisterUser:

    @pytest.fixture(autouse=True)
    def setup(self, driver):
        """Setup fixture to initialize the starting page object."""
        self.landing_page = LandingPage(driver)

    @pytest.fixture
    def user(self):
        return UserData().data

    @allure.story("User can register, activate account via email, login, and logout")
    def test_register_and_login_user(self, user, auth_api_client_admin, clean_mailpit):
        email = user.get("email")
        with allure.step("Navigate to the standard plan registration form"):
            register_page = (
                self.landing_page.open()
                .click_price_link()
                .click_select_standard_plan()
                .fill_registration_form(
                    email=email,
                    password=user.get("password"),
                    confirm_password=user.get("password"),
                    terms=user.get("accept_terms"),
                    privacy=user.get("accept_privacy_policy")
                )
            )
        with allure.step("Submit registration and verify the success message"):
            register_page = register_page.click_register_submit()
            assert register_page.get_register_successful_message() == RegisterPage.REGISTER_MSG
        with allure.step("Activate the account from the Mailpit email"):
            login_page = register_page.activate_user(email)
        with allure.step("Log in, verify dashboard access, and log out"):
            news_page = login_page.login_as_valid_user(email, user.get("password"))
            news_page.handle_cookie_popup()
            assert news_page.top_bar.user_settings_dropdown.check_user_registered()
            assert news_page.top_bar.user_settings_dropdown.logout_click().is_loaded()
        with allure.step("Clean up the registered user through the REST API"):
            auth_api_client_admin.api_delete_user(username=email)