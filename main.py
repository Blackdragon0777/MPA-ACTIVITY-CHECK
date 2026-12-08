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

GIF_URL = (
    "https://media.discordapp.net/attachments/1458081776223129780/"
    "1579308780770959360/"
    "JOIN_THE_MILLITARY_POLICE_ACADEMY_NOW_20261129_194253_0000-1.gif"
    "?ex=6b175d6b&is=6b160beb"
    "&hm=d9f02394c3cf1f1f364f8e40dd3a6cc332825e45bd976fa866c58a897695bc5a"
)

EMOJIS = [
    "✅", "🫡", "📌", "☑️", "🟢",
    "⚔️", "🎖️", "🏅", "🔰", "📢",
    "⭐", "🔥", "💪", "🛡️", "✔️",
    "📚", "📝", "🎯", "🏆", "🚔",
    "👮", "💯", "✨", "🔵", "🟡",
    "⚡", "📍", "📋", "🗂️", "🤝",
    "🧭", "🪖", "🚨", "🏛️", "📖",
    "✍️", "🔒", "🎗️", "🌟", "💼",
    "📣", "🟩", "🏁", "🦅", "🎓",
    "⚜️"
]


def load_json(filename, default):
    path = BASE / filename

    if not path.exists():
        return default

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(filename, data):
    path = BASE / filename

    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )


def generate_ai_phrase(fallback_phrases):
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("OpenAI API key missing. Using fallback phrase.")
        return random.choice(fallback_phrases)

    payload = {
        "model": "gpt-6-luna",
        "instructions": (
            "You write original motivational messages for a "
            "Military Police Academy. Focus on discipline, "
            "integrity, leadership, teamwork, responsibility, "
            "commitment, and professionalism. "
            "Keep the message under 25 words. "
            "Return only the motivational message."
        ),
        "input": (
            "Generate one fresh, professional motivational "
            "message for today's academy activity check."
        ),
        "max_output_tokens": 100
    }

    request = Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=45) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        for item in result.get("output", []):
            if item.get("type") != "message":
                continue

            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    phrase = content.get("text", "").strip()

                    if phrase:
                        print("OpenAI generated today's message.")
                        return phrase

        print("OpenAI returned no usable message.")

    except HTTPError as error:
        details = error.read().decode("utf-8", "replace")
        print("OPENAI API ERROR:", error.code)
        print("Details:", details)

    except (URLError, TimeoutError, ValueError) as error:
        print("OPENAI CONNECTION ERROR:", str(error))

    except Exception as error:
        print("OPENAI ERROR:", str(error))

    print("Using fallback motivational phrase.")
    return random.choice(fallback_phrases)


def main():
    webhook = os.getenv("DISCORD_WEBHOOK_URL")

    if not webhook:
        print("ERROR: DISCORD_WEBHOOK_URL secret is missing.")
        return 1

    now = datetime.now(TIMEZONE)
    today = now.date().isoformat()

    state = load_json(
        "state.json",
        {
            "last_posted_date": None,
            "activity_number": 0
        }
    )

    if state.get("last_posted_date") == today:
        print("Today's activity check was already posted.")
        return 0

    phrases = load_json("phrases.json", [])
    verses = load_json("verses.json", [])

    if not phrases:
        print("ERROR: phrases.json is empty or missing.")
        return 1

    if not verses:
        print("ERROR: verses.json is empty or missing.")
        return 1

    number = state.get("activity_number", 0) + 1

    phrase = generate_ai_phrase(phrases)
    verse = random.choice(verses)
    emoji = random.choice(EMOJIS)

    date_text = now.strftime(
        "%B %-d %Y, %-I:%M %p, %A"
    )

    message = (
        f"# {MPA} | MILITARY POLICE ACADEMY | {OASM}\n\n"
        f"ACTIVITY CHECK\n\n"
        f"<@&{ROLE_ID}>\n\n"
        f"{date_text}\n\n"
        f"[# MPA #{number}]({GIF_URL})\n\n"
        f"***{phrase}*** "
        f"{MPA} | MILITARY POLICE ACADEMY | {OAC}\n\n"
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
        headers={
            "Content-Type": "application/json",
            "User-Agent": "MPA-Activity-Check/1.0"
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            print("Discord response:", response.status)

    except HTTPError as error:
        details = error.read().decode("utf-8", "replace")

        print("DISCORD WEBHOOK ERROR")
        print("HTTP Status:", error.code)
        print("Error Details:", details)

        return 1

    except (URLError, TimeoutError) as error:
        print("CONNECTION ERROR:", str(error))
        return 1

    # Record successful activity check
    history = load_json("activity_history.json", [])

    history.append({
        "activity_number": number,
        "date": today,
        "date_display": date_text,
        "phrase": phrase,
        "verse_reference": verse["reference"],
        "verse_text": verse["text"],
        "emoji": emoji,
        "posted": True
    })

    # Update daily posting state
    state["last_posted_date"] = today
    state["activity_number"] = number

    save_json("activity_history.json", history)
    save_json("state.json", state)

    print(f"Successfully posted MPA #{number}")
    print("Activity history updated.")
    print("Philippine date:", date_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())
