from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message

# Faqat matn kutadigan FSM holatlari (boshqa turdagi xabar tushganda handler fall back qilmaydi)
TEXT_ONLY_STATES = {
    "SearchStates:waiting_for_query",
    "SupportStates:waiting_for_subject",
    "SupportStates:waiting_for_message",
    "AddAppStates:waiting_for_title",
    "AddAppStates:waiting_for_version",
    "AddAppStates:waiting_for_description",
    "AddVersionStates:waiting_for_version_number",
    "ManageAdminStates:waiting_for_admin_id",
    "ManageAdminStates:waiting_for_name",
    "ManageChannelStates:waiting_for_title",
    "ManageChannelStates:waiting_for_channel_id",
    "ManageChannelStates:waiting_for_link",
    "ManageCategoryStates:waiting_for_name",
    "ManageCategoryStates:waiting_for_icon",
    "EditAppStates:waiting_for_new_value",
    "BroadcastStates:waiting_for_target_id",
    "SupportReplyStates:waiting_for_reply_text",
}


class TextInputGuardMiddleware(BaseMiddleware):
    """Matn kutilayotgan FSM holatida rasm/fayl/sticker yuborilishini xavfsiz boshqaradi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.text is None:
            state = data.get("state")
            if state is not None:
                current = await state.get_state()
                if current in TEXT_ONLY_STATES:
                    await event.answer("⚠️ Iltimos, faqat matn ko'rinishida yuboring.")
                    return None
        return await handler(event, data)
