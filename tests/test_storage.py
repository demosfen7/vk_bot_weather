import pytest
import storage

@pytest.fixture(autouse=True)
def tmp_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "USERS_FILE", tmp_path / "users.json")

def test_get_user_creates_default():
    user = storage.get_user(123)
    assert user == {"home_city": None, "state": None, "compare_city1": None}

def test_get_user_persists():
    storage.get_user(123)
    user = storage.get_user(123)
    assert user["state"] is None

def test_set_state():
    storage.set_state(123, "waiting_city")
    assert storage.get_user(123)["state"] == "waiting_city"

def test_set_state_to_none():
    storage.set_state(123, "waiting_city")
    storage.set_state(123, None)
    assert storage.get_user(123)["state"] is None

def test_set_home_city():
    storage.set_home_city(123, "Москва")
    assert storage.get_user(123)["home_city"] == "Москва"

def test_set_compare_city1():
    storage.set_compare_city1(123, "Берлин")
    assert storage.get_user(123)["compare_city1"] == "Берлин"

def test_multiple_users_isolated():
    storage.set_home_city(111, "Москва")
    storage.set_home_city(222, "Берлин")
    assert storage.get_user(111)["home_city"] == "Москва"
    assert storage.get_user(222)["home_city"] == "Берлин"

def test_corrupted_file_returns_default(tmp_path, monkeypatch):
    f = tmp_path / "users.json"
    f.write_text("NOT JSON", encoding="utf-8")
    monkeypatch.setattr(storage, "USERS_FILE", f)
    user = storage.get_user(123)
    assert user["home_city"] is None
