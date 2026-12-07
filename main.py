import json
import os
import random
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

BASE = Path(__file__).parent
TIMEZONE = ZoneInfo("Asia/Manila")

ROLE_ID = "1553240377031655486"
MPA = "<:MPA:1556905103087243274>"
OASM = "<:OASM:1560244617255976981>"
OAC = "<:OAC:1559140783146278962>"

EMOJIS = ["✅", "🫡", "📌", "☑️", "🟢", "⚔️"]


def load_json(filename, default):
    path = BASE / filename
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_state(state):
    path = BASE / "state.json"
    path.write_text(
        json.dumps(state, indent=2) + "\n",
        encoding="utf-8"
    )


def main():
    webhook = os.getenv("DISCORD_WEBHOOK_URL")

    if not webhook:
        print("Missing DISCORD_WEBHOOK_URL secret.")
        return 1

    now = datetime.now(TIMEZONE)
    today = now.date().isoformat()

    state = load_json(
        "state.json",
        {"last_posted_date": None, "activity_number": 0}
    )

    if state["last_posted_date"] == today:
        print("Today's activity check was already posted.")
        return 0

    phrases = load_json("phrases.json", [])
    verses = load_json("verses.json", [])

    if not phrases or not verses:
        print("Missing phrases or Bible verses.")
        return 1

    number = state["activity_number"] + 1

    phrase = random.choice(phrases)
    verse = random.choice(verses)
    emoji = random.choice(EMOJIS)

    date_text = now.strftime("%B %-d %Y, %-I:%M %p, %A")

    message = (
        f"# {MPA} | MILITARY POLICE ACADEMY | {OASM}\n\n"
        f"ACTIVITY CHECK\n\n"
        f"<@&{ROLE_ID}>\n\n"
        f"{date_text}\n\n"
        f"# MPA #{number}\n\n"
        f"***{phrase}*** {MPA} | MILITARY POLICE ACADEMY | {OAC}\n\n"
        f'"{verse["text"]}"\n'
        f"— {verse['reference']}\n\n"
        f"React with {emoji} for attendance."
    )

    payload = {
        "content": message,
        "allowed_mentions": {
            "parse": [],
            "roles": [ROLE_ID]
        }
    }

    request = Request(
        webhook,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            print("Discord response:", response.status)

    except (HTTPError, URLError, TimeoutError) as error:
        print("Webhook failed:", error)
        return 1

    state["last_posted_date"] = today
    state["activity_number"] = number
    save_state(state)

    print(f"Successfully posted MPA #{number}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
