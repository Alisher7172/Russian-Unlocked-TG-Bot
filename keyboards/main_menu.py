from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from config.settings import settings


def get_main_menu_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    """
    Constructs the persistent main menu keyboard.
    Grammar is active; Speaking, Writing, Reading, Listening, and Books are Coming Soon.
    Includes Web App button (when WEB_APP_URL is set) and Admin Panel button for admins.
    """
    row1 = [KeyboardButton(text="📘 Grammar")]
    if settings.web_app_url and settings.web_app_url.startswith("https://"):
        row1.append(KeyboardButton(text="🌐 Open Web App", web_app=WebAppInfo(url=settings.web_app_url)))

    keyboard = [
        row1,
        [
            KeyboardButton(text="🗣️ Speaking (Coming Soon)"),
            KeyboardButton(text="✍️ Writing (Coming Soon)")
        ],
        [
            KeyboardButton(text="📖 Reading (Coming Soon)"),
            KeyboardButton(text="🎧 Listening (Coming Soon)")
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
        input_field_placeholder="Tap 📘 Grammar to start practicing..."
    )


def get_category_inline_keyboard() -> InlineKeyboardMarkup:
    """Inline module picker for quick navigation."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📘 Grammar (Active)", callback_data="grammar:menu")
            ],
            [
                InlineKeyboardButton(text="🗣️ Speaking 🚀", callback_data="coming_soon:speaking"),
                InlineKeyboardButton(text="✍️ Writing 🚀", callback_data="coming_soon:writing")
            ],
            [
                InlineKeyboardButton(text="📖 Reading 🚀", callback_data="coming_soon:reading"),
                InlineKeyboardButton(text="🎧 Listening 🚀", callback_data="coming_soon:listening")
            ],
            [
                InlineKeyboardButton(text="📚 Books 🚀", callback_data="coming_soon:books")
            ]
        ]
    )
