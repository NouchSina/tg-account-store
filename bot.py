# d:\tool reg\tg_account_store\bot.py
import asyncio
import logging
from typing import Any

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

import config
import database as db

logger = logging.getLogger("tg_store.bot")

bot: Bot | None = None
dp: Dispatcher | None = None
router = Router()


def _webapp_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"🛍️ បើកហាង {config.STORE_NAME}",
                    web_app=WebAppInfo(url=config.WEBAPP_URL),
                )
            ],
            [
                InlineKeyboardButton(text="💰 សមតុល្យ (Balance)", callback_data="cmd_balance"),
                InlineKeyboardButton(text="📦 ការបញ្ជាទិញ", callback_data="cmd_orders"),
            ],
        ]
    )


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    user = message.from_user
    if user:
        db.upsert_user(
            {
                "tg_id": user.id,
                "username": user.username or "",
                "first_name": user.first_name or "",
                "last_name": user.last_name or "",
                "photo_url": "",
            }
        )
    text = (
        f"👋 <b>សូមស្វាគមន៍មកកាន់ {config.STORE_NAME}</b>\n\n"
        f"🚀 ប្រព័ន្ធលក់គណនីឌីជីថលស្វ័យប្រវត្តិ 24/7\n"
        f"⚡ ទិញភ្លាម បានគណនីភ្លាម មានការធានាពេញលេញ\n\n"
        f"ចុចប៊ូតុងខាងក្រោមដើម្បីបើក <b>Mini App</b> 👇"
    )
    await message.answer(text, reply_markup=_webapp_keyboard())


@router.message(Command("balance"))
async def handle_balance(message: Message) -> None:
    if not message.from_user:
        return
    u = db.get_user(message.from_user.id)
    bal = float(u["balance"]) if u else 0.0
    await message.answer(
        f"💳 <b>សមតុល្យរបស់អ្នក:</b> <code>{config.CURRENCY}{bal:.2f}</code>\n"
        f"ចូល Mini App ដើម្បីបញ្ចូលទឹកប្រាក់ ឬទិញគណនី។",
        reply_markup=_webapp_keyboard(),
    )


@router.callback_query(F.data == "cmd_balance")
async def cb_balance(callback: CallbackQuery) -> None:
    u = db.get_user(callback.from_user.id)
    bal = float(u["balance"]) if u else 0.0
    await callback.answer(f"សមតុល្យ: {config.CURRENCY}{bal:.2f}", show_alert=True)


@router.callback_query(F.data == "cmd_orders")
async def cb_orders(callback: CallbackQuery) -> None:
    orders = db.list_user_orders(callback.from_user.id)
    if not orders:
        await callback.answer("អ្នកមិនទាន់មានការបញ្ជាទិញនៅឡើយទេ។", show_alert=True)
        return
    lines = ["📦 <b>ការបញ្ជាទិញចុងក្រោយ:</b>\n"]
    for o in orders[:5]:
        lines.append(f"• <code>{o['order_code']}</code> — {o['product_name']} x{o['quantity']} ({config.CURRENCY}{o['total_price']:.2f})")
    await callback.message.answer("\n".join(lines), reply_markup=_webapp_keyboard())  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(F.data.startswith("topup_approve:"))
async def cb_approve_topup(callback: CallbackQuery) -> None:
    if callback.from_user.id not in config.ADMIN_IDS:
        await callback.answer("Admin only", show_alert=True)
        return
    topup_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]
    try:
        res = db.review_topup(topup_id, approve=True, admin_note="Approved via Bot")
        await callback.message.edit_text(  # type: ignore[union-attr]
            f"✅ <b>APPROVED</b> #{res['topup_code']}\n"
            f"User: <code>{res['tg_id']}</code>\n"
            f"Amount: <b>{config.CURRENCY}{res['amount']:.2f}</b>\n"
            f"New Balance: <code>{config.CURRENCY}{res['new_user_balance']:.2f}</code>"
        )
        await notify_user_topup_status(res)
        await callback.answer("Approved!")
    except Exception as exc:
        await callback.answer(str(exc), show_alert=True)


@router.callback_query(F.data.startswith("topup_reject:"))
async def cb_reject_topup(callback: CallbackQuery) -> None:
    if callback.from_user.id not in config.ADMIN_IDS:
        await callback.answer("Admin only", show_alert=True)
        return
    topup_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]
    try:
        res = db.review_topup(topup_id, approve=False, admin_note="Rejected via Bot")
        await callback.message.edit_text(  # type: ignore[union-attr]
            f"❌ <b>REJECTED</b> #{res['topup_code']}\n"
            f"User: <code>{res['tg_id']}</code>\n"
            f"Amount: <b>{config.CURRENCY}{res['amount']:.2f}</b>"
        )
        await notify_user_topup_status(res)
        await callback.answer("Rejected!")
    except Exception as exc:
        await callback.answer(str(exc), show_alert=True)


