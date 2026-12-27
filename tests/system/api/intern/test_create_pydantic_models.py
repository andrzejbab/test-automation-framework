import pytest
import allure

@pytest.mark.prepare_pydantic_models
@pytest.mark.regression
def test_create_pydantic_models(generate_pydantic_models):
    with allure.step("Generate Pydantic models for the API schema"):
        assert True