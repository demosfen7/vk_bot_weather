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
