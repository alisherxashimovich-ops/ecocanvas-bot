"""
EcoCanvas YouTube -> Telegram bot.

Checks the YouTube channel's RSS feed and posts a link to every new video
(Shorts and long videos) to the Telegram channel.

Required environment variables (GitHub Secrets):
  TELEGRAM_BOT_TOKEN  - token from @BotFather
  TELEGRAM_CHAT_ID    - channel: @channel_username or -100xxxxxxxxxx
  YOUTUBE_CHANNEL_ID  - YouTube channel ID starting with UC...
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seen_videos.json")
MAX_REMEMBERED = 100

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"ERROR: {name} is not set (add it to GitHub Secrets).")
        sys.exit(1)
    return value


def fetch_feed(channel_id: str) -> list[dict]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 EcoCanvasBot"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    videos = []
    for entry in root.findall("atom:entry", NS):
        vid = entry.findtext("yt:videoId", default="", namespaces=NS)
        title = entry.findtext("atom:title", default="", namespaces=NS)
        link_el = entry.find("atom:link", NS)
        link = link_el.get("href") if link_el is not None else f"https://www.youtube.com/watch?v={vid}"
        published = entry.findtext("atom:published", default="", namespaces=NS)
        if vid:
            videos.append({"id": vid, "title": title, "link": link, "published": published})
    # Feed is newest-first; sort oldest-first so posts go out in order
    videos.sort(key=lambda v: v["published"])
    return videos


def load_state():
    if not os.path.exists(STATE_FILE):
        return None
    with open(STATE_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_state(ids: list[str]) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(ids[-MAX_REMEMBERED:], f, indent=2)


def build_message(video: dict) -> str:
    is_short = "/shorts/" in video["link"]
    link = f"https://youtube.com/shorts/{video['id']}" if is_short else f"https://youtu.be/{video['id']}"
    lang = "ru" if is_russian(video["title"]) else "en"
    t = TEXTS[lang]
    kind = t["short"] if is_short else t["video"]
    return (
        f"🎵 <b>{kind} — EcoCanvas</b>\n\n"
        f"{escape_html(video['title'])}\n\n"
        f"▶️ {link}\n\n"
        f"{t['cta']}"
    )


# Message language follows the video title: any Cyrillic letter -> Russian, otherwise English
TEXTS = {
    "en": {"short": "New Short", "video": "New Video", "cta": "👍 Don't forget to Like and Subscribe!"},
    "ru": {"short": "Новый Shorts", "video": "Новое видео", "cta": "👍 Не забудьте поставить лайк и подписаться!"},
}


def is_russian(text: str) -> bool:
    return any("Ѐ" <= ch <= "ӿ" for ch in text)


def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def send_telegram(token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "false",
    }).encode()
    req = urllib.request.Request(url, data=payload)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Telegram error {e.code}: {e.read().decode(errors='ignore')}") from e
    if not result.get("ok"):
        raise RuntimeError(f"Telegram error: {result}")


def main() -> None:
    token = env("TELEGRAM_BOT_TOKEN")
    chat_id = env("TELEGRAM_CHAT_ID")
    channel_id = env("YOUTUBE_CHANNEL_ID")

    try:
        videos = fetch_feed(channel_id)
    except Exception as e:  # YouTube sometimes fails temporarily; retry on the next run
        print(f"Could not read RSS feed, will retry next run: {e}")
        return

    state = load_state()
    if state is None:
        # First run: remember existing videos without posting them
        save_state([v["id"] for v in videos])
        print(f"First run: remembered {len(videos)} existing videos. Only new ones will be posted from now on.")
        return

    seen = list(state)
    new_videos = [v for v in videos if v["id"] not in seen]
    if not new_videos:
        print("No new videos.")
        return

    for v in new_videos:
        send_telegram(token, chat_id, build_message(v))
        seen.append(v["id"])
        save_state(seen)  # save after each post so nothing is sent twice
        print(f"Posted: {v['title']} ({v['id']})")


if __name__ == "__main__":
    main()
