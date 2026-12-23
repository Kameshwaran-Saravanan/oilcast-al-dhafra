"""
Telegram alerts for OilCast, in English and Arabic, with three answer buttons:
"I can see oil", "No oil seen" and "Can't check".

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

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
ENV_FILE = os.path.join(ROOT, ".env")
RESPONSES_CSV = os.path.join(ROOT, "evidence", "testing", "alert-responses.csv")
TESTER_IDS = os.path.join(ROOT, "data", "raw", "tester_ids.json")
UAE = dt.timezone(dt.timedelta(hours=4), "UAE")
CAPTION_LIMIT = 1024  # Telegram's limit for a photo caption
TEXT_LIMIT = 4096  # Telegram's limit for a text message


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
ARABIC_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر",
                 "نوفمبر", "ديسمبر"]

# Plain levels for a zone, from the share of forecast oil that reaches it
LIKELY_FROM = 0.30  # 30% or more  -> LIKELY
POSSIBLE_FROM = 0.05  # 5% to 30%  -> POSSIBLE, under 5% -> UNLIKELY
LEVEL_WORDS = {"LIKELY": "مرجّح", "POSSIBLE": "ممكن", "UNLIKELY": "غير مرجّح"}
SURE_AR = {"High": "عالٍ", "Medium": "متوسط", "Low": "منخفض"}

# Everyday words for a share of the oil: (share, English, Arabic)
SHARE_WORDS = [
    (0.10, "about 1 in 10 parts of the oil", "نحو عُشر الزيت"),
    (0.20, "about 1 in 5 parts of the oil", "نحو خُمس الزيت"),
    (0.25, "about a quarter of the oil", "نحو ربع الزيت"),
    (1 / 3, "about a third of the oil", "نحو ثلث الزيت"),
    (0.50, "about half of the oil", "نحو نصف الزيت"),
    (2 / 3, "about two thirds of the oil", "نحو ثلثي الزيت"),
    (0.75, "about three quarters of the oil", "نحو ثلاثة أرباع الزيت"),
    (0.95, "almost all of the oil", "معظم الزيت تقريباً"),
]


def zone_level(share):
    if share >= LIKELY_FROM:
        return "LIKELY"
    return "POSSIBLE" if share >= POSSIBLE_FROM else "UNLIKELY"


def share_words(share):
    """A share of the oil in everyday words, in English and Arabic."""
    if share < 0.01:
        return "less than 1 in 100 parts of the oil", "أقل من 1 من كل 100 جزء من الزيت"
    if share < 0.075:
        n = round(share * 100)
        return f"about {n} in 100 parts of the oil", f"نحو {n} من كل 100 جزء من الزيت"
    _, en, ar = min(SHARE_WORDS, key=lambda w: abs(w[0] - share))
    return en, ar


def night_of(evening):
    """'4–5 Dec' for the night after `evening` (a date); '30 Nov–1 Dec' across a month."""
    morning = evening + dt.timedelta(days=1)
    if evening.month == morning.month:
        en = f"{evening.day}–{morning.day} {morning:%b}"
        ar = f"{evening.day}–{morning.day} {ARABIC_MONTHS[morning.month - 1]}"
    else:
        en = f"{evening.day} {evening:%b}–{morning.day} {morning:%b}"
        ar = f"{evening.day} {ARABIC_MONTHS[evening.month - 1]}–{morning.day} {ARABIC_MONTHS[morning.month - 1]}"
    return en, ar


def plain_time(when):
    """
    '23 Oct, about 7 pm UAE time' and the Arabic version (rounded to the nearest hour).
    From 23:30 to 00:30 UAE time it says 'around midnight, night of 4–5 Dec', because
    "about 12 am" is easy to read as noon or as the wrong day.
    """
    local = when.astimezone(UAE)
    minutes = local.hour * 60 + local.minute
    if minutes >= 23 * 60 + 30 or minutes <= 30:
        evening = local.date() if local.hour == 23 else local.date() - dt.timedelta(days=1)
        en, ar = night_of(evening)
        return (f"around midnight, night of {en} (UAE time)",
                f"نحو منتصف الليل، ليلة {ar} بتوقيت الإمارات")
    t = local + dt.timedelta(minutes=30)
    t = t.replace(minute=0, second=0, microsecond=0)
    hour12 = t.hour % 12 or 12
    en = f"{t.day} {t:%b}, about {hour12} {'am' if t.hour < 12 else 'pm'} UAE time"
    if t.hour == 0:
        part = "ليلاً"
    elif t.hour < 12:
        part = "صباحاً"
    elif t.hour == 12:
        part = "ظهراً"
    else:
        part = "مساءً"
    ar = f"{t.day} {ARABIC_MONTHS[t.month - 1]} نحو {hour12} {part} بتوقيت الإمارات"
    return en, ar


def plain_period(hours):
    """'3 days' / '3 أيام' when the window is whole days, otherwise hours."""
    if hours % 24 == 0:
        days = hours // 24
        return (f"{days} days", f"{days} أيام") if days > 1 else ("1 day", "يوم واحد")
    return f"{hours} hours", f"{hours} ساعة"


def arabic_line_ok(line):
    """
    True when the first letter or digit of the line is Arabic. A line that starts with
    Latin text or a number (e.g. "Sentinel-1 2026-12-16 ...") is laid out left-to-right
    by phones, so it reads in the wrong order. Emoji, bullets and spaces are skipped.
    """
    import unicodedata
    for ch in line:
        kind = unicodedata.bidirectional(ch)
        if kind in ("AL", "R"):  # Arabic (or Hebrew) letter: fine
            return True
        if kind in ("L", "EN", "AN"):  # Latin letter or a number first: not fine
            return False
    return True  # no letters or digits at all (e.g. an empty line)


def check_arabic_lines(text):
    """Raise an error if any Arabic line would start with Latin text or a number."""
    bad = [line for line in text.splitlines() if not arabic_line_ok(line)]
    if bad:
        raise ValueError("Arabic line starts with Latin text or a number: " + " | ".join(bad))


def first_arrival_line(alert):
    """
    Alert version 4: the arrival time comes first, on one line right under the title.

    - If oil is already inside one or more zones at the image time:
        "⏰ Oil is already near the Umm Al Quwain coast." and, if another zone is reached
        later, on the same line: " Naqa'a desalination area (approx.): first oil could
        arrive 23 Oct, about 7 pm UAE time."
    - Otherwise, the earliest first arrival among all zones:
        "⏰ First oil could reach Shuweihat coast: 5 Dec, about 1 am UAE time"
    Times use plain_time(), so 23:30 to 00:30 reads "around midnight, night of 4–5 Dec".
    Island shores outside our zones are not counted. Returns (None, None) when no zone is reached.
    """
    reached = [z for z in alert["zones"] if z["share"] > 0 and z.get("first_arrival")]
    if not reached:
        return None, None
    already = [z for z in reached if z["first_arrival"] <= alert["start"]]  # oil inside at the image time
    later = sorted([z for z in reached if z["first_arrival"] > alert["start"]], key=lambda z: z["first_arrival"])

    if not already:  # nothing there yet: the earliest arrival
        first = later[0]
        t_en, t_ar = plain_time(first["first_arrival"])
        return (f"⏰ First oil could reach {first['name']}: {t_en}",
                f"⏰ قد يصل أول زيت إلى {first['name_ar']}: {t_ar}")

    # Oil already near a zone. "the Umm Al Quwain coast": add "coast" only if the name lacks it.
    names_en = [z["name"] if "coast" in z["name"].lower() else f"{z['name']} coast" for z in already]
    en = f"⏰ Oil is already near the {' and the '.join(names_en)}."
    ar = f"⏰ الزيت موجود بالفعل قرب {' و'.join(z['name_ar'] for z in already)}."
    if later:  # the next zone the oil could reach
        nxt = later[0]
        t_en, t_ar = plain_time(nxt["first_arrival"])
        en += f" {nxt['name']}: first oil could arrive {t_en}."
        ar += f" {nxt['name_ar']}: أول وصول {t_ar}."
    return en, ar


def build_caption(alert):
    """
    Plain-words English + Arabic alert, version 4 (arrival time first). If it is longer
    than Telegram's 1024-character photo caption, send_alert() sends it as two messages.
    Everything comes from the results; nothing about the event is written in here.
    `alert` is a dict with:
      label, label_ar, start (image time), length_km, km_off, coast_en, coast_ar,
      zones (list of {name, name_ar, share, first_arrival}) for the alert window,
      confidence ("High"/"Medium"/"Low"), plain_en, plain_ar (the reason in everyday words), hours,
      next_pass (time of the next Sentinel-1 image of the slick, or None),
      islands (optional list of {name, name_ar, share, first_arrival}: island shores outside our zones),
      icon (optional, the first character of the alert; "⚠️" by default, "🧪" for a drill)
    """
    icon = alert.get("icon", "⚠️")
    period_en, period_ar = plain_period(alert["hours"])
    length = max(5, round(alert["length_km"] / 5) * 5)  # "about 40 km"
    off = round(alert["km_off"])

    lines_en = [f"{icon} {alert['label']}"]
    lines_ar = [f"{icon} {alert['label_ar']}"]

    # Version 4: the arrival time comes first, right under the title, because both
    # testers missed it when it sat inside the list of areas.
    first_en, first_ar = first_arrival_line(alert)
    if first_en:
        lines_en.append(first_en)
        lines_ar.append(first_ar)

    lines_en.append(f"Possible oil at sea: a long, thin patch of possible oil, about {length} km long, "
                    f"about {off} km off the {alert['coast_en']} coast (see map).")
    lines_ar.append(f"زيت محتمل في البحر: بقعة طويلة ورفيعة طولها نحو {length} كم، "
                    f"على بعد نحو {off} كم من ساحل {alert['coast_ar']} (انظر الخريطة).")

    at_risk = sorted([z for z in alert["zones"] if z["share"] > 0], key=lambda z: -z["share"])
    islands = [i for i in alert.get("islands", []) if i["share"] > 0]
    if at_risk or islands:
        lines_en.append(f"Areas at risk in the next {period_en}:")
        lines_ar.append(f"المناطق المهددة خلال {period_ar}:")
    else:
        lines_en.append(f"No protected area is expected to be reached in the next {period_en}.")
        lines_ar.append(f"لا يُتوقع وصول الزيت إلى أي منطقة محمية خلال {period_ar} القادمة.")
    for z in at_risk:
        level = zone_level(z["share"])
        amount_en, amount_ar = share_words(z["share"])
        if z["first_arrival"] <= alert["start"]:  # oil already inside the zone at the image time
            when_en, when_ar = "some oil is already near the shore", "بعض الزيت قرب الشاطئ بالفعل"
        else:
            t_en, t_ar = plain_time(z["first_arrival"])
            when_en, when_ar = f"first oil could arrive {t_en}", f"أول وصول {t_ar}"
        lines_en.append(f"• {z['name']}: {level}. {amount_en[0].upper() + amount_en[1:]} could get there; {when_en}.")
        lines_ar.append(f"• {z['name_ar']}: {LEVEL_WORDS[level]}. قد يصل {amount_ar} إلى هناك؛ {when_ar}.")

    # Island shores outside our zones, where forecast oil strands (e.g. Sir Bani Yas Island)
    for i in islands:
        level = zone_level(i["share"])
        amount_en, amount_ar = share_words(i["share"])
        t_en, t_ar = plain_time(i["first_arrival"])
        lines_en.append(f"• Shore of {i['name']} (not one of our zones): {level}. "
                        f"{amount_en[0].upper() + amount_en[1:]} could wash up there; first oil could arrive {t_en}.")
        lines_ar.append(f"• شاطئ {i['name_ar']} (خارج مناطقنا): {LEVEL_WORDS[level]}. "
                        f"قد يصل {amount_ar} إلى الشاطئ هناك؛ أول وصول {t_ar}.")

    lines_en.append(f"How sure are we: {alert['confidence'].upper()}. {alert['plain_en'][0].upper() + alert['plain_en'][1:]}.")
    lines_ar.append(f"ما مدى تأكدنا: {SURE_AR[alert['confidence']]}. {alert['plain_ar']}.")

    # What to do now: two steps always, one more when any zone is LIKELY (added in version 3,
    # because both testers asked "what should we do next?")
    lines_en += ["What to do now:",
                 "• Tell your site safety team and keep watching for updates.",
                 "• Check the shoreline near your site for an oily sheen or smell."]
    lines_ar += ["ماذا تفعل الآن:",
                 "• أبلغ فريق السلامة في موقعك وتابع التحديثات.",
                 "• افحص الشاطئ القريب من موقعك بحثاً عن لمعان زيتي أو رائحة زيت."]
    if any(zone_level(z["share"]) == "LIKELY" for z in at_risk):
        lines_en.append("• Get ready to protect water intakes, for example with floating booms.")
        lines_ar.append("• استعد لحماية مآخذ المياه، مثلاً بالحواجز العائمة.")

    # Who to contact: roles only, never names or phone numbers
    lines_en.append("Who to contact: your site safety team first. If oil is confirmed, inform the local environment authority.")
    lines_ar.append("بمن تتصل: فريق السلامة في موقعك أولاً. وإذا تأكد وجود الزيت، أبلغ الجهة البيئية المحلية.")

    # When the next radar image of the slick is due
    if alert.get("next_pass"):
        t_en, t_ar = plain_time(alert["next_pass"])
        lines_en.append(f"Next satellite check: {t_en}.")
        lines_ar.append(f"الفحص التالي بالقمر الصناعي: {t_ar}.")

    lines_en.append("Tap ✅ if you can see oil, ❌ if you looked and saw none, or ❔ if you can't check.")
    lines_ar.append("اضغط ✅ إذا رأيت زيتاً، أو ❌ إذا بحثت ولم ترَ زيتاً، أو ❔ إذا لم تستطع التحقق.")
    check_arabic_lines("\n".join(lines_ar))
    return "\n".join(lines_en) + "\n\n" + "\n".join(lines_ar)


# The answer buttons: (what is logged, button text). Version 3 has three, because testers
# could not tell "Confirm" (I checked and saw oil) from "I believe the alert".
BUTTONS = [
    ("oil_seen", "✅ I can see oil / أرى زيتاً"),
    ("no_oil_seen", "❌ No oil seen / لم أرَ زيتاً"),
    ("cant_check", "❔ Can't check / لا أستطيع التحقق"),
]


def buttons(alert_id):
    """One button per row, so the long two-language labels fit on a phone."""
    return json.dumps({"inline_keyboard": [[{"text": text, "callback_data": f"{answer}|{alert_id}"}]
                                           for answer, text in BUTTONS]})


def send_alert(alert, map_path, alert_id, dry_run=False):
    """
    Send the map, the alert text and the buttons. With dry_run, only print the text.

    If the text fits in a photo caption (1024 characters) it is ONE message: the map
    with the text and buttons under it. If it is longer (two languages in plain words
    often are), it is TWO messages: the map with the title as its caption, then the
    full text as a reply to the map, with the buttons (a text message can hold 4096).
    """
    caption = build_caption(alert)
    if len(caption) > TEXT_LIMIT:
        raise ValueError(f"Alert text is {len(caption)} characters; Telegram allows {TEXT_LIMIT}. Shorten it.")
    token, chat_id = settings()
    if dry_run or not token or not chat_id:
        why = "dry run" if dry_run else "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing in .env"
        layout = "one message" if len(caption) <= CAPTION_LIMIT else "map + reply with the text"
        print(f"   NOT sent ({why}). {len(caption)} characters, sent as {layout}. The alert would read:\n")
        print(caption)
        return False
    with open(map_path, "rb") as picture:
        if len(caption) <= CAPTION_LIMIT:
            call("sendPhoto", token, files={"photo": picture}, chat_id=chat_id, caption=caption,
                 reply_markup=buttons(alert_id))
        else:
            icon = alert.get("icon", "⚠️")
            title = f"{icon} {alert['label']}\n{icon} {alert['label_ar']}"
            photo = call("sendPhoto", token, files={"photo": picture}, chat_id=chat_id, caption=title)
            call("sendMessage", token, chat_id=chat_id, text=caption, reply_markup=buttons(alert_id),
                 reply_parameters=json.dumps({"message_id": photo["message_id"]}))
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
    """Record button taps for a while (any button: version 1-2 and version 3 answers)."""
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