# ---------------------------------------------------------------------------
# Notification Helpers (called from FastAPI endpoints)
# ---------------------------------------------------------------------------

async def notify_order_delivered(tg_id: int, order: dict[str, Any]) -> None:
    if not bot:
        return
    acc_lines = []
    for idx, acc in enumerate(order.get("accounts", []), start=1):
        line = f"{idx}. <code>{acc['credentials']}</code>"
        if acc.get("extra_note"):
            line += f"\n   📝 <i>{acc['extra_note']}</i>"
        acc_lines.append(line)

    text = (
        f"🎉 <b>ការបញ្ជាទិញជោគជ័យ!</b>\n"
        f"🧾 លេខកូដ: <code>{order['order_code']}</code>\n"
        f"📦 ផលិតផល: <b>{order['product_name']}</b> x{order['quantity']}\n"
        f"💵 សរុប: <b>{config.CURRENCY}{order['total_price']:.2f}</b>\n\n"
        f"🔑 <b>ព័ត៌មានគណនីរបស់អ្នក:</b>\n"
        + "\n".join(acc_lines)
    )
    try:
        await bot.send_message(tg_id, text)
    except Exception as exc:
        logger.warning("Failed to DM order to %s: %s", tg_id, exc)


async def notify_admin_new_topup(topup: dict[str, Any], user: dict[str, Any]) -> None:
    if not bot:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Approve", callback_data=f"topup_approve:{topup['id']}"),
                InlineKeyboardButton(text="❌ Reject", callback_data=f"topup_reject:{topup['id']}"),
            ]
        ]
    )
    uname = f"@{user['username']}" if user.get("username") else user.get("first_name", "")
    text = (
        f"💰 <b>សំណើបញ្ចូលទឹកប្រាក់ថ្មី</b>\n"
        f"🧾 Code: <code>{topup['topup_code']}</code>\n"
        f"👤 User: {uname} (<code>{topup['tg_id']}</code>)\n"
        f"💵 Amount: <b>{config.CURRENCY}{topup['amount']:.2f}</b>\n"
        f"🏦 Method: <b>{topup['method']}</b>\n"
        f"🔖 Ref: <code>{topup['reference_no']}</code>"
    )
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, reply_markup=kb)
        except Exception as exc:
            logger.warning("Failed to notify admin %s: %s", admin_id, exc)


async def notify_user_topup_status(topup: dict[str, Any]) -> None:
    if not bot:
        return
    if topup["status"] == "approved":
        text = (
            f"✅ <b>ការបញ្ចូលទឹកប្រាក់ត្រូវបានអនុម័ត!</b>\n"
            f"🧾 Code: <code>{topup['topup_code']}</code>\n"
            f"💵 ចំនួន: <b>+{config.CURRENCY}{topup['amount']:.2f}</b>\n"
            f"💳 សមតុល្យថ្មី: <code>{config.CURRENCY}{topup.get('new_user_balance', 0.0):.2f}</code>"
        )
    else:
        text = (
            f"❌ <b>ការបញ្ចូលទឹកប្រាក់ត្រូវបានបដិសេធ</b>\n"
            f"🧾 Code: <code>{topup['topup_code']}</code>\n"
            f"📝 មូលហេតុ: {topup.get('admin_note') or 'សូមទាក់ទង Admin'}"
        )
    try:
        await bot.send_message(topup["tg_id"], text)
    except Exception as exc:
        logger.warning("Failed to notify user %s: %s", topup["tg_id"], exc)


async def start_bot_polling() -> None:
    global bot, dp
    if not config.BOT_TOKEN:
        logger.info("BOT_TOKEN is empty — running WebApp API server only (set BOT_TOKEN in .env to enable Telegram Bot).")
        return

    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)

    try:
        if config.WEBAPP_URL.startswith("https://"):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="🛍️ Open Store",
                    web_app=WebAppInfo(url=config.WEBAPP_URL),
                )
            )
    except Exception as exc:
        logger.warning("Could not set chat menu button: %s", exc)

    logger.info("Starting Telegram Bot polling...")
    try:
        await dp.start_polling(bot, handle_signals=False)
    except asyncio.CancelledError:
        pass
    finally:
        await bot.session.close()
