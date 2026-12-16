import pytest

from commitcheck.checker import Config
from commitcheck.web import MAX_CHARS, config_from_env, create_app


@pytest.fixture
def client():
    return create_app(Config()).test_client()


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Commit Check" in response.data


def test_health(client):
    assert client.get("/health").get_json()["status"] == "ok"


def test_config_endpoint():
    app = create_app(Config(max_length=50, require_scope=True))
    data = app.test_client().get("/config").get_json()
    assert data["max_header_length"] == 50
    assert data["require_scope"] is True


def test_api_check_good_message(client):
    response = client.post("/api/check", json={"message": "feat(api): add login"})
    assert response.get_json()["valid"] is True


def test_api_check_bad_message(client):
    data = client.post("/api/check", json={"message": "Fixed stuff."}).get_json()
    assert data["valid"] is False
    assert data["score"] < 100


def test_api_rejects_a_non_text_message(client):
    assert client.post("/api/check", json={"message": 5}).status_code == 400


def test_api_rejects_a_huge_message(client):
    response = client.post("/api/check", json={"message": "a" * (MAX_CHARS + 1)})
    assert response.status_code == 400


def test_api_survives_bad_json(client):
    assert client.post("/api/check", data="not json").status_code == 200


def test_batch(client):
    data = client.post("/api/batch", json={"messages": "feat: a\nFixed stuff."}).get_json()
    assert (data["total"], data["passed"]) == (2, 1)


def test_batch_rejects_a_huge_input(client):
    response = client.post("/api/batch", json={"messages": "a" * (MAX_CHARS + 1)})
    assert response.status_code == 400


def test_config_from_env_defaults():
    config = config_from_env({})
    assert config.max_length == 72
    assert "feat" in config.allowed_types


def test_config_from_env_custom():
    config = config_from_env(
        {"MAX_HEADER_LENGTH": "50", "ALLOWED_TYPES": "A, b", "REQUIRE_SCOPE": "TRUE"}
    )
    assert config.max_length == 50
    assert config.allowed_types == ("a", "b")
    assert config.require_scope is True


def test_config_from_env_rejects_text():
    with pytest.raises(ValueError, match="MAX_HEADER_LENGTH must be a whole number"):
        config_from_env({"MAX_HEADER_LENGTH": "abc"})


def test_config_from_env_rejects_tiny_numbers():
    with pytest.raises(ValueError, match="at least 10"):
        config_from_env({"MAX_HEADER_LENGTH": "3"})


def test_health_reports_the_build_commit(monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc1234def5678")
    data = create_app(Config()).test_client().get("/health").get_json()
    assert data["commit"] == "abc1234def5678"


def test_home_page_shows_the_short_commit(monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc1234def5678")
    page = create_app(Config()).test_client().get("/").data
    assert b"abc1234" in page
