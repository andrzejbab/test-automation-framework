import pytest
from system.ui.pom.pages.user_management.login_page import LoginPage
from system.ui.pom.pages.user_management.password_reset_page import PasswordResetPage
from system.ui.pom.pages.user_management.landing_page import LandingPage
from system.ui.pom.pages.news_page import NewsPage
import allure



@pytest.mark.system
@pytest.mark.functional
@pytest.mark.smoke
@allure.epic("Authentication & Onboarding")
@allure.feature('User Login')
@allure.story("User can login, logout")
class TestUserManagementLoginUser:

    @pytest.fixture(autouse=True)
    def setup(self, driver):
        """Setup fixture to initialize the starting page object."""
        self.login_page = LoginPage(driver)
        self.landing_page = LandingPage(driver)
        
    
    @allure.story("User can login, logout")
    def test_login_logout(self, new_user_account):
        with allure.step("Open login page and log in with valid credentials"):
            news_page: NewsPage = self.login_page.open().login_as_valid_user(
                new_user_account.get("email"),
                new_user_account.get("password"),
            )
        with allure.step("Handle cookies and verify the authenticated user"):
            news_page.handle_cookie_popup()
            assert news_page.top_bar.user_settings_dropdown.check_user_registered()
        with allure.step("Log out and verify the session ends"):
            assert news_page.top_bar.user_settings_dropdown.logout_click().is_loaded()


    @allure.story("User enter wrong credentials. Message with error should be shown.")
    def test_invalid_login(self):
        with allure.step("Open login page and submit invalid credentials"):
            login_page = self.login_page.open().login_as_invalid_user("invalid_user", "wrong_password")
        with allure.step("Verify the invalid credentials error message"):
            assert login_page.get_error_message() == LoginPage.INVALID_CREDENTIALS_MSG


    @allure.story("User can reset password over link on login page."
                  " Link to password reset page should come over email.")
    def test_reset_password(self, new_user_account):
        new_password = "123"
        with allure.step("Request a password reset for the test user"):
            password_reset_page = self.login_page.open().click_forgot_password()
            submit_msg = (password_reset_page.enter_email(new_user_account.get("email"))
                          .submit_request()
                          .get_submit_message())
            assert PasswordResetPage.SUBMIT_MSG == submit_msg
        with allure.step("Open the reset link and set a new password"):
            password_change_page = (
                password_reset_page.click_password_reset_link_from_email(new_user_account.get("email"))
                .set_new_password(new_password, new_password)
                .submit()
            )
            login_page = password_change_page.wait_for_login_redirect()
            assert login_page.is_loaded()
        with allure.step("Log in with the new password and log out"):
            news_page: NewsPage = self.login_page.open().login_as_valid_user(
                new_user_account.get("email"),
                new_password,
            )
            news_page.handle_cookie_popup()
            assert news_page.top_bar.user_settings_dropdown.check_user_registered()
            assert news_page.top_bar.user_settings_dropdown.logout_click().is_loaded()


    @allure.story("Login over landing page")
    def test_login_from_landing_page(self, new_user_account):
        with allure.step("Open the landing page and navigate to login"):
            login_page = self.landing_page.open().click_login_in()
        with allure.step("Log in with valid credentials"):
            news_page: NewsPage = login_page.login_as_valid_user(
                new_user_account.get("email"),
                new_user_account.get("password"),
            )
        with allure.step("Verify the authenticated user and log out"):
            news_page.handle_cookie_popup()
            assert news_page.top_bar.user_settings_dropdown.check_user_registered()
            assert news_page.top_bar.user_settings_dropdown.logout_click().is_loaded()











