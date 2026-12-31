import allure
from selenium.webdriver.common.by import By
from system.ui.pom.base.base_page import BasePage


class MfaVerificationPage(BasePage):
    MFA_INVALID_CODE_ERROR_MSG = "Invalid or expired authenticator code."

    def __init__(self, driver):
        super().__init__(driver)
        self.mfa_code_input_locator = (By.XPATH, "//input[@autocomplete='one-time-code' and @maxlength='6']")
        self.submit_mfa_code_locator = (By.XPATH, "//button[text()='Potwierdź kod']")
        self.link_back_to_login_locator = (By.XPATH, "//button[text()='Wróć do logowania']")
        self.error_locator = (By.ID, "login-error-message")


    @allure.step("Verify MFA code")
    def verify_mfa_code(self, totp_code: str):
        self.wait_until_loaded()
        mfa_code_input_element = self.wait_until_element_to_be_clickable(self.mfa_code_input_locator)
        mfa_code_input_element.clear()
        mfa_code_input_element.send_keys(totp_code)
        self.wait_until_presence_of_element_located(self.submit_mfa_code_locator)
        buttons = self.find_elements(self.submit_mfa_code_locator)
        # Check if totp code is correct
        if buttons:
            if buttons[0].is_enabled():
                self.wait_until_element_to_be_clickable(self.submit_mfa_code_locator).click()
                if not self.find_elements(self.error_locator):
                    from system.ui.pom.pages.news_page import NewsPage
                    return NewsPage(self.driver)
        return self

        
    @allure.step("Back to login page")
    def back_to_login_page(self):
        self.wait_until_element_to_be_clickable(self.link_back_to_login_locator).click()
        from system.ui.pom.pages.user_management.login_page import LoginPage
        return LoginPage(self.driver)
    
    def wait_until_loaded(self):
        self.wait_until_visibility_of_element_located(self.submit_mfa_code_locator)
        return self

    @allure.step("Read error message")
    def get_error_message(self):
        return self.wait_until_visibility_of_element_located(self.error_locator).text
    