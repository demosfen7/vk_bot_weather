import json
from pathlib import Path
from typing import Optional

USERS_FILE = Path("users.json")

_DEFAULT_USER = {"home_city": None, "state": None, "compare_city1": None}


def _load() -> dict:
    if not USERS_FILE.exists():
        return {}
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return {}


def _save(data: dict) -> None:
    USERS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_user(user_id: int) -> dict:
    """Return a snapshot of user data. Changes to the returned dict are not persisted."""
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = dict(_DEFAULT_USER)
        _save(data)
    return data[uid]


def _set_field(user_id: int, field: str, value) -> None:
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = dict(_DEFAULT_USER)
    data[uid][field] = value
    _save(data)


def set_state(user_id: int, state: Optional[str]) -> None:
    _set_field(user_id, "state", state)


def set_home_city(user_id: int, city: Optional[str]) -> None:
    _set_field(user_id, "home_city", city)


def set_compare_city1(user_id: int, city: Optional[str]) -> None:
    _set_field(user_id, "compare_city1", city)
