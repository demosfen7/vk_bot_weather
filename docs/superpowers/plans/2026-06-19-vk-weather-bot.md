# VK Weather Bot — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Добавить VK-бота с кнопочным интерфейсом поверх существующего `weather_app.py`, поддерживающего поиск по городу, домашний город, сравнение двух городов и геолокацию.

**Architecture:** Long Polling через библиотеку `vk-api`. Новые модули (`bot.py`, `handlers.py`, `storage.py`, `keyboard.py`) не трогают `weather_app.py`. Состояние диалога хранится в `users.json` рядом с исполняемыми файлами.

**Tech Stack:** Python 3.10+, vk-api 11.9.9, pytest, существующие зависимости проекта.

---

## Файловая карта

| Файл | Статус | Назначение |
|---|---|---|
| `weather_app.py` | без изменений | `get_coordinates`, `get_weather_by_coordinates`, `WeatherError` |
| `requirements.txt` | изменить | добавить `vk-api==11.9.9` |
| `.env` | изменить | добавить `VK_TOKEN`, `VK_GROUP_ID` |
| `storage.py` | создать | чтение/запись `users.json` |
| `keyboard.py` | создать | сборка JSON-клавиатур для VK |
| `handlers.py` | создать | логика обработки каждого сообщения |
| `bot.py` | создать | запуск Long Polling, маршрутизация событий |
| `tests/test_storage.py` | создать | юнит-тесты хранилища |
| `tests/test_keyboard.py` | создать | юнит-тесты клавиатур |
| `tests/test_handlers.py` | создать | юнит-тесты обработчиков (с моками) |

---

## Task 1: Зависимости и конфигурация

**Files:**
- Modify: `requirements.txt`
- Modify: `.env`

- [ ] **Step 1: Добавить vk-api в requirements.txt**

Открыть [requirements.txt](../../requirements.txt) и добавить строку:

```
requests==2.32.3
python-dotenv==1.0.1
colorama==0.4.6
vk-api==11.9.9
```

- [ ] **Step 2: Добавить переменные в .env**

Открыть `.env` и добавить в конец:

```
VK_TOKEN=вставить_токен_группы_здесь
VK_GROUP_ID=вставить_id_группы_здесь
```

_(Как получить токен и ID — см. `bot.md`)_

- [ ] **Step 3: Установить зависимости**

```powershell
pip install vk-api==11.9.9
```

Ожидаемый вывод:
```
Successfully installed vk-api-11.9.9 ...
```

- [ ] **Step 4: Commit**

```bash
git add requirements.txt .env
git commit -m "chore: add vk-api dependency and env variables"
```

---

## Task 2: storage.py

**Files:**
- Create: `storage.py`
- Create: `tests/test_storage.py`

- [ ] **Step 1: Написать тесты**

Создать файл `tests/test_storage.py`:

```python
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
```

- [ ] **Step 2: Запустить тесты — убедиться что падают**

```powershell
pytest tests/test_storage.py -v
```

Ожидаемый вывод: `ERROR` (модуль `storage` не существует)

- [ ] **Step 3: Создать storage.py**

```python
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


def set_home_city(user_id: int, city: str) -> None:
    _set_field(user_id, "home_city", city)


def set_compare_city1(user_id: int, city: Optional[str]) -> None:
    _set_field(user_id, "compare_city1", city)
```

- [ ] **Step 4: Запустить тесты — убедиться что проходят**

```powershell
pytest tests/test_storage.py -v
```

Ожидаемый вывод:
```
PASSED tests/test_storage.py::test_get_user_creates_default
PASSED tests/test_storage.py::test_get_user_persists
PASSED tests/test_storage.py::test_set_state
...
8 passed
```

- [ ] **Step 5: Commit**

```bash
git add storage.py tests/test_storage.py
git commit -m "feat: add user storage module with JSON persistence"
```

---

## Task 3: keyboard.py

**Files:**
- Create: `keyboard.py`
- Create: `tests/test_keyboard.py`

- [ ] **Step 1: Написать тесты**

Создать `tests/test_keyboard.py`:

