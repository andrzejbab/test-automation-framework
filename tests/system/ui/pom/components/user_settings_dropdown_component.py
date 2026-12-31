from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

from system.ui.pom.pages.user_management.change_password_page import ChangePasswordPage
from system.ui.pom.base.base_component import BaseComponent
import allure

class UserSettingsDropdownComponent(BaseComponent):

    def __init__(self, driver):
        super().__init__(driver)
        self.toggle = (By.ID, "dropdown-user")
        self.dropdown_toggle = (By.ID, "dropdown-user-toggle")
        self.dropdown_user_name = (By.ID, "dropdown-user-name")
        self.dropdown_change_password = (By.ID, "dropdown-change-password")
        self.logout_button = (By.ID, "dropdown-logout")
        self.my_profile = (By.ID, "dropdown-profile")

    def _is_dropdown_open(self):
        toggle = self.wait.until(EC.element_to_be_clickable(self.toggle))
        return toggle.get_attribute("aria-expanded") == "true"

    def _open_dropdown(self):
        dropdown_toggle = self.wait.until(EC.element_to_be_clickable(self.dropdown_toggle))
        ActionChains(self.driver).move_to_element(dropdown_toggle).perform()
        if not self._is_dropdown_open():
            dropdown_toggle.click()    

    def _get_username(self):
        return self.wait.until(EC.visibility_of_element_located(self.dropdown_user_name)).text
    
    def change_password_click(self):
        self._open_dropdown()
        self.wait.until(EC.element_to_be_clickable(self.dropdown_change_password)).click()
        return ChangePasswordPage(self.driver)      
    
    def logout_click(self):
        self._open_dropdown()
        self.wait.until(EC.element_to_be_clickable(self.logout_button)).click()
        from system.ui.pom.pages.user_management.login_page import LoginPage
        return LoginPage(self.driver)

    def check_user_registered(self):
        self._open_dropdown()
        actual_username = self._get_username()
        return  "Guest" not in actual_username

    @allure.step("Navigate to user profile")
    def navigate_to_user_profile(self):
        self._open_dropdown()
        self.wait_until_element_to_be_clickable(self.my_profile).click()
        from system.ui.pom.pages.user_management.profile_page import ProfilePage
        return ProfilePage(self.driver)