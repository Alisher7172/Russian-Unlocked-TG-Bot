from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_admin_dashboard_keyboard() -> InlineKeyboardMarkup:
    """Main administrative navigation panel."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Bot Analytics", callback_data="admin:stats")
            ],
            [
                InlineKeyboardButton(text="📢 Broadcast Message", callback_data="admin:broadcast")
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


def get_broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    """Confirmation buttons before sending a broadcast to all users."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Send to All Users", callback_data="admin:broadcast_confirm")
            ],
            [
                InlineKeyboardButton(text="❌ Cancel", callback_data="admin:dashboard")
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
