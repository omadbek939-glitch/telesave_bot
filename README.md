# Instagram Video Downloader Telegram Bot

Instagram havolasi (Reel, Post, IGTV) orqali videolarni yuklab beruvchi Telegram bot (`aiogram` v3 + `yt-dlp`).

## Imkoniyatlar
- Instagram Reel, Post va IGTV havolalaridan videoni yuklab yuboradi.
- Vaqtinchalik papkada ishlaydi — diskni to‘ldirmaydi (fayl yuborilgandan keyin o‘chiriladi).
- Telegram 50 MB limitini avtomatik tekshiradi.
- Yopiq akkaunt, o‘chirilgan post, noto‘g‘ri havola va Instagram cheklovlari uchun tushunarli xabarlar chiqaradi.
- Ixtiyoriy ravishda `cookies.txt` ni qo‘llab-quvvatlaydi.

## O‘rnatish va ishga tushirish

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

## Foydali eslatmalar
- **`ffmpeg`**: Ba’zi videolar alohida video va audio oqimlarda keladi. Ularni `.mp4` qilib birlashtirish uchun `ffmpeg` o‘rnatilgan bo‘lishi tavsiya etiladi.
- **`cookies.txt`**: Instagram login yoki so‘rovlar cheklovini qo‘ysa, brauzerdan Instagram cookie’larini Netscape formatida eksport qilib, `.env` ga `COOKIES_FILE=cookies.txt` deb yozing. (Buni boshqalarga bermang.)
