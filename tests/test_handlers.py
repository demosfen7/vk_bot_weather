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
