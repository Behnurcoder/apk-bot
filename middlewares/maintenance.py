import logging
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database.repositories import AdminRepository, SettingRepository

logger = logging.getLogger(__name__)

MAINTENANCE_TEXT = "🔧 Bot hozirda texnik tanaffus rejimida. Tez orada yana ishga tushadi."


class MaintenanceMiddleware(BaseMiddleware):
    """Texnik tanaffus yoqilganda oddiy foydalanuvchilarning so'rovlarini to'xtatadi.

    Administratorlar (jumladan SUPERADMIN) rejimni o'chirish uchun botga kira oladi.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        session: AsyncSession = data.get("session")

        if not user or not session:
            return await handler(event, data)

        setting_repo = SettingRepository(session)
        mode = await setting_repo.get("maintenance_mode", "false")
        if mode.lower() not in ("true", "1", "yes"):
            return await handler(event, data)

        admin_repo = AdminRepository(session)
        if user.id == config.SUPERADMIN_ID or await admin_repo.is_admin(user.id):
            return await handler(event, data)

        if isinstance(event, Message):
            await event.answer(MAINTENANCE_TEXT)
        elif isinstance(event, CallbackQuery):
            await event.answer(MAINTENANCE_TEXT, show_alert=True)
        return None
