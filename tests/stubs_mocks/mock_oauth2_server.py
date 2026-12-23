import requests
from urllib.parse import parse_qs, urlparse


class MockOAuth2Server:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()

    def authorize(self, authorization_params, username):
        response = self.session.post(
            f"{self.base_url}/default/authorize",
            params=authorization_params,
            data={"username": username},
            allow_redirects=False,
            timeout=5,
        )
        response.raise_for_status()
        assert response.is_redirect, (
            "Expected mock OAuth server to redirect with an authorization code, "
            f"got HTTP {response.status_code}: {response.text}"
        )
        return parse_qs(urlparse(response.headers["Location"]).query)

    def close(self):
        self.session.close()