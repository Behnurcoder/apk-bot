import logging
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.repositories import AdminRepository
from config import config

logger = logging.getLogger(__name__)

# Faqat admin funksiyalariga tegishli callback havolalari.
ADMIN_CALLBACK_PREFIXES = (
    "adm_", "bc_", "sel_cat_", "plt_", "st_", "chtype_", "app_wizard_", "edit_field_",
)

# Faqat admin FSM oynalaridagi matn xabarlari.
ADMIN_STATE_PREFIXES = (
    "AddAppStates", "AddVersionStates", "ManageAdminStates",
    "ManageChannelStates", "ManageCategoryStates", "BroadcastStates",
    "SupportReplyStates", "EditAppStates",
)


class AdminAuthMiddleware(BaseMiddleware):
    """Admin amallarini faqat tasdiqlangan administratorlarga ruxsat etadi.

    Oddiy foydalanuvchi xabarlari va tugmalari (katalog, qidiruv, obuna va h.k.)
    filtrlanmaydi — faqat admin ko'rinishidagi hodisalar tekshiriladi.
    """

    @staticmethod
    async def _is_admin_event(event: TelegramObject, data: Dict[str, Any]) -> bool:
        if isinstance(event, CallbackQuery):
            return bool(event.data) and event.data.startswith(ADMIN_CALLBACK_PREFIXES)

        if isinstance(event, Message):
            text = event.text or ""
            if text.startswith("/admin") or text == "⚙️ Admin panel":
                return True
            state = data.get("state")
            if state is not None:
                current_state = await state.get_state() or ""
                return current_state.startswith(ADMIN_STATE_PREFIXES)

        return False

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")

        # Admin bo'lmagan hodisalar (masalan, oddiy foydalanuvchi tugmasi) o'z yo'liga ketadi
        if not user or not await self._is_admin_event(event, data):
            return await handler(event, data)

        session: AsyncSession = data.get("session")
        if not session:
            return await handler(event, data)

        admin_repo = AdminRepository(session)
        is_admin = await admin_repo.is_admin(user.id)
        is_super = (user.id == config.SUPERADMIN_ID) or await admin_repo.is_superadmin(user.id)

        if not is_admin and not is_super:
            if isinstance(event, Message):
                await event.answer("⛔️ Kechirasiz, sizda admin paneliga kirish huquqi yo'q!")
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "Kechirasiz, sizda ushbu amalni bajarish huquqi yo'q!",
                    show_alert=True,
                )
            return

        data["is_superadmin"] = is_super
        return await handler(event, data)
