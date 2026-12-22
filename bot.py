import asyncio
import html
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import FSInputFile, Message
from aiohttp import web
from dotenv import load_dotenv
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("insta_bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
COOKIES_FILE = os.getenv("COOKIES_FILE", "").strip()
PORT = os.getenv("PORT", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "6840013908").strip())
MAX_FILE_SIZE_BYTES = 49 * 1024 * 1024  # Telegram Bot API ~50 MB upload limit

INSTAGRAM_URL_RE = re.compile(
    r"https?://(?:www\.)?(?:m\.)?(?:instagram\.com|instagr\.am)/"
    r"(?:reel|reels|p|tv|share)/(?:reel/|p/)?[A-Za-z0-9_-]+[^\s]*",
    re.IGNORECASE,
)


def extract_instagram_url(text: str) -> str | None:
    match = INSTAGRAM_URL_RE.search(text or "")
    if not match:
        return None
    return match.group(0).rstrip(".,);!?'\"")


def _build_ydl_opts(output_dir: Path) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
        "format": (
            "best[ext=mp4][filesize<49M]/"
            "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
            "best[ext=mp4]/"
            "best"
        ),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 2,
        "socket_timeout": 30,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        },
    }
    if COOKIES_FILE and Path(COOKIES_FILE).is_file():
        opts["cookiefile"] = COOKIES_FILE
    return opts


def download_instagram_video(url: str, output_dir: Path) -> tuple[Path, dict[str, Any]]:
    opts = _build_ydl_opts(output_dir)
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if not info:
            raise ValueError("Video ma'lumotlarini olib bo'lmadi.")

        if "entries" in info and info["entries"]:
            info = next((e for e in info["entries"] if e), None)
            if not info:
                raise ValueError("Videolar ro'yxati bo'sh.")

        filename = Path(ydl.prepare_filename(info))
        if not filename.exists():
            # Fallback in case yt-dlp merged into .mp4 or another extension
            candidates = sorted(
                (p for p in output_dir.iterdir() if p.is_file()),
                key=lambda p: p.stat().st_size,
                reverse=True,
            )
            if not candidates:
                raise FileNotFoundError("Yuklangan video fayl topilmadi.")
            filename = candidates[0]

        return filename, info


def format_caption(info: dict[str, Any]) -> str:
    title = (info.get("title") or "").strip()
    uploader = (info.get("uploader") or info.get("channel") or "").strip()
    parts: list[str] = []
    if uploader:
        parts.append(f"<b>@{html.escape(uploader)}</b>")
    if title and title.lower() not in {"video", f"video by {uploader.lower()}"}:
        short_title = title[:250] + ("…" if len(title) > 250 else "")
        parts.append(html.escape(short_title))
    if not parts:
        parts.append("Instagram video yuklandi.")
    return "\n".join(parts)


def friendly_error_message(exc: Exception) -> str:
    msg = str(exc).lower()
    if "private" in msg:
        return "🔒 Bu akkaunt yoki post yopiq (private). Uni yuklab bo‘lmaydi."
    if "login" in msg or "cookies" in msg or "rate-limit" in msg or "429" in msg:
        return (
            "⚠️ Instagram kirish (login) talab qildi yoki so‘rovlar cheklangan.\n"
            "Birozdan so‘ng urinib ko‘ring yoki `.env` ga `COOKIES_FILE` qo‘shing."
        )
    if "not found" in msg or "404" in msg or "unavailable" in msg:
        return "❌ Video topilmadi yoki o‘chirib yuborilgan."
    if "ffmpeg" in msg:
        return (
            "⚠️ Video va audio oqimlarini birlashtirish uchun `ffmpeg` kerak.\n"
            "Server/kompyuterga `ffmpeg` o‘rnatilganiga ishonch hosil qiling."
        )
    if "no video formats" in msg:
        return "ℹ️ Bu havolada video topilmadi (ehtimol bu faqat rasm post)."
    return "❌ Videoni yuklab bo‘lmadi. Havolani tekshirib, qaytadan urinib ko‘ring."


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "👋 <b>Assalomu alaykum!</b>\n\n"
        "Menga Instagram <b>Reel</b>, <b>Post</b> yoki <b>IGTV</b> havolasini yuboring — "
        "men videoni sizga yuklab beraman.\n\n"
        "<i>Misol:</i>\n"
        "<code>https://www.instagram.com/reel/XXXXXXX/</code>\n\n"
        "Yordam uchun: /help"
    )


