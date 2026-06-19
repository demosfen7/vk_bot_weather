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
