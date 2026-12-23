import json
from pathlib import Path

from api import server
from catalog.registry_records import load_registry_records
from tests.conftest import load_front_fixture

FIXTURES = Path(__file__).parent / "fixtures"
MANIFEST = json.loads((Path(__file__).parent.parent / "examples/civique-droit-vote/manifest.json").read_text())


def test_the_detail_of_an_algorithm_takes_its_title_and_description_from_its_registry_record(user_client, monkeypatch):
    records = load_registry_records((FIXTURES / "registry.json").as_uri())
    monkeypatch.setattr(server, "REGISTRY_RECORDS", records)
    user_client.post("/catalog/register", json=MANIFEST, headers={"Authorization": f"Bearer {server.AUTH_TOKEN}"})
    detail = user_client.get("/user/catalog/civique-droit-vote").json()
    assert detail["title"] == "Droit de vote en France"
    assert detail["description"] == records[MANIFEST["record"]]["dct:description"]["fr"]


def test_the_user_fills_the_fields_that_they_refuse_to_share(user_client):
    server.FC_USER_STORE["fixtures"] = {}
    refused = {"data.date_naissance": False, "data.address": False}
    user_client.post("/user/consent", json={"algorithm_id": "pass_culture", "consent": refused})
    detail = user_client.get("/user/catalog/pass_culture").json()
    recovered = [field["path"] for field in detail["field_metadata"] if field["has_fc_value"]]
    assert recovered == ["data.quotient_familial"]

    answers = {"data": {"date_naissance": "2007-06-15"}, "context": load_front_fixture("execute-input")["context"]}
    execution = user_client.post("/user/execute/pass_culture", json={"input": answers}).json()
    assert execution["output"]["inputs_snapshot"] == {"date_naissance": "2007-06-15", "quotient_familial": 2550}