```python
import json
import keyboard as kb

def test_main_menu_is_valid_json():
    result = json.loads(kb.main_menu())
    assert "buttons" in result

def test_main_menu_is_persistent():
    result = json.loads(kb.main_menu())
    assert result["one_time"] is False

def test_main_menu_has_required_text_buttons():
    result = json.loads(kb.main_menu())
    labels = [
        btn["action"]["label"]
        for row in result["buttons"]
        for btn in row
        if btn["action"].get("type") == "text"
    ]
    assert "🔍 Найти погоду" in labels
    assert "🏠 Мой город" in labels
    assert "⚖️ Сравнить два города" in labels

def test_main_menu_has_location_button():
    result = json.loads(kb.main_menu())
    types = [btn["action"]["type"] for row in result["buttons"] for btn in row]
    assert "location" in types

def test_cancel_menu_is_valid_json():
    result = json.loads(kb.cancel_menu())
    assert "buttons" in result

def test_cancel_menu_is_one_time():
    result = json.loads(kb.cancel_menu())
    assert result["one_time"] is True

def test_cancel_menu_has_cancel_button():
    result = json.loads(kb.cancel_menu())
    labels = [btn["action"]["label"] for row in result["buttons"] for btn in row]
    assert "❌ Отмена" in labels
```

- [ ] **Step 2: Запустить тесты — убедиться что падают**

```powershell
pytest tests/test_keyboard.py -v
```

Ожидаемый вывод: `ERROR` (модуль `keyboard` не существует)

- [ ] **Step 3: Создать keyboard.py**

```python
import json


def main_menu() -> str:
    keyboard = {
        "one_time": False,
        "buttons": [
            [
                {"action": {"type": "text", "label": "🔍 Найти погоду"}, "color": "primary"},
                {"action": {"type": "text", "label": "🏠 Мой город"}, "color": "primary"},
            ],
            [
                {"action": {"type": "text", "label": "⚖️ Сравнить два города"}, "color": "secondary"},
            ],
            [
                {"action": {"type": "location"}},
            ],
        ],
    }
    return json.dumps(keyboard, ensure_ascii=False)


def cancel_menu() -> str:
    keyboard = {
        "one_time": True,
        "buttons": [
            [
                {"action": {"type": "text", "label": "❌ Отмена"}, "color": "negative"},
            ]
        ],
    }
    return json.dumps(keyboard, ensure_ascii=False)
```

- [ ] **Step 4: Запустить тесты — убедиться что проходят**

```powershell
pytest tests/test_keyboard.py -v
```

Ожидаемый вывод:
```
PASSED tests/test_keyboard.py::test_main_menu_is_valid_json
...
7 passed
```

- [ ] **Step 5: Commit**

```bash
git add keyboard.py tests/test_keyboard.py
git commit -m "feat: add VK keyboard builder module"
```

---

## Task 4: handlers.py

**Files:**
- Create: `handlers.py`
- Create: `tests/test_handlers.py`

- [ ] **Step 1: Написать тесты**

Создать `tests/test_handlers.py`:

