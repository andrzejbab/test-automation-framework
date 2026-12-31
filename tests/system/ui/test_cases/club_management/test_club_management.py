import pytest
import allure

from system.ui.pom.pages.news_page import NewsPage
from system.ui.pom.pages.club_management.club_profile_page import ClubProfilePage
from system.ui.pom.components.add_user_modal_component import AddUserModalComponent
from system.ui.pom.pages.club_management.member_management_page import MemberManagementPage


@pytest.mark.system
@pytest.mark.functional
@pytest.mark.regression
@allure.epic("Club Management")
@allure.feature("Create club profile, add memebers, manage sports objects, manage training types")
class TestClubManagement:

    @pytest.fixture(autouse=True)
    def setup(self, log_in_user):
        """Setup fixture to initialize the starting page object."""
        self.news_page: NewsPage = log_in_user

    @allure.story("User can create full club profile")
    @pytest.mark.parametrize("club_profile", 
    [{
        "club name": "Test club",
        "phone": "+482345432",
        "email": "robert@test.pl",
        "website": "https://myclubpage.pl",
        "location": "Warszawa",
        "opening": "07:00",
        "closing": "20:00",
        "logo picture": "club_logo.png",
        "club pictures": ["club_pic1.png", "club_pic2.png"],
        "sobota": ["Sobota", "08:00", "21:00"],
        "niedziela": ["Niedziela", "08:00", "21:00"],
    }])
    def test_update_club_profile_e2e(self, club_profile):
        with allure.step("Navigate to the club profile page"):
            create_club_profile_page: ClubProfilePage = self.news_page.side_menu.go_to_create_club_profile()
        with allure.step("Enter the club basic data"):
            create_club_profile_page.update_club_basic_data(
                club_name=club_profile.get("club name"),
                phone=club_profile.get("phone"),
                email=club_profile.get("email"),
                website=club_profile.get("website"),
                location=club_profile.get("location"),
            )
        with allure.step("Set opening and closing hours"):
            create_club_profile_page.update_opening_closing_hours_mo_fr(
                club_profile.get("opening"),
                club_profile.get("closing"),
            )
            create_club_profile_page.update_opening_closing_hours(*club_profile.get("sobota"))
            create_club_profile_page.update_opening_closing_hours(*club_profile.get("niedziela"))
        with allure.step("Upload the club logo and pictures"):
            create_club_profile_page.update_logo_picture(picture_name=club_profile.get("logo picture"))
            create_club_profile_page.upload_club_picture(picture_name_list=club_profile.get("club pictures"))
        with allure.step("Save the club profile and verify the success alert"):
            create_club_profile_page.save_profile()
            assert create_club_profile_page.get_alert_message() == ClubProfilePage.SAVE_MESSAGE
        with allure.step("Navigate away and return to verify saved basic data"):
            create_club_profile_page.side_menu.go_to_news().side_menu.go_to_create_club_profile()
            assert create_club_profile_page.get_opening_hour_simultaneously() == ""
            assert create_club_profile_page.get_closing_hour_simultaneously() == ""
            assert create_club_profile_page.get_club_name() == club_profile.get("club name")
            assert create_club_profile_page.get_club_phone() == club_profile.get("phone")
            assert create_club_profile_page.get_club_email() == club_profile.get("email")
            assert create_club_profile_page.get_club_website() == club_profile.get("website")
            assert create_club_profile_page.get_club_location() == club_profile.get("location")
        with allure.step("Verify saved weekday and weekend opening hours"):
            for day in ("Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek"):
                assert create_club_profile_page.get_opening_hour(day) == club_profile.get("opening")
                assert create_club_profile_page.get_closing_hour(day) == club_profile.get("closing")
            for day, opening, closing in (club_profile.get("sobota"), club_profile.get("niedziela")):
                assert create_club_profile_page.get_opening_hour(day) == opening
                assert create_club_profile_page.get_closing_hour(day) == closing



    @allure.story("User can create club member")
    @pytest.mark.parametrize("club_member", [
        {
            "name": "Tomek",
            "last_name": "Tester",
            "email": "robert@test.pl",
            "phone": "+482345432",
            "profile_picture": "member_pic1.png",
            "role": (AddUserModalComponent.Roles.COACH, True)
        }
    ])
    def test_create_member_profile_e2e(self, club_member):
        with allure.step("Navigate to club member management"):
            member_management_page: MemberManagementPage = self.news_page.side_menu.go_to_manage_members()
        with allure.step("Fill the add-member form with test user details"):
            add_user_modal_component: AddUserModalComponent = (
                member_management_page.add_member()
                .enter_name(club_member.get("name"))
                .enter_last_name(club_member.get("last_name"))
                .enter_email(club_member.get("email"))
                .enter_phone(club_member.get("phone"))
                .add_profile_picture(club_member.get("profile_picture"))
                .set_role(*club_member.get("role"))
            )
        with allure.step("Save the member and verify the create flow"):
            member_management_page: MemberManagementPage = add_user_modal_component.save_member()
            assert member_management_page is not None

