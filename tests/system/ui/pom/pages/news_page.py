from system.ui.pom.base.base_page import BasePage
from system.ui.pom.components.side_menu_component import ClubSideMenuComponent
from system.ui.pom.components.top_bar_component import TopBarComponent
from system.ui.constants import LOGIN_URL_FRAGMENT, CLUB_MANAGEMENT_URL_FRAGMENT

class NewsPage(BasePage):
    def __init__(self, driver):
        super().__init__(driver)
        # Components
        self.top_bar = TopBarComponent(driver)
        self.side_menu = ClubSideMenuComponent(driver)
        self.wait_until_url_contain(text=CLUB_MANAGEMENT_URL_FRAGMENT)


    

    