```python
from unittest.mock import MagicMock, patch
import pytest
import storage
import handlers

@pytest.fixture(autouse=True)
def tmp_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "USERS_FILE", tmp_path / "users.json")

@pytest.fixture
def vk():
    mock = MagicMock()
    mock.messages.send = MagicMock()
    return mock

MOCK_WEATHER_MSK = {
    "main": {"temp": 15.0, "feels_like": 13.0, "humidity": 60, "pressure": 1013},
    "weather": [{"description": "ясно", "main": "Clear", "icon": "01d"}],
    "wind": {"speed": 3.0, "deg": 180},
    "clouds": {"all": 10},
    "sys": {"country": "RU", "sunrise": 0, "sunset": 0},
    "name": "Москва",
    "coord": {"lat": 55.75, "lon": 37.62},
    "visibility": 10000,
    "timezone": 10800,
}

MOCK_WEATHER_BER = {
    **MOCK_WEATHER_MSK,
    "main": {**MOCK_WEATHER_MSK["main"], "temp": 20.0, "feels_like": 18.0, "humidity": 55},
    "weather": [{"description": "облачно", "main": "Clouds", "icon": "03d"}],
    "wind": {"speed": 2.0, "deg": 90},
    "sys": {"country": "DE", "sunrise": 0, "sunset": 0},
    "name": "Берлин",
}


def test_unknown_message_shows_menu(vk):
    handlers.handle_message(vk, 123, "привет")
    vk.messages.send.assert_called_once()
    kwargs = vk.messages.send.call_args.kwargs
    assert kwargs["user_id"] == 123
    assert "keyboard" in kwargs


def test_cancel_resets_state(vk):
    storage.set_state(123, "waiting_city")
    handlers.handle_message(vk, 123, "❌ Отмена")
    assert storage.get_user(123)["state"] is None


def test_find_city_button_sets_waiting_state(vk):
    handlers.handle_message(vk, 123, "🔍 Найти погоду")
    assert storage.get_user(123)["state"] == "waiting_city"


def test_compare_button_sets_waiting_city1_state(vk):
    handlers.handle_message(vk, 123, "⚖️ Сравнить два города")
    assert storage.get_user(123)["state"] == "waiting_city1"


def test_home_city_button_prompts_when_not_set(vk):
    handlers.handle_message(vk, 123, "🏠 Мой город")
    assert storage.get_user(123)["state"] == "waiting_home"
    kwargs = vk.messages.send.call_args.kwargs
    assert "город" in kwargs["message"].lower()


@patch("handlers.get_coordinates", return_value=(55.75, 37.62, "Москва", "RU"))
@patch("handlers.get_weather_by_coordinates", return_value=MOCK_WEATHER_MSK)
def test_home_city_button_shows_weather_when_set(mock_w, mock_c, vk):
    storage.set_home_city(123, "Москва")
    handlers.handle_message(vk, 123, "🏠 Мой город")
    assert storage.get_user(123)["state"] is None
    kwargs = vk.messages.send.call_args.kwargs
    assert "15" in kwargs["message"]


@patch("handlers.get_coordinates", return_value=(55.75, 37.62, "Москва", "RU"))
@patch("handlers.get_weather_by_coordinates", return_value=MOCK_WEATHER_MSK)
def test_city_search_in_waiting_state_returns_weather(mock_w, mock_c, vk):
    storage.set_state(123, "waiting_city")
    handlers.handle_message(vk, 123, "Москва")
    assert storage.get_user(123)["state"] is None
    kwargs = vk.messages.send.call_args.kwargs
    assert "15" in kwargs["message"]


@patch("handlers.get_coordinates", return_value=(55.75, 37.62, "Москва", "RU"))
@patch("handlers.get_weather_by_coordinates", return_value=MOCK_WEATHER_MSK)
def test_set_home_city_saves_and_shows_weather(mock_w, mock_c, vk):
    storage.set_state(123, "waiting_home")
    handlers.handle_message(vk, 123, "Москва")
    assert storage.get_user(123)["home_city"] == "Москва"
    assert storage.get_user(123)["state"] is None


def test_compare_first_city_advances_state(vk):
    storage.set_state(123, "waiting_city1")
    handlers.handle_message(vk, 123, "Москва")
    assert storage.get_user(123)["state"] == "waiting_city2"
    assert storage.get_user(123)["compare_city1"] == "Москва"


@patch("handlers.get_coordinates", side_effect=[
    (55.75, 37.62, "Москва", "RU"),
    (52.52, 13.40, "Берлин", "DE"),
])
@patch("handlers.get_weather_by_coordinates", side_effect=[MOCK_WEATHER_MSK, MOCK_WEATHER_BER])
def test_compare_second_city_shows_comparison(mock_w, mock_c, vk):
    storage.set_state(123, "waiting_city2")
    storage.set_compare_city1(123, "Москва")
    handlers.handle_message(vk, 123, "Берлин")
    assert storage.get_user(123)["state"] is None
    assert storage.get_user(123)["compare_city1"] is None
    kwargs = vk.messages.send.call_args.kwargs
    assert "Москва" in kwargs["message"]
    assert "Берлин" in kwargs["message"]


@patch("handlers.get_weather_by_coordinates", return_value=MOCK_WEATHER_MSK)
def test_geo_message_returns_weather(mock_w, vk):
    geo = {"coordinates": {"latitude": 55.75, "longitude": 37.62}}
    handlers.handle_message(vk, 123, "", geo=geo)
    vk.messages.send.assert_called_once()
    kwargs = vk.messages.send.call_args.kwargs
    assert "15" in kwargs["message"]


@patch("handlers.get_coordinates", side_effect=Exception("город не найден"))
def test_city_not_found_sends_error_message(mock_c, vk):
    storage.set_state(123, "waiting_city")
    handlers.handle_message(vk, 123, "ххх")
    kwargs = vk.messages.send.call_args.kwargs
    assert "❌" in kwargs["message"]
```

