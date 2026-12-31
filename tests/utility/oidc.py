from urllib.parse import parse_qs, urlparse

import allure

from system.api.api_clients.api_client_base import ApiClient
from stubs_mocks.mock_oauth2_server import MockOAuth2Server


class GoogleOidcFlow:
    def __init__(
        self,
        api_client: ApiClient,
        google_oidc_stub: MockOAuth2Server,
        username: str,
    ) -> None:
        self.api_client = api_client
        self.google_oidc_stub = google_oidc_stub
        self.username = username

    def obtain_login_code(self) -> str:
        authorization_query = self.start_authorization()
        state = authorization_query["state"][0]
        provider_code = self._authorize_with_mock_provider(
            authorization_query,
            state,
        )
        return self._complete_callback(state, provider_code)

    def start_authorization(self) -> dict[str, list[str]]:
        with allure.step("Starts OIDC login against the backend"):
            response = self.api_client.auth_google_start()
            assert response.status_code == 302, (
                f"Expected status 302, got {response.status_code}. "
                f"Response body: {response.text}"
            )
            assert "Location" in response.headers, (
                "Expected 'Location' header for redirect response"
            )

            authorization_query = parse_qs(
                urlparse(response.headers["Location"]).query
            )
            assert authorization_query["response_type"] == ["code"]
            assert authorization_query["code_challenge_method"] == ["S256"]
            assert authorization_query.get("code_challenge")
            assert authorization_query.get("state")
            assert authorization_query.get("nonce")
            return authorization_query

    def _authorize_with_mock_provider(
        self,
        authorization_query: dict[str, list[str]],
        state: str,
    ) -> str:
        with allure.step("Authenticates with the local mock OIDC provider"):
            provider_response = self.google_oidc_stub.authorize(
                authorization_params=authorization_query,
                username=self.username,
            )
            assert provider_response.get("state") == [state]
            provider_codes = provider_response.get("code")
            assert provider_codes, "Mock provider did not return an authorization code"
            return provider_codes[0]

    def _complete_callback(self, state: str, provider_code: str) -> str:
        with allure.step("Completes the OIDC callback through the backend"):
            response = self.api_client.auth_google_callback(
                state=state,
                code=provider_code,
            )
            assert response.status_code == 302, (
                f"Expected status 302, got {response.status_code}. "
                f"Response body: {response.text}"
            )
            assert "Location" in response.headers, (
                "Expected 'Location' header for redirect response"
            )

            callback_url = urlparse(response.headers["Location"])
            assert callback_url.path == "/login"
            callback_fragment = parse_qs(callback_url.fragment)
            login_codes = callback_fragment.get("google_code")
            assert login_codes, (
                f"Expected a Google login code in redirect, "
                f"got {response.headers['Location']}"
            )
            return login_codes[0]


def assert_google_error_redirect(response) -> None:
    assert response.status_code == 302, (
        f"Expected status 302, got {response.status_code}. "
        f"Response body: {response.text}"
    )
    assert "Location" in response.headers, (
        "Expected 'Location' header for redirect response"
    )
    redirect_url = urlparse(response.headers["Location"])
    assert parse_qs(redirect_url.query).get("google_error")
    assert not parse_qs(redirect_url.fragment).get("google_code")