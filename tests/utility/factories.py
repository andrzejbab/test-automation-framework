import uuid
from system.ui.constants import DEFAULT_DISPLAY_VIEWPORT, DEFAULT_MOBILE_VIEWPORT
import schemathesis
from dataclasses import asdict, dataclass, field


class AbonamentType():
    TEST = "testowy"
    STANDARD = "standardowy"


@dataclass
class UserData:
    email: str = field(default_factory= lambda: f"testuser_{uuid.uuid4().hex[:8]}@test.local")
    password: str = "test_password123!"
    accept_terms: bool = True
    accept_privacy_policy: bool = True
    enable_mfa: bool = False
    abonament: AbonamentType = AbonamentType.STANDARD

    @property
    def data(self) -> dict:
        return asdict(self)


def make_display_size(mobile):
    return DEFAULT_MOBILE_VIEWPORT if mobile else DEFAULT_DISPLAY_VIEWPORT 

def get_schema(api_url: str, method: str):
    return schemathesis.pytest.from_fixture("api_schema").include(path=api_url, method=method)