- [ ] **Step 2: Запустить тесты — убедиться что падают**

```powershell
pytest tests/test_handlers.py -v
```

Ожидаемый вывод: `ERROR` (модуль `handlers` не существует)

- [ ] **Step 3: Создать handlers.py**

```python
import random
from datetime import datetime
from typing import Optional

from weather_app import get_coordinates, get_weather_by_coordinates, WeatherError
import storage
import keyboard as kb


def _send(vk, user_id: int, text: str, keyboard: str = None) -> None:
    params = {
        "user_id": user_id,
        "message": text,
        "random_id": random.getrandbits(31),
    }
    if keyboard is not None:
        params["keyboard"] = keyboard
    vk.messages.send(**params)


def _fmt_sign(t: float) -> str:
    return f"+{t:.0f}" if t >= 0 else f"{t:.0f}"


def _format_weather(city: str, country: str, w: dict) -> str:
    temp    = w["main"]["temp"]
    feels   = w["main"]["feels_like"]
    hum     = w["main"]["humidity"]
    wind    = w["wind"]["speed"]
    clouds  = w["clouds"]["all"]
    desc    = w["weather"][0]["description"]
    updated = datetime.now().strftime("%H:%M")
    return (
        f"🌤 Погода в {city}, {country}\n\n"
        f"🌡 Температура: {_fmt_sign(temp)}°C (ощущается как {_fmt_sign(feels)}°C)\n"
        f"💧 Влажность: {hum}%\n"
        f"💨 Ветер: {wind} м/с\n"
        f"☁️ Облачность: {clouds}%\n"
        f"📋 {desc}\n\n"
        f"🕐 Обновлено: {updated}"
    )


def _format_comparison(name1: str, w1: dict, name2: str, w2: dict) -> str:
    t1, t2   = w1["main"]["temp"], w2["main"]["temp"]
    h1, h2   = w1["main"]["humidity"], w2["main"]["humidity"]
    wi1, wi2 = w1["wind"]["speed"], w2["wind"]["speed"]
    d1, d2   = w1["weather"][0]["description"], w2["weather"][0]["description"]
    c1       = w1.get("sys", {}).get("country", "")
    c2       = w2.get("sys", {}).get("country", "")

    diff = t2 - t1
    if abs(diff) < 0.5:
        conclusion = "Температура примерно одинакова"
    elif diff > 0:
        conclusion = f"В {name2} теплее на {abs(diff):.0f}°C"
    else:
        conclusion = f"В {name1} теплее на {abs(diff):.0f}°C"

    return (
        f"⚖️ Сравнение погоды\n\n"
        f"📍 {name1}, {c1}:\n"
        f"🌡 {_fmt_sign(t1)}°C  💧 {h1}%  💨 {wi1} м/с\n"
        f"📋 {d1}\n\n"
        f"📍 {name2}, {c2}:\n"
        f"🌡 {_fmt_sign(t2)}°C  💧 {h2}%  💨 {wi2} м/с\n"
        f"📋 {d2}\n\n"
        f"🏆 {conclusion}"
    )


def _fetch_and_send_weather(vk, user_id: int, city: str) -> None:
    try:
        lat, lon, found_name, country = get_coordinates(city)
    except (WeatherError, Exception) as e:
        _send(vk, user_id, f"❌ {e}", kb.main_menu())
        return
    w = get_weather_by_coordinates(lat, lon)
    if not w:
        _send(vk, user_id, "❌ Не удалось получить данные. Попробуйте позже.", kb.main_menu())
        return
    _send(vk, user_id, _format_weather(found_name, w["sys"]["country"], w), kb.main_menu())


def _handle_geo(vk, user_id: int, geo: dict) -> None:
    try:
        lat = float(geo["coordinates"]["latitude"])
        lon = float(geo["coordinates"]["longitude"])
    except (KeyError, TypeError, ValueError):
        _send(vk, user_id, "❌ Не удалось определить координаты.", kb.main_menu())
        return
    w = get_weather_by_coordinates(lat, lon)
    if not w:
        _send(vk, user_id, "❌ Не удалось получить данные. Попробуйте позже.", kb.main_menu())
        return
    city    = w.get("name") or f"{lat:.4f}, {lon:.4f}"
    country = w.get("sys", {}).get("country", "")
    _send(vk, user_id, _format_weather(city, country, w), kb.main_menu())


def _handle_compare(vk, user_id: int, city2: str, city1: str) -> None:
    storage.set_state(user_id, None)
    storage.set_compare_city1(user_id, None)

    try:
        lat1, lon1, name1, _ = get_coordinates(city1)
    except (WeatherError, Exception) as e:
        _send(vk, user_id, f"❌ Первый город: {e}", kb.main_menu())
        return
    w1 = get_weather_by_coordinates(lat1, lon1)
    if not w1:
        _send(vk, user_id, "❌ Не удалось получить данные по первому городу.", kb.main_menu())
        return

    try:
        lat2, lon2, name2, _ = get_coordinates(city2)
    except (WeatherError, Exception) as e:
        _send(vk, user_id, f"❌ Второй город: {e}", kb.main_menu())
        return
    w2 = get_weather_by_coordinates(lat2, lon2)
    if not w2:
        _send(vk, user_id, "❌ Не удалось получить данные по второму городу.", kb.main_menu())
        return

    _send(vk, user_id, _format_comparison(name1, w1, name2, w2), kb.main_menu())


def handle_message(vk, user_id: int, text: str, geo: Optional[dict] = None) -> None:
    if geo:
        _handle_geo(vk, user_id, geo)
        return

    user  = storage.get_user(user_id)
    state = user["state"]

    if text == "🔍 Найти погоду":
        storage.set_state(user_id, "waiting_city")
        _send(vk, user_id, "Введите название города:", kb.cancel_menu())
        return

    if text == "🏠 Мой город":
        home = user["home_city"]
        if home:
            _fetch_and_send_weather(vk, user_id, home)
        else:
            storage.set_state(user_id, "waiting_home")
            _send(vk, user_id, "Домашний город не задан. Введите название вашего города:", kb.cancel_menu())
        return

    if text == "⚖️ Сравнить два города":
        storage.set_state(user_id, "waiting_city1")
        _send(vk, user_id, "Введите первый город:", kb.cancel_menu())
        return

    if text == "❌ Отмена":
        storage.set_state(user_id, None)
        storage.set_compare_city1(user_id, None)
        _send(vk, user_id, "Отменено.", kb.main_menu())
        return

    if state == "waiting_city":
        storage.set_state(user_id, None)
        _fetch_and_send_weather(vk, user_id, text)
        return

    if state == "waiting_home":
        storage.set_state(user_id, None)
        try:
            lat, lon, found_name, country = get_coordinates(text)
        except (WeatherError, Exception) as e:
            _send(vk, user_id, f"❌ {e}", kb.main_menu())
            return
        w = get_weather_by_coordinates(lat, lon)
        if not w:
            _send(vk, user_id, "❌ Не удалось получить данные. Попробуйте позже.", kb.main_menu())
            return
        storage.set_home_city(user_id, found_name)
        _send(vk, user_id,
              f"✅ Домашний город сохранён: {found_name}\n\n" + _format_weather(found_name, w["sys"]["country"], w),
              kb.main_menu())
        return

    if state == "waiting_city1":
        storage.set_compare_city1(user_id, text)
        storage.set_state(user_id, "waiting_city2")
        _send(vk, user_id, "Введите второй город:", kb.cancel_menu())
        return

    if state == "waiting_city2":
        _handle_compare(vk, user_id, text, user["compare_city1"])
        return

    _send(vk, user_id, "Привет! Выберите действие:", kb.main_menu())
```

