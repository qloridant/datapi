import importlib

import pytest
from fastapi.testclient import TestClient
from starlette.routing import Mount

from api import server

USER_PAGES = ["/user/login", "/user/algorithms", "/user/execute/pass_culture"]


def reload_with_front(monkeypatch, front_dir):
    monkeypatch.setenv("FRONT_DIR", str(front_dir))
    return importlib.reload(server)


@pytest.fixture
def generated(tmp_path, monkeypatch):
    (tmp_path / "200.html").write_text("<title>fallback</title>")
    (tmp_path / "index.html").write_text("<title>catalogue</title>")
    return reload_with_front(monkeypatch, tmp_path)


@pytest.mark.parametrize("path", USER_PAGES)
def test_a_user_page_is_the_fallback_page_of_the_front_without_session(generated, path):
    response = TestClient(generated.app).get(path)
    assert response.status_code == 200
    assert response.text == "<title>fallback</title>"


def test_the_root_serves_the_generated_site(generated):
    assert TestClient(generated.app).get("/").text == "<title>catalogue</title>"


def test_the_mount_of_the_front_is_the_last_route(generated):
    last = generated.app.routes[-1]
    assert isinstance(last, Mount) and last.path == ""


def test_the_data_routes_keep_their_session_check(generated):
    assert TestClient(generated.app).get("/user/catalog").status_code == 401


@pytest.mark.parametrize("path", USER_PAGES)
def test_a_user_page_names_the_task_to_run_when_the_front_is_not_generated(tmp_path, monkeypatch, path):
    without_front = reload_with_front(monkeypatch, tmp_path / "missing")
    response = TestClient(without_front.app).get(path)
    assert response.status_code == 503
    assert "front:generate" in response.json()["detail"]
