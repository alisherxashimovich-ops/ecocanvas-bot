"""
EcoCanvas YouTube -> Telegram bot.

YouTube kanalining RSS lentasini tekshiradi va yangi chiqqan har bir video
(Shorts ham, uzun video ham) linkini Telegram kanalga yuboradi.

Kerakli muhit o'zgaruvchilari (GitHub Secrets):
  TELEGRAM_BOT_TOKEN  - @BotFather bergan token
  TELEGRAM_CHAT_ID    - kanal: @kanal_username yoki -100xxxxxxxxxx
  YOUTUBE_CHANNEL_ID  - UC... bilan boshlanadigan YouTube kanal ID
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
        print(f"XATO: {name} o'rnatilmagan (GitHub Secrets'ga qo'shing).")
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
    # Lenta yangidan eskiga tartiblangan; eskidan yangiga yuborish uchun aylantiramiz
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
    kind = "Yangi Shorts" if is_short else "Yangi video"
    template = os.environ.get("MESSAGE_TEMPLATE", "").strip()
    if template:
        return template.replace("{title}", video["title"]).replace("{link}", link).replace("{kind}", kind)
    return (
        f"🎵 <b>{kind} — EcoCanvas</b>\n\n"
        f"{escape_html(video['title'])}\n\n"
        f"▶️ {link}\n\n"
        f"👍 Like va Subscribe qilishni unutmang!"
    )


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
        raise RuntimeError(f"Telegram xatosi {e.code}: {e.read().decode(errors='ignore')}") from e
    if not result.get("ok"):
        raise RuntimeError(f"Telegram xatosi: {result}")


def main() -> None:
    token = env("TELEGRAM_BOT_TOKEN")
    chat_id = env("TELEGRAM_CHAT_ID")
    channel_id = env("YOUTUBE_CHANNEL_ID")

    try:
        videos = fetch_feed(channel_id)
    except Exception as e:  # YouTube ba'zan vaqtincha xato beradi — keyingi safar urinamiz
        print(f"RSS o'qib bo'lmadi, keyingi tekshiruvda qayta urinamiz: {e}")
        return

    state = load_state()
    if state is None:
        # Birinchi ishga tushish: eski videolarni yubormaymiz, faqat eslab qolamiz
        save_state([v["id"] for v in videos])
        print(f"Birinchi ishga tushish: {len(videos)} ta mavjud video eslab qolindi. Endi faqat yangilari yuboriladi.")
        return

    seen = list(state)
    new_videos = [v for v in videos if v["id"] not in seen]
    if not new_videos:
        print("Yangi video yo'q.")
        return

    for v in new_videos:
        send_telegram(token, chat_id, build_message(v))
        seen.append(v["id"])
        save_state(seen)  # har bir yuborishdan keyin saqlaymiz — takror yuborilmasin
        print(f"Yuborildi: {v['title']} ({v['id']})")


if __name__ == "__main__":
    main()
