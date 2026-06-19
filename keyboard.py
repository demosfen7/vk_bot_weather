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
