from tests.conftest import load_front_fixture


def execute(client, changes):
    sent = load_front_fixture("execute-input")
    for group, values in changes.items():
        sent[group] = {**sent[group], **values}
    return client.post("/user/execute/pass_culture", json={"input": sent}).json()


def test_computes_with_the_recovered_value_when_the_browser_sends_another(user_client):
    execution = execute(user_client, {"data": {"date_naissance": "1962-08-24"}})
    assert execution["output"]["inputs_snapshot"]["date_naissance"] == "2009-05-02"
    assert execution["output"]["value"] == "free"


def test_computes_with_the_input_of_the_user_for_a_field_without_recovered_value(user_client):
    execution = execute(user_client, {"context": {"date_evaluation": "2030-01-01T00:00:00"}})
    assert execution["execution_context"]["input"]["context"]["date_evaluation"] == "2030-01-01T00:00:00"
    assert execution["output"]["value"] == "not_eligible"
