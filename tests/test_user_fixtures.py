import pytest

from tests.conftest import load_front_fixture

# Identifiers and durations of one execution
VOLATILE = ("execution_context", "metrics")


@pytest.mark.parametrize(
    "name, path",
    [
        ("pivot", "/user/pivot"),
        ("apiparticulier", "/user/apiparticulier"),
        ("catalog", "/user/catalog"),
        ("manifest", "/user/catalog/pass_culture"),
    ],
)
def test_a_user_route_answers_its_fixture(user_client, name, path):
    assert user_client.get(path).json() == load_front_fixture(name)


def test_the_execution_of_the_fixture_input_answers_its_fixture(user_client):
    execution = user_client.post("/user/execute/pass_culture", json={"input": load_front_fixture("execute-input")}).json()
    assert {key: value for key, value in execution.items() if key not in VOLATILE} == load_front_fixture("execute")
