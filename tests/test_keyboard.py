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
