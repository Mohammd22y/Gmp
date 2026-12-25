import json
import os
import random
import time
from pathlib import Path
import requests
import telebot
from telebot.types import Message

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
ADMIN_ID = int(os.environ.get("MY_ID", "7971982813"))
DATA_DIR = Path(os.environ.get("DATA_DIR", "."))
DATA_DIR.mkdir(parents=True, exist_ok=True)

ACCESS_FILE = DATA_DIR / "access.json"
NOTES_FILE = DATA_DIR / "notes.json"

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

ROASTS = [
    "الجنبرة نص البرمجة، والباقي لوجات.",
    "إذا البوت رد من أول مرة، غالباً في شي عم يشتغل بالغلط.",
    "ConnectionAbortedError (103) كان عم يختبر صبرك، مو أكثر.",
    "على السيرفر ما في تجميد خلفية ولا أعذار بطارية.",
]


def load_access() -> dict:
    if not ACCESS_FILE.exists():
        return {"approved": [ADMIN_ID], "pending": []}
    data = json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
    data.setdefault("approved", [ADMIN_ID])
    data.setdefault("pending", [])
    if ADMIN_ID not in data["approved"]:
        data["approved"].append(ADMIN_ID)
    return data


def save_access(data: dict) -> None:
    ACCESS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_notes() -> list[str]:
    if not NOTES_FILE.exists():
        return []
    return json.loads(NOTES_FILE.read_text(encoding="utf-8"))


def save_notes(notes: list[str]) -> None:
    NOTES_FILE.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def check_access(message: Message) -> bool:
    uid = message.from_user.id if message.from_user else 0
    acc = load_access()
    if is_admin(uid) or uid in acc["approved"]:
        return True
    if uid not in acc["pending"]:
        acc["pending"].append(uid)
        save_access(acc)
        bot.send_message(ADMIN_ID, f"طلب دخول جديد من المستخدم: {uid}\nللموافقة: /approve {uid}")
    bot.send_message(message.chat.id, "حسابك بانتظار موافقة الأدمن.")
    return False


@bot.message_handler(commands=["start"])
def cmd_start(message: Message) -> None:
    if not check_access(message):
        return
    bot.send_message(
        message.chat.id,
        "أهلاً بك في @Ganbrajbot\n"
        "الأوامر: /ping /janbara /flip /roll /note /notes /delnote /clearnotes\n"
        "أوامر الأدمن: /approve /users /stats",
    )


@bot.message_handler(commands=["ping"])
def cmd_ping(message: Message) -> None:
    if not check_access(message):
        return
    bot.send_message(message.chat.id, "pong")


@bot.message_handler(commands=["janbara"])
def cmd_janbara(message: Message) -> None:
    if not check_access(message):
        return
    bot.send_message(message.chat.id, random.choice(ROASTS))


@bot.message_handler(commands=["flip"])
def cmd_flip(message: Message) -> None:
    if not check_access(message):
        return
    bot.send_message(message.chat.id, random.choice(["ملك", "كتابة"]))


@bot.message_handler(commands=["roll"])
def cmd_roll(message: Message) -> None:
    if not check_access(message):
        return
    parts = (message.text or "").split(maxsplit=1)
    sides = int(parts[1]) if len(parts) > 1 and parts[1].strip().isdigit() and int(parts[1].strip()) >= 2 else 6
    bot.send_message(message.chat.id, f"{random.randint(1, sides)} (من {sides})")


@bot.message_handler(commands=["note"])
def cmd_note(message: Message) -> None:
    if not check_access(message):
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        bot.send_message(message.chat.id, "اكتب: /note نص الملاحظة")
        return
    notes = load_notes()
    notes.append(parts[1].strip())
    save_notes(notes)
    bot.send_message(message.chat.id, f"تم الحفظ (#{len(notes)}).")


@bot.message_handler(commands=["notes"])
def cmd_notes(message: Message) -> None:
    if not check_access(message):
        return
    notes = load_notes()
    if not notes:
        bot.send_message(message.chat.id, "لا توجد ملاحظات.")
        return
    text = "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notes))
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=["delnote"])
def cmd_delnote(message: Message) -> None:
    if not check_access(message):
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        bot.send_message(message.chat.id, "اكتب: /delnote 1")
        return
    idx = int(parts[1].strip()) - 1
    notes = load_notes()
    if idx < 0 or idx >= len(notes):
        bot.send_message(message.chat.id, "رقم الملاحظة غير موجود.")
        return
    removed = notes.pop(idx)
    save_notes(notes)
    bot.send_message(message.chat.id, f"انحذفت: {removed}")


@bot.message_handler(commands=["clearnotes"])
def cmd_clearnotes(message: Message) -> None:
    if not check_access(message):
        return
    save_notes([])
    bot.send_message(message.chat.id, "تم مسح كل الملاحظات.")


@bot.message_handler(commands=["approve"])
def cmd_approve(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "هذا الأمر للأدمن فقط.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        bot.send_message(message.chat.id, "اكتب: /approve 123456789")
        return
    uid = int(parts[1].strip())
    acc = load_access()
    if uid not in acc["approved"]:
        acc["approved"].append(uid)
    if uid in acc["pending"]:
        acc["pending"].remove(uid)
    save_access(acc)
    bot.send_message(message.chat.id, f"تم اعتماد {uid}.")


@bot.message_handler(commands=["users"])
def cmd_users(message: Message) -> None:
    if not check_access(message):
        return
    if not message.from_user or not is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "هذا الأمر للأدمن فقط.")
        return
    approved = load_access()["approved"]
    text = "المعتمدون:\n" + "\n".join(f"- {u}" for u in approved)
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=["stats"])
def cmd_stats(message: Message) -> None:
    if not check_access(message):
        return
    if not message.from_user or not is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "هذا الأمر للأدمن فقط.")
        return
    acc = load_access()
    notes = load_notes()
    msg = "\n".join([
        "الإحصائيات:",
        f"- المعتمدون: {len(acc['approved'])}",
        f"- المعلقون: {len(acc['pending'])}",
        f"- الملاحظات: {len(notes)}",
    ])
    bot.send_message(message.chat.id, msg)


def poll_loop() -> None:
    offset = 0
    base_url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    session = requests.Session()
    while True:
        try:
            resp = session.get(
                base_url,
                params={"offset": offset, "timeout": 25},
                headers={"Connection": "close"},
                timeout=35,
            )
            resp.raise_for_status()
            payload = resp.json()
            for item in payload.get("result", []):
                offset = item["update_id"] + 1
                update = telebot.types.Update.de_json(item)
                bot.process_new_updates([update])
        except Exception as exc:
            print(f"Polling retry: {exc}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    print("Ganbrajbot worker started", flush=True)
    poll_loop()