@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Qo‘llanma</b>\n\n"
        "• Ochiq (public) akkauntlardagi video, Reels va IGTV havolalarini yuboring.\n"
        "• Telegram Bot API cheklovi sababli fayl hajmi <b>50 MB</b> gacha bo‘lishi kerak.\n"
        "• Yopiq (private) akkaunt videolarini yuklab bo‘lmaydi.\n"
        "• Instagram ba’zan login talab qilishi mumkin — bunday holda bot egasi "
        "<code>COOKIES_FILE</code> sozlashi kerak."
    )


async def notify_admin_download(bot: Bot, message: Message) -> None:
    user = message.from_user
    if not user:
        return
    full_name = html.escape(user.full_name or "Noma'lum")
    username = f"@{html.escape(user.username)}" if user.username else "Yo‘q"
    text = (
        "📥 <b>Yangi video yuklandi</b>\n\n"
        f"👤 <b>Ismi:</b> {full_name}\n"
        f"🔗 <b>Username:</b> {username}\n"
        f"🆔 <b>ID:</b> <code>{user.id}</code>"
    )
    try:
        await bot.send_message(chat_id=ADMIN_ID, text=text)
    except Exception as exc:
        logger.warning("Adminga xabar yuborib bo'lmadi: %s", exc)


@dp.message(F.text)
async def handle_text(message: Message, bot: Bot) -> None:
    url = extract_instagram_url(message.text or "")
    if not url:
        await message.answer(
            "📎 Iltimos, to‘g‘ri Instagram video havolasini yuboring.\n"
            "<i>Misol:</i> <code>https://www.instagram.com/reel/...</code>"
        )
        return

    status_msg = await message.answer("⏳ Video yuklanmoqda, biroz kuting...")

    try:
        with tempfile.TemporaryDirectory(prefix="insta_dl_") as tmp_dir:
            video_path, info = await asyncio.to_thread(
                download_instagram_video, url, Path(tmp_dir)
            )
            file_size = video_path.stat().st_size

            if file_size > MAX_FILE_SIZE_BYTES:
                size_mb = file_size / (1024 * 1024)
                await status_msg.edit_text(
                    f"⚠️ Video hajmi juda katta (<b>{size_mb:.1f} MB</b>).\n"
                    "Telegram bot orqali faqat <b>50 MB</b> gacha bo‘lgan videolarni "
                    "yuborish mumkin."
                )
                return

            await bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.UPLOAD_VIDEO)
            await message.answer_video(
                video=FSInputFile(video_path),
                caption=format_caption(info),
                supports_streaming=True,
                width=info.get("width"),
                height=info.get("height"),
                duration=int(info["duration"]) if info.get("duration") else None,
            )
            await status_msg.delete()
            await notify_admin_download(bot, message)

    except DownloadError as exc:
        logger.warning("DownloadError for %s: %s", url, exc)
        await status_msg.edit_text(friendly_error_message(exc))
    except Exception as exc:
        logger.exception("Unexpected error for %s", url)
        await status_msg.edit_text(friendly_error_message(exc))


async def _handle_health(_request: web.Request) -> web.Response:
    return web.Response(text="OK", status=200)


async def start_health_server(port: int) -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", _handle_health)
    app.router.add_get("/health", _handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    logger.info("Health-check server 0.0.0.0:%d da ishga tushdi.", port)
    return runner


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit(
            "XATOLIK: BOT_TOKEN topilmadi!\n"
            "`.env.example` faylidan nusxa olib `.env` yarating va "
            "@BotFather dan olgan tokeningizni kiriting."
        )

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    runner: web.AppRunner | None = None
    try:
        if PORT:
            runner = await start_health_server(int(PORT))
        logger.info("Bot ishga tushdi...")
        await dp.start_polling(bot)
    finally:
        if runner is not None:
            await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
