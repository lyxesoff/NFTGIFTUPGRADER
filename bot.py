import asyncio
import logging
import os
import sqlite3

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
DB_PATH = os.getenv("DB_PATH", "giveaway.db")
ENTRY_STARS = int(os.getenv("ENTRY_STARS", "25"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS entries (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            stars_logged INTEGER DEFAULT 0,
            participates INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def record_participation(user_id: int, username: str, first_name: str, stars: int) -> None:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO entries (user_id, username, first_name, stars_logged, participates)
        VALUES (?, ?, ?, ?, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name,
            stars_logged = entries.stars_logged + excluded.stars_logged,
            participates = 1
        """,
        (user_id, username, first_name, stars),
    )
    conn.commit()
    conn.close()


def join_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Принять участие", callback_data="ask_confirm")]
        ]
    )


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data="confirm_yes"),
                InlineKeyboardButton(text="❌ Нет", callback_data="confirm_no"),
            ]
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"🎁 <b>Розыгрыш призов!</b>\n\n"
        f"Взнос за участие: <b>{ENTRY_STARS} ★</b>\n"
        f"Нажми кнопку ниже, чтобы принять участие:",
        reply_markup=join_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "ask_confirm")
async def on_ask_confirm(callback: CallbackQuery) -> None:
    await callback.message.answer(
        f"❓ <b>Вы точно хотите принять участие в розыгрыше?</b>\n"
        f"К зачислению в бот: <b>{ENTRY_STARS} ★</b>",
        reply_markup=confirm_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "confirm_yes")
async def on_confirm_yes(callback: CallbackQuery) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return
    record_participation(
        user_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "Участник",
        stars=ENTRY_STARS,
    )
    await callback.message.edit_text(
        f"✅ <b>Вы приняты в розыгрыш!</b>\n"
        f"Учтено звёзд в боте: <b>+{ENTRY_STARS} ★</b>",
        parse_mode="HTML",
    )
    await callback.answer("Участие засчитано!")


@router.callback_query(F.data == "confirm_no")
async def on_confirm_no(callback: CallbackQuery) -> None:
    await callback.message.edit_text("❌ Участие отменено.", parse_mode="HTML")
    await callback.answer()


async def main() -> None:
    init_db()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
