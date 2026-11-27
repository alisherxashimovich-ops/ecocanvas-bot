# EcoCanvas YouTube → Telegram bot

EcoCanvas YouTube kanalida yangi video (Shorts yoki uzun) chiqishi bilan uning linkini Telegram kanalga yuboradi. GitHub Actions'da bepul ishlaydi — kompyuter yoqilgan turishi shart emas. Har 10 daqiqada tekshiradi.

## 1. Telegram bot yaratish
1. Telegram'da **@BotFather** ga yozing → `/newbot`.
2. Nom bering (masalan `EcoCanvas Notifier`) va username (`ecocanvas_notify_bot` kabi, `bot` bilan tugashi shart).
3. BotFather bergan **tokenni** saqlab qo'ying (`1234567890:AA...`). Uni hech kimga ko'rsatmang.
4. EcoCanvas Telegram kanalingizni oching → **Administratorlar** → **Admin qo'shish** → botni toping → **Xabar joylash** huquqini bering.

## 2. YouTube kanal ID'sini topish
YouTube Studio → **Sozlamalar → Kanal → Qo'shimcha sozlamalar** → **Kanal ID** (`UC` bilan boshlanadi, 24 belgi). Yoki youtube.com/account_advanced sahifasida.

## 3. GitHub'ga joylash
1. github.com da hisob oching (bo'lmasa) → **New repository** → nomi `ecocanvas-bot`, **Public** tanlang (ochiq repoda GitHub Actions cheklovsiz bepul; token Secrets'da yashirin qoladi) → Create.
2. **Add file → Upload files** → shu papkadagi hamma faylni yuklang (`.github/workflows/youtube-to-telegram.yml` ham, papka tuzilmasi saqlansin).
   - Agar `.github` papkasi yuklanmasa: **Add file → Create new file** → nomiga `.github/workflows/youtube-to-telegram.yml` yozing va fayl ichini nusxalab qo'ying.
3. **Settings → Secrets and variables → Actions → New repository secret** orqali uchtasini qo'shing:

| Nomi | Qiymati |
|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather bergan token |
| `TELEGRAM_CHAT_ID` | `@EcoCanvasMusic` |
| `YOUTUBE_CHANNEL_ID` | `UCGa_w2cO7QzjCatt89ZzBzQ` |

4. **Actions** bo'limi → workflow'ni yoqing → **EcoCanvas YouTube -> Telegram** → **Run workflow**.
   - Birinchi ishga tushishda bot mavjud videolarni faqat eslab qoladi (kanalga eski videolar to'kilmaydi).
   - Shundan keyin har yangi video avtomatik yuboriladi.

## Sinab ko'rish
Birinchi ishga tushgandan keyin repodagi `seen_videos.json` faylidan oxirgi ID'ni o'chirib, yana **Run workflow** bosing — o'sha video kanalga yuborilishi kerak.

## Xabar matni
Standart ko'rinish:
```
🎵 Yangi Shorts — EcoCanvas

<video nomi>

▶️ https://youtube.com/shorts/...

👍 Like va Subscribe qilishni unutmang!
```
O'zgartirish uchun `bot.py` dagi `build_message` funksiyasini tahrirlang.

## Eslatmalar
- Rejalashtirilgan videolar (06:00 / 18:00) **ommaga chiqqanidan keyin** yuboriladi — odatda 5–20 daqiqa ichida (YouTube RSS va GitHub jadvali ba'zan biroz kechikadi).
- GitHub repo 60 kun davomida umuman o'zgarmasa, jadvalni to'xtatadi. Bot har yangi videoda repoga yozadi, shuning uchun kunlik yuklashda bu muammo bo'lmaydi.
