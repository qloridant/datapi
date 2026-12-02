import json
from pathlib import Path

from api import server
from catalog.registry_records import load_registry_records

FIXTURES = Path(__file__).parent / "fixtures"
MANIFEST = json.loads((Path(__file__).parent.parent / "examples/civique-droit-vote/manifest.json").read_text())


def test_the_detail_of_an_algorithm_takes_its_title_and_description_from_its_registry_record(user_client, monkeypatch):
    records = load_registry_records((FIXTURES / "registry.json").as_uri())
    monkeypatch.setattr(server, "REGISTRY_RECORDS", records)
    user_client.post("/catalog/register", json=MANIFEST, headers={"Authorization": f"Bearer {server.AUTH_TOKEN}"})
    detail = user_client.get("/user/catalog/civique-droit-vote").json()
    assert detail["title"] == "Droit de vote en France"
    assert detail["description"] == records[MANIFEST["record"]]["dct:description"]["fr"]
