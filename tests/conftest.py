import importlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import server

# Answers of the user routes that the tests of the front read
FRONT_FIXTURES = Path(__file__).parent.parent / "front/user/fixtures"


def load_front_fixture(name):
    return json.loads((FRONT_FIXTURES / f"{name}.json").read_text())


@pytest.fixture
def user_client(monkeypatch):
    """A client with the session of the user of the front fixtures, and the pass Culture manifest alone."""
    monkeypatch.setenv("PRELOAD_MANIFESTS", "examples/pass-culture-package/manifest.json")
    preloaded = importlib.reload(server)
    preloaded.FC_SESSION_STORE["fixtures"] = {
        "user_id": "fixtures",
        "claims": {"sub": "fixtures", **load_front_fixture("pivot")["pivot_data"]},
        "apiparticulier": load_front_fixture("apiparticulier")["apiparticulier"],
    }
    client = TestClient(preloaded.app)
    client.cookies.set(preloaded.SESSION_CONFIG["cookie_name"], "fixtures")
    return client
