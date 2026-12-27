from selenium.webdriver.support.ui import WebDriverWait
from system.ui.constants import WAITTIMEOUT_SECONDS
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains


class Base:
    def __init__(self, driver):
        self.driver = driver
        self.wait = None
        self.set_defualt_driver_wait_time()

    def change_driver_wait_time(self, time_sec: int):
        self.wait = WebDriverWait(self.driver, time_sec)
        return self

    def set_defualt_driver_wait_time(self):
        self.wait = WebDriverWait(self.driver, WAITTIMEOUT_SECONDS)

    def wait_until_url_contain(self, text):
        return self.wait.until(EC.url_contains(text))

    # It must be present in the DOM.
    # It must be enabled (not disabled).
    # It must be visible on the screen (rendered with height 
    # and width greater than zero).
    def wait_until_element_to_be_clickable(self, element, move_to_element=False):       
        elem = self.wait.until(EC.element_to_be_clickable(element))
        if move_to_element:
            ActionChains(self.driver).move_to_element(elem).perform()
        return elem

    # Checks if the element is rendered and visible 
    # on the screen (Will fail for hidden inputs).
    def wait_until_visibility_of_element_located(self, element, move_to_element=False):
        elem = self.wait.until(EC.visibility_of_element_located(element))
        if move_to_element:
            ActionChains(self.driver).move_to_element(elem).perform()
        return elem

    # Checks if the element exists anywhere in the HTML DOM tree, 
    # regardless of whether it is visible to the user or hidden by CSS.
    def wait_until_presence_of_element_located(self, element):
        return self.wait.until(EC.presence_of_element_located(element))

    # Returns a list ([] when absent), 
    # so you can safely check if a visible error element exists
    def find_elements(self, element):
        return self.driver.find_elements(*element)

    # Check that the given text is present in the specified element.
    def wait_until_text_to_be_preset_in_element(self, element, expected_message):
        return self.wait.until(EC.text_to_be_present_in_element(element, expected_message))


