import logging
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware, Bot
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.user import get_subscription_keyboard
from middlewares.admin_auth import AdminAuthMiddleware
from services.channel_service import ChannelService

logger = logging.getLogger(__name__)

SUB_REQUIRED_TEXT = (
    "👋 Botdan to'liq foydalanish uchun rasmiy kanallarimizga obuna bo'ling va "
    "«✅ Obunani tekshirish» tugmasini bosing:"
)


class SubscriptionMiddleware(BaseMiddleware):
    """Majburiy obunani har bir foydalanuvchi so'rovida tekshiradi.

    /start va «Obunani tekshirish» tugmasi, shuningdek admin amallari istisno qilinadi.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        bot: Bot | None = data.get("bot")
        session: AsyncSession = data.get("session")

        if not user or user.is_bot or not bot or not session:
            return await handler(event, data)

        if isinstance(event, Message):
            text = event.text or ""
            if text.startswith("/start") or text.startswith("/admin") or text == "⚙️ Admin panel":
                return await handler(event, data)
        elif isinstance(event, CallbackQuery):
            if event.data == "check_subscription":
                return await handler(event, data)

        # Adminpanel amallarini alohida tekshiruv o'ziga qoldiramiz
        if await AdminAuthMiddleware._is_admin_event(event, data):
            return await handler(event, data)

        try:
            is_subscribed, missing = await ChannelService(session).check_user_subscription(bot, user.id)
        except Exception as exc:
            # Obuna tekshiruvi ishlamasa, foydalanuvchini to'xtatib qo'ymaymiz
            logger.warning(f"Obuna tekshiruvi muvaffaqiyatsiz: {exc}")
            return await handler(event, data)

        if is_subscribed:
            return await handler(event, data)

        if isinstance(event, Message):
            await event.answer(SUB_REQUIRED_TEXT, reply_markup=get_subscription_keyboard(missing))
        elif isinstance(event, CallbackQuery):
            await event.answer("⚠️ Avval majburiy kanallarga obuna bo'ling!", show_alert=True)
        return None
