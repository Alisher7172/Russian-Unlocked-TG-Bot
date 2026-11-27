from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config.settings import settings


def get_main_menu_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    """
    Constructs the persistent main menu keyboard.
    Includes Admin Panel button if the user is in ADMIN_IDS.
    """
    keyboard = [
        [
            KeyboardButton(text="🗣️ Speaking"),
            KeyboardButton(text="✍️ Writing")
        ],
        [
            KeyboardButton(text="📖 Reading"),
            KeyboardButton(text="🎧 Listening")
        ],
        [
            KeyboardButton(text="📚 Books (Coming Soon)"),
            KeyboardButton(text="👤 My Profile")
        ]
    ]

    if user_id in settings.admin_ids:
        keyboard.append([KeyboardButton(text="🛡️ Admin Panel")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Select a module or view profile..."
    )


def get_category_inline_keyboard() -> InlineKeyboardMarkup:
    """Inline category picker for quick navigation."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🗣️ Speaking", callback_data="cat:speaking"),
                InlineKeyboardButton(text="✍️ Writing", callback_data="cat:writing")
            ],
            [
                InlineKeyboardButton(text="📖 Reading", callback_data="cat:reading"),
                InlineKeyboardButton(text="🎧 Listening", callback_data="cat:listening")
            ],
            [
                InlineKeyboardButton(text="📚 Books 🚀", callback_data="coming_soon:books")
            ]
        ]
    )
