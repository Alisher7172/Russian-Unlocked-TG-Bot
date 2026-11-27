from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_admin_dashboard_keyboard() -> InlineKeyboardMarkup:
    """Main administrative navigation panel."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Bot Analytics", callback_data="admin:stats")
            ],
            [
                InlineKeyboardButton(text="📥 Upload Questions (.xlsx)", callback_data="admin:upload_info")
            ],
            [
                InlineKeyboardButton(text="📥 Download Sample Template", callback_data="admin:download_template")
            ],
            [
                InlineKeyboardButton(text="🔙 Back to Main Menu", callback_data="nav:main_menu")
            ]
        ]
    )


def get_admin_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔙 Back to Admin Dashboard", callback_data="admin:dashboard")
            ]
        ]
    )