- [ ] **Step 4: Запустить тесты — убедиться что проходят**

```powershell
pytest tests/test_handlers.py -v
```

Ожидаемый вывод:
```
PASSED tests/test_handlers.py::test_unknown_message_shows_menu
PASSED tests/test_handlers.py::test_cancel_resets_state
...
13 passed
```

- [ ] **Step 5: Запустить все тесты**

```powershell
pytest tests/ -v
```

Ожидаемый вывод: все тесты PASSED, 0 failed.

- [ ] **Step 6: Commit**

```bash
git add handlers.py tests/test_handlers.py
git commit -m "feat: add message handlers with state machine"
```

---

## Task 5: bot.py — точка входа

**Files:**
- Create: `bot.py`

Этот файл нельзя покрыть юнит-тестами без реального VK-аккаунта. Тестируем вручную после запуска.

- [ ] **Step 1: Создать bot.py**

```python
import os
import sys

import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from dotenv import load_dotenv

import handlers

load_dotenv()

VK_TOKEN    = os.getenv("VK_TOKEN")
VK_GROUP_ID = os.getenv("VK_GROUP_ID")


def _check_env() -> None:
    missing = [k for k, v in {"VK_TOKEN": VK_TOKEN, "VK_GROUP_ID": VK_GROUP_ID}.items() if not v]
    if missing:
        print(f"Ошибка: не заданы переменные окружения: {', '.join(missing)}")
        print("Добавьте их в файл .env")
        sys.exit(1)


def main() -> None:
    _check_env()

    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk         = vk_session.get_api()
    longpoll   = VkBotLongPoll(vk_session, int(VK_GROUP_ID))

    print("Бот запущен. Long Polling...")

    for event in longpoll.listen():
        if event.type != VkBotEventType.MESSAGE_NEW:
            continue

        msg     = event.object.message
        user_id = msg["from_id"]
        text    = msg.get("text", "").strip()
        geo     = msg.get("geo")

        try:
            handlers.handle_message(vk, user_id, text, geo)
        except Exception as e:
            print(f"[ERROR] user={user_id} text={text!r}: {e}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Проверить запуск (без VK-токена ожидаем ошибку с подсказкой)**

```powershell
python bot.py
```

Если `VK_TOKEN` и `VK_GROUP_ID` ещё не заполнены в `.env`:
```
Ошибка: не заданы переменные окружения: VK_TOKEN, VK_GROUP_ID
Добавьте их в файл .env
```

Это ожидаемо — токен получаем по инструкции из `bot.md`.

- [ ] **Step 3: Commit**

```bash
git add bot.py
git commit -m "feat: add VK bot entry point with Long Polling"
```

---

## Task 6: Ручная проверка с реальным VK

После заполнения `.env` реальными значениями (см. `bot.md`):

- [ ] **Step 1: Запустить бота**

```powershell
python bot.py
```

Ожидаемый вывод:
```
Бот запущен. Long Polling...
```

- [ ] **Step 2: Проверить главное меню**

Написать боту в VK любое сообщение → должны появиться 3 кнопки + кнопка геолокации.

- [ ] **Step 3: Проверить поиск города**

Нажать 🔍 Найти погоду → написать «Москва» → бот отвечает погодой.

- [ ] **Step 4: Проверить домашний город**

Нажать 🏠 Мой город → написать «Берлин» → бот сохраняет и показывает погоду.
Нажать 🏠 Мой город снова → бот сразу показывает погоду в Берлине.

- [ ] **Step 5: Проверить сравнение**

Нажать ⚖️ Сравнить → написать «Москва» → написать «Берлин» → бот показывает сравнение.

- [ ] **Step 6: Проверить геолокацию**

Нажать кнопку геолокации → отправить местоположение → бот показывает погоду.

- [ ] **Step 7: Проверить отмену**

Нажать 🔍 Найти погоду → нажать ❌ Отмена → бот возвращает главное меню.

- [ ] **Step 8: Финальный коммит**

```bash
git add .
git commit -m "feat: complete VK weather bot with keyboard, state machine, and geo support"
```
