from typing import List, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.models import Topic


def get_topics_keyboard(topics: List[Topic], category: str) -> InlineKeyboardMarkup:
    """Generates inline buttons for active topics in a category."""
    buttons = []
    for topic in topics:
        buttons.append([
            InlineKeyboardButton(
                text=f"📌 {topic.name}",
                callback_data=f"topic:{topic.id}"
            )
        ])
    # Cancel / Back button
    buttons.append([
        InlineKeyboardButton(text="🔙 Back to Main Menu", callback_data="nav:main_menu")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_difficulty_keyboard(topic_id: int, category: Optional[str] = None) -> InlineKeyboardMarkup:
    """Generates difficulty tier selection buttons."""
    back_cb = f"nav:categories:{category}" if category else "nav:categories"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🟢 Beginner (A1-A2)", callback_data=f"diff:{topic_id}:beginner")
            ],
            [
                InlineKeyboardButton(text="🟡 Intermediate (B1-B2)", callback_data=f"diff:{topic_id}:intermediate")
            ],
            [
                InlineKeyboardButton(text="🔴 Advanced (C1+)", callback_data=f"diff:{topic_id}:advanced")
            ],
            [
                InlineKeyboardButton(text="🔙 Change Topic", callback_data=back_cb)
            ]
        ]
    )


def get_mcq_answer_keyboard(question_id: int) -> InlineKeyboardMarkup:
    """Inline keyboard for A, B, C, D choices."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🅰️ Option A", callback_data=f"ans:{question_id}:A"),
                InlineKeyboardButton(text="🅱️ Option B", callback_data=f"ans:{question_id}:B")
            ],
            [
                InlineKeyboardButton(text="🅲 Option C", callback_data=f"ans:{question_id}:C"),
                InlineKeyboardButton(text="🅳 Option D", callback_data=f"ans:{question_id}:D")
            ],
            [
                InlineKeyboardButton(text="⏹️ Cancel Quiz", callback_data="quiz:cancel")
            ]
        ]
    )


def get_next_question_keyboard(is_last: bool = False) -> InlineKeyboardMarkup:
    """Button to continue to next question after reviewing explanation."""
    label = "🏁 View Results" if is_last else "➡️ Next Question"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=label, callback_data="quiz:next")
            ]
        ]
    )


def get_post_quiz_keyboard(category: str, topic_id: int, difficulty: str) -> InlineKeyboardMarkup:
    """Action buttons displayed after quiz completion."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Try Again (New Questions)",
                    callback_data=f"diff:{topic_id}:{difficulty}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📑 Choose Another Topic",
                    callback_data=f"cat:{category}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 Main Menu",
                    callback_data="nav:main_menu"
                )
            ]
        ]
    )
