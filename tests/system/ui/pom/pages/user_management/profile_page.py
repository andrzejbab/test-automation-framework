import allure
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from system.ui.pom.base.base_page import BasePage
from utility.mfa import MFA


class MfaButton:
    MfaSetup = 'Skonfiguruj 2FA'
    MfaSetupVerifyAndEnable = "Potwierdź i włącz 2FA"
    MfaDisbale = 'Wyłącz 2FA'
    

class ProfilePage(BasePage):
    MFA_DISABLED_MSG = "Uwierzytelnianie dwuskładnikowe zostało wyłączone."
    MFA_ENABLE_MSG = "Weryfikacja zakończona. Uwierzytelnianie dwuskładnikowe jest włączone."

    def __init__(self, driver):
        super().__init__(driver)

        # Locators

        # MFA configure
        self.button_setup_mfa_locator = (By.XPATH, f"//button[text()='{MfaButton.MfaSetup}']")
        self.button_setup_verify_enable_locator = (By.XPATH, f"//button[text()='{MfaButton.MfaSetupVerifyAndEnable}']")
        self.totp_setup_password_locator = (By.ID, "mfa-setup-password")
        self.totp_setup_code_locator = (By.XPATH, "//form//p[contains(., 'Klucz ręczny:')]/strong")
        self.mfa_enable_code_locator = (By.ID, "mfa-enable-code")

        # MFA disbale
        self.button_disable_mfa_locator = (By.XPATH, f"//button[text()='{MfaButton.MfaDisbale}']")
        self.totp_disable_password_locator = (By.ID, "mfa-disable-password")       
        self.totp_disable_code_locator = (By.XPATH, "//input[@autocomplete='one-time-code' and @maxlength='6']")

        self.mfa_msg = (By.XPATH, "//div[@role='status']")


    @allure.step("Disable MFA")
    def disable_mfa(self, password: str, totp_code: str):
        password_elem = self.wait_until_visibility_of_element_located(self.totp_disable_password_locator)
        password_elem.clear()
        password_elem.send_keys(password)
        password_elem = self.wait_until_visibility_of_element_located(self.totp_disable_code_locator)
        password_elem.clear()
        password_elem.send_keys(totp_code)
        self.wait_until_element_to_be_clickable(self.button_disable_mfa_locator).click()
        return self

    @allure.step("Setup MFA")
    def setup_mfa(self, password: str):
        pass_elem = self.wait_until_visibility_of_element_located(self.totp_setup_password_locator)
        pass_elem.clear()
        pass_elem.send_keys(password)
        self.wait_until_element_to_be_clickable(self.button_setup_mfa_locator).click()
        return self

    @allure.step("Verify setup MFA")
    def veriy_setup_mfa(self):
        secret = self.get_totp_setup_secret_key()
        mfa_generator = MFA(secret)
        elem = self.wait_until_visibility_of_element_located(self.mfa_enable_code_locator)
        elem.clear()
        elem.send_keys(mfa_generator.generate_mfa_code())
        self.wait_until_element_to_be_clickable(self.button_setup_verify_enable_locator).click()
        return self
    

    @allure.step("Get totp secret key from setup")
    def get_totp_setup_secret_key(self):
        return self.wait_until_visibility_of_element_located(self.totp_setup_code_locator).text

    @allure.step("Get MFA Message")
    def get_mfa_msg(self, expected_message: str):
        self.wait_until_text_to_be_preset_in_element(self.mfa_msg, expected_message)
        return self.wait_until_visibility_of_element_located(self.mfa_msg).text
    

    