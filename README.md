# Instagram Video Downloader Telegram Bot

Instagram havolasi (Reel, Post, IGTV) orqali videolarni yuklab beruvchi Telegram bot (`aiogram` v3 + `yt-dlp`).

## Imkoniyatlar
- Instagram Reel, Post va IGTV havolalaridan videoni yuklab yuboradi.
- Vaqtinchalik papkada ishlaydi — diskni to‘ldirmaydi (fayl yuborilgandan keyin o‘chiriladi).
- Telegram 50 MB limitini avtomatik tekshiradi.
- Yopiq akkaunt, o‘chirilgan post, noto‘g‘ri havola va Instagram cheklovlari uchun tushunarli xabarlar chiqaradi.
- Ixtiyoriy ravishda `cookies.txt` ni qo‘llab-quvvatlaydi.
- `PORT` muhit o‘zgaruvchisi berilsa, `/` va `/health` da HTTP health-check serverini ochadi (Render Web Service uchun tayyor).

## Mahalliy ishga tushirish

1. **Bot token oling:**
   Telegram’da `@BotFather` ga kiring → `/newbot` → tokenni nusxalang.

2. **Virtual muhit yarating va kutubxonalarni o‘rnating:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **`.env` faylini sozlang:**
   ```powershell
   copy .env.example .env
   ```
   `.env` ichiga `BOT_TOKEN=...` ni yozing.

4. **Botni ishga tushiring:**
   ```powershell
   python bot.py
   ```

## Render Web Service’da deploy qilish

1. Loyihani GitHub’ga push qiling (`.env` fayli `.gitignore` orqali chiqarib tashlangan).
2. [Render Dashboard](https://dashboard.render.com/web/new) → GitHub repo’ni tanlang.
3. Sozlamalar:
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
   - **Health Check Path:** `/health`
4. **Environment Variables** bo‘limida qo‘shing:
   - `BOT_TOKEN` = `@BotFather` dan olgan tokeningiz
5. `PORT` ni qo‘lda kiritish shart emas — Render uni o‘zi beradi.
6. *(Ixtiyoriy)* Free tarifda 15 daqiqa so‘rovsiz uxlab qolmasligi uchun UptimeRobot’da Render bergan URL’ning `/health` manzilini har 5–10 daqiqada ping qilib turing.

## Foydali eslatmalar
- **`ffmpeg`**: Ba’zi videolar alohida video va audio oqimlarda keladi. Ularni `.mp4` qilib birlashtirish uchun `ffmpeg` o‘rnatilgan bo‘lishi tavsiya etiladi.
- **`cookies.txt`**: Instagram login yoki so‘rovlar cheklovini qo‘ysa, brauzerdan Instagram cookie’larini Netscape formatida eksport qilib, `COOKIES_FILE=cookies.txt` deb sozlang. (Buni boshqalarga bermang.)
