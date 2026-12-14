"""
Telegram alerts for OilCast, in English and Arabic, with Confirm / False alarm buttons.

Uses the plain Telegram Bot API over HTTPS (no extra framework needed).
Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env. Never print the token.

Commands (run from the project folder):
  python src/alerts/telegram_alert.py --get-chat-id     wait for a message in the group, save its chat ID to .env
  python src/alerts/telegram_alert.py --listen 60       record button taps for 60 minutes
                                                        into evidence/testing/alert-responses.csv

Getting the group chat ID:
  1. Add the bot to the group.
  2. Run --get-chat-id, then send "/start@<bot name>" in the group while it waits.
  It prints the groups it saw and writes TELEGRAM_CHAT_ID to .env when there is exactly one.

Button taps are logged WITHOUT names: each tester gets a number ("tester-1", ...).
The list that links Telegram users to those numbers stays on this laptop in
data/raw/tester_ids.json (not committed).
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time

import requests
from dotenv import dotenv_values

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from forecast.risk import pct  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
ENV_FILE = os.path.join(ROOT, ".env")
RESPONSES_CSV = os.path.join(ROOT, "evidence", "testing", "alert-responses.csv")
TESTER_IDS = os.path.join(ROOT, "data", "raw", "tester_ids.json")
UAE = dt.timezone(dt.timedelta(hours=4), "UAE")
CAPTION_LIMIT = 1024  # Telegram's limit for a photo caption


# ---------------------------------------------------------------------------
# Talking to Telegram
# ---------------------------------------------------------------------------
def settings():
    values = dotenv_values(ENV_FILE)
    return values.get("TELEGRAM_BOT_TOKEN") or "", values.get("TELEGRAM_CHAT_ID") or ""


def call(method, token, files=None, http_timeout=60, **params):
    """Call one Bot API method. Errors are shown without the token."""
    response = requests.post(f"https://api.telegram.org/bot{token}/{method}", data=params, files=files,
                             timeout=http_timeout)
    answer = response.json()
    if not answer.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {answer.get('description')}")
    return answer["result"]


def updates(token, offset, kinds):
    """New updates from Telegram (waits up to 30 s). A network hiccup gives an empty list."""
    params = {"timeout": 30, "allowed_updates": json.dumps(kinds)}
    if offset:
        params["offset"] = offset
    try:
        return call("getUpdates", token, http_timeout=45, **params)
    except requests.RequestException:
        time.sleep(5)  # try again on the next loop
        return []


def save_chat_id(chat_id):
    """Write TELEGRAM_CHAT_ID=<id> into .env, keeping every other line as it is."""
    with open(ENV_FILE, encoding="utf-8") as f:
        text = f.read()
    if re.search(r"^TELEGRAM_CHAT_ID=.*$", text, flags=re.M):
        text = re.sub(r"^TELEGRAM_CHAT_ID=.*$", f"TELEGRAM_CHAT_ID={chat_id}", text, flags=re.M)
    else:
        text = text.rstrip("\n") + f"\nTELEGRAM_CHAT_ID={chat_id}\n"
    with open(ENV_FILE, "w", encoding="utf-8") as f:
        f.write(text)


def get_chat_id(wait_minutes=10):
    """Wait for messages to the bot and list the groups they came from."""
    token, _ = settings()
    if not token:
        print("TELEGRAM_BOT_TOKEN is empty in .env. Create a bot with @BotFather first.")
        return None
    bot = call("getMe", token)["username"]
    print(f"Waiting up to {wait_minutes} min. Send /start@{bot} in the group now.", flush=True)
    groups = {}
    offset = None
    deadline = time.time() + wait_minutes * 60
    while time.time() < deadline and not groups:
        for update in updates(token, offset, ["message", "my_chat_member"]):
            offset = update["update_id"] + 1
            message = update.get("message") or update.get("my_chat_member") or {}
            chat = message.get("chat", {})
            if chat.get("type") in ("group", "supergroup"):
                groups[chat["id"]] = chat.get("title")
    for chat_id, title in groups.items():
        print(f"   group '{title}': chat ID {chat_id}")
    if len(groups) == 1:
        chat_id = next(iter(groups))
        save_chat_id(chat_id)
        print("   saved TELEGRAM_CHAT_ID to .env")
        return chat_id
    print("   no single group found; nothing saved" if not groups else "   several groups: put the right ID in .env by hand")
    return None


# ---------------------------------------------------------------------------
# The alert text
# ---------------------------------------------------------------------------
def uae_time(when):
    return when.astimezone(UAE).strftime("%d %b %H:%M")


ARABIC_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر",
                 "نوفمبر", "ديسمبر"]


def uae_time_ar(when):
    t = when.astimezone(UAE)
    return f"{t.day} {ARABIC_MONTHS[t.month - 1]} {t:%H:%M}"


def build_caption(alert):
    """
    Short English + Arabic text (must fit Telegram's 1024-character photo caption).
    `alert` is a dict with:
      label, label_ar, where_en, where_ar, start (image time), zones (list of {name, name_ar,
      short, short_ar, share, first_arrival}), probability (0-1), confidence ("High"/"Medium"/"Low"),
      reason_en, reason_ar, hours
    """
    conf_ar = {"High": "عالية", "Medium": "متوسطة", "Low": "منخفضة"}[alert["confidence"]]
    at_risk = [z for z in alert["zones"] if z["share"] > 0]
    already = [z for z in at_risk if z["first_arrival"] <= alert["start"]]  # touched at the image time
    later = sorted([z for z in at_risk if z["first_arrival"] > alert["start"]], key=lambda z: z["first_arrival"])

    if at_risk:
        zones_en = "; ".join(f"{z['name']} {pct(z['share'])}" for z in at_risk)
        zones_ar = "؛ ".join(f"{z['name_ar']} {pct(z['share'])}" for z in at_risk)
        parts_en = [f"oil already at {z['short']}" for z in already]
        parts_ar = [f"الزيت موجود بالفعل عند {z['short_ar']}" for z in already]
        if later:
            parts_en.append(f"{later[0]['short']} from {uae_time(later[0]['first_arrival'])} UAE")
            parts_ar.append(f"{later[0]['short_ar']} من {uae_time_ar(later[0]['first_arrival'])} بتوقيت الإمارات")
        first_en, first_ar = "; ".join(parts_en), "؛ ".join(parts_ar)
    else:
        zones_en = f"none within {alert['hours']} h"
        zones_ar = f"لا توجد خلال {alert['hours']} ساعة"
        first_en = first_ar = "—"

    english = (
        f"⚠️ {alert['label']}: possible oil slick (OilCast)\n"
        f"Where: {alert['where_en']}\n"
        f"Zones at risk ({alert['hours']} h): {zones_en}\n"
        f"Earliest arrival: {first_en}\n"
        f"Probability: {alert['probability']:.0%} of forecast oil reaches a zone\n"
        f"Confidence: {alert['confidence']}. {alert['reason_en']}"
    )
    arabic = (
        f"⚠️ {alert['label_ar']}: بقعة زيت محتملة (أويل كاست)\n"
        f"الموقع: {alert['where_ar']}\n"
        f"المناطق المعرضة للخطر ({alert['hours']} ساعة): {zones_ar}\n"
        f"أقرب وصول: {first_ar}\n"
        f"الاحتمال: {alert['probability']:.0%} من الزيت المتوقع يصل إلى منطقة\n"
        f"الثقة: {conf_ar}. {alert['reason_ar']}"
    )
    return english + "\n\n" + arabic


def buttons(alert_id):
    return json.dumps({"inline_keyboard": [[
        {"text": "✅ Confirm / تأكيد", "callback_data": f"confirm|{alert_id}"},
        {"text": "❌ False alarm / إنذار خاطئ", "callback_data": f"false_alarm|{alert_id}"},
    ]]})


def send_alert(alert, map_path, alert_id, dry_run=False):
    """Send the map with the caption and buttons. With dry_run, only print the text."""
    caption = build_caption(alert)
    if len(caption) > CAPTION_LIMIT:
        raise ValueError(f"Alert text is {len(caption)} characters; Telegram allows {CAPTION_LIMIT}. Shorten it.")
    token, chat_id = settings()
    if dry_run or not token or not chat_id:
        why = "dry run" if dry_run else "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing in .env"
        print(f"   NOT sent ({why}). The alert would read:\n")
        print(caption)
        return False
    with open(map_path, "rb") as picture:
        call("sendPhoto", token, files={"photo": picture}, chat_id=chat_id, caption=caption,
             reply_markup=buttons(alert_id))
    print(f"   sent to Telegram (alert {alert_id})")
    return True


# ---------------------------------------------------------------------------
# Recording button taps
# ---------------------------------------------------------------------------
def anonymous_tester(user_id):
    """Turn a Telegram user ID into 'tester-N'. The lookup list stays on this laptop."""
    os.makedirs(os.path.dirname(TESTER_IDS), exist_ok=True)
    known = json.load(open(TESTER_IDS)) if os.path.exists(TESTER_IDS) else {}
    key = str(user_id)
    if key not in known:
        known[key] = f"tester-{len(known) + 1}"
        with open(TESTER_IDS, "w") as f:
            json.dump(known, f)
    return known[key]


def log_response(alert_id, answer, tester):
    new_file = not os.path.exists(RESPONSES_CSV)
    os.makedirs(os.path.dirname(RESPONSES_CSV), exist_ok=True)
    with open(RESPONSES_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["time_utc", "alert_id", "answer", "tester"])
        writer.writerow([dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), alert_id, answer, tester])


def listen(minutes):
    """Record Confirm / False alarm taps for a while."""
    token, _ = settings()
    print(f"Recording button taps for {minutes} min into {os.path.relpath(RESPONSES_CSV)} (Ctrl+C to stop)", flush=True)
    offset = None
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        for update in updates(token, offset, ["callback_query"]):
            offset = update["update_id"] + 1
            tap = update.get("callback_query")
            if not tap or "|" not in tap.get("data", ""):
                continue
            answer, alert_id = tap["data"].split("|", 1)
            tester = anonymous_tester(tap["from"]["id"])
            log_response(alert_id, answer, tester)
            call("answerCallbackQuery", token, callback_query_id=tap["id"], text="Thank you, recorded. شكراً، تم التسجيل.")
            print(f"   {tester}: {answer} ({alert_id})", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--get-chat-id", action="store_true", help="find the group chat ID and save it to .env")
    parser.add_argument("--wait", type=float, default=10, help="minutes to wait for --get-chat-id")
    parser.add_argument("--listen", type=float, metavar="MINUTES", help="record button taps for this many minutes")
    args = parser.parse_args()
    if args.get_chat_id:
        get_chat_id(args.wait)
    elif args.listen:
        listen(args.listen)
    else:
        parser.print_help()
