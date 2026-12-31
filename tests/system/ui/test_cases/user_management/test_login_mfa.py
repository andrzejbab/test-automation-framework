import pytest
from system.ui.pom.pages.user_management.login_page import LoginPage
from system.ui.pom.pages.user_management.password_reset_page import PasswordResetPage
from system.ui.pom.pages.user_management.landing_page import LandingPage
from system.ui.pom.pages.user_management.mfa_verification_page import MfaVerificationPage
from system.ui.pom.pages.user_management.profile_page import ProfilePage
import allure



@pytest.mark.system
@pytest.mark.functional
@allure.epic("Authentication & Onboarding")
@allure.feature('User Login with MFA')
@allure.story("User can login with MFA")
class TestUserManagementLoginUserWithMfa:

    @pytest.fixture(autouse=True)
    def setup(self, driver):
        """Setup fixture to initialize the starting page object."""
        self.login_page = LoginPage(driver)
        
    
    @allure.story("As a user, I want to login with valid MFA code, " \
    "so that I will be redirected to valid user page")
    @pytest.mark.smoke
    def test__login_with_valid_user_account_and_mfa_code__redirect_to_valid_page(
        self, new_user_account_with_mfa_enable
        ):
        user, mfa_generator = new_user_account_with_mfa_enable
        with allure.step("Log in with valid credentials and open MFA verification"):
            mfa_verification_page = self.login_page.open().login_as_valid_user(
                                                   user.get("email"), 
                                                   user.get("password"),
                                                   mfa_enabled = True
                                                   )
        with allure.step("Submit a valid MFA code"):
            news_page = mfa_verification_page.verify_mfa_code(totp_code=mfa_generator.generate_mfa_code())
        with allure.step("Verify that the authenticated user is logged in"):
            news_page.handle_cookie_popup()
            assert news_page.top_bar.user_settings_dropdown.check_user_registered()
        with allure.step("Log out and verify the redirect"):
            assert news_page.top_bar.user_settings_dropdown.logout_click().is_loaded()


    @allure.story("As a user, I want to login with invalid MFA code, as result error text appers")
    @pytest.mark.regression
    def test__login_with_valid_user_account_and_invalid_mfa_code__error_message_appers(
            self, new_user_account_with_mfa_enable
        ):
        with allure.step("Log in with valid credentials and open MFA verification"):
            user, _ = new_user_account_with_mfa_enable
            mfa_verification_page = self.login_page.open().login_as_valid_user(
                                                   user.get("email"), 
                                                   user.get("password"),
                                                   mfa_enabled = True
                                                   )
        with allure.step("Submit an invalid MFA code and verify the error"):
            assert mfa_verification_page.verify_mfa_code(123456).get_error_message() == MfaVerificationPage.MFA_INVALID_CODE_ERROR_MSG


    @allure.story("As a user, I want to click link on MFA verification page, so that I come back to login page")
    @pytest.mark.regression
    def test__login_with_valid_user_account_click_return__redirect_to_login_page(
        self, new_user_account_with_mfa_enable
        ):
        with allure.step("Log in with valid credentials and open MFA verification"):
            user, _ = new_user_account_with_mfa_enable
            mfa_verification_page = self.login_page.open().login_as_valid_user(
                                                   user.get("email"), 
                                                   user.get("password"),
                                                   mfa_enabled = True
                                                   )
        with allure.step("Return to the login page and verify it is loaded"):
            assert mfa_verification_page.back_to_login_page().is_loaded()


    @allure.story("As a authenticated user with MFA enabled, I want disable MFA, so that I can login without totp code")
    @pytest.mark.regression
    def test__user_with_mfa__disable_mfa__login_wihout_mfa(
        self,
        new_user_account_with_mfa_enable,
        log_in_user_with_mfa,   
        mfa_db
    ):
        user, mfa_generator = new_user_account_with_mfa_enable
        with allure.step("Navigate to the user profile"):
            profile_page = log_in_user_with_mfa.top_bar.user_settings_dropdown.navigate_to_user_profile()
        with allure.step("Disable MFA using the password and valid TOTP code"):
            profile_page.disable_mfa(password = user.get("password"),
                                     totp_code = mfa_generator.generate_mfa_code())
        with allure.step("Verify that MFA is disabled in the UI and database"):
            assert profile_page.get_mfa_msg(ProfilePage.MFA_DISABLED_MSG) == ProfilePage.MFA_DISABLED_MSG
            mfa_db.assert_mfa_enabled(user.get("email"), expected_enabled=False)


    @allure.story("As a authenticated user, I want to enable MFA, that I can log in with totp code")
    @pytest.mark.smoke
    def test__user_without_mfa__enable_mfa__login_with_mfa(
        self,
        new_user_account,
        log_in_user,
        mfa_db
    ):
        with allure.step("Navigate to my profile"):
            profile_page = log_in_user.top_bar.user_settings_dropdown.navigate_to_user_profile()
        with allure.step("Enable MFA"):
            profile_page.setup_mfa(password=new_user_account.get("password")).veriy_setup_mfa()
        with allure.step("Verify if MFA enabled"):
            assert profile_page.get_mfa_msg(ProfilePage.MFA_ENABLE_MSG) == ProfilePage.MFA_ENABLE_MSG
            mfa_db.assert_mfa_enabled(new_user_account.get("email"), expected_enabled=True)

            
        












