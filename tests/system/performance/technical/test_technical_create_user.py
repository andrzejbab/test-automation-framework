import pytest
import allure

# Technical testcases only for intern use of taurus jmeter to reuse fixture 
@pytest.mark.system
@pytest.mark.non_functional
@pytest.mark.regression
def test_create_users(jmeter_new_user_accounts):
    with allure.step("Reuse the JMeter fixture to create technical test users"):
        assert True




