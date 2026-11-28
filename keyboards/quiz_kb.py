from typing import List, Dict, Any, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_grammar_menu_keyboard() -> InlineKeyboardMarkup:
    """Level selection keyboard for the Grammar section + Available Questions button."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🟢 Beginner (A1-A2)", callback_data="glevel:beginner")
            ],
            [
                InlineKeyboardButton(text="🟡 Intermediate (B1-B2)", callback_data="glevel:intermediate")
            ],
            [
                InlineKeyboardButton(text="🔴 Advanced (C1+)", callback_data="glevel:advanced")
            ],
            [
                InlineKeyboardButton(text="🌐 All Levels", callback_data="glevel:all")
            ],
            [
                InlineKeyboardButton(text="📊 Available Questions", callback_data="grammar:available")
            ],
            [
                InlineKeyboardButton(text="🏠 Main Menu", callback_data="nav:main_menu")
            ]
        ]
    )


def get_grammar_categories_keyboard(
    categories: List[Dict[str, Any]],
    difficulty: str
) -> InlineKeyboardMarkup:
    """Generates category buttons with unsolved/total counts plus a Mix All option."""
    buttons = []
    total_unsolved = 0
    total_all = 0

    for cat in categories:
        unsolved = cat["unsolved"]
        total = cat["total"]
        total_unsolved += unsolved
        total_all += total
        buttons.append([
            InlineKeyboardButton(
                text=f"📌 {cat['name']} ({unsolved} new / {total} total)",
                callback_data=f"gcat:{difficulty}:{cat['id']}"
            )
        ])

    if total_all > 0:
        buttons.append([
            InlineKeyboardButton(
                text=f"🎲 Mix All Categories ({total_unsolved} new / {total_all} total)",
                callback_data=f"gcat:{difficulty}:mix"
            )
        ])

    buttons.append([
        InlineKeyboardButton(text="📊 Available Questions", callback_data="grammar:available")
    ])
    buttons.append([
        InlineKeyboardButton(text="🔙 Change Level", callback_data="grammar:menu")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_question_count_keyboard(
    difficulty: str,
    topic_key: str,
    max_available: int
) -> InlineKeyboardMarkup:
    """Allows the student to pick the number of questions for their quiz."""
    preset_counts = [5, 10, 15, 20]
    row_buttons = []
    for n in preset_counts:
        if n < max_available:
            row_buttons.append(
                InlineKeyboardButton(
                    text=f"📝 {n}",
                    callback_data=f"gcount:{difficulty}:{topic_key}:{n}:0"
                )
            )

    rows = []
    if row_buttons:
        rows.append(row_buttons)

    rows.append([
        InlineKeyboardButton(
            text=f"🔥 All Available ({max_available})",
            callback_data=f"gcount:{difficulty}:{topic_key}:{max_available}:0"
        )
    ])
    rows.append([
        InlineKeyboardButton(text="🔙 Change Category", callback_data=f"glevel:{difficulty}")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_all_solved_keyboard(difficulty: str, topic_key: str) -> InlineKeyboardMarkup:
    """Shown when all questions in the selected level/category are already solved."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Practice Solved Questions Again",
                    callback_data=f"gretry:{difficulty}:{topic_key}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="♻️ Reset Solved Progress",
                    callback_data=f"greset:{difficulty}:{topic_key}"
                )
            ],
            [
                InlineKeyboardButton(text="🔙 Change Category", callback_data=f"glevel:{difficulty}")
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


def get_next_question_keyboard(
    question_id: int,
    is_last: bool = False,
    is_marked_done: bool = False
) -> InlineKeyboardMarkup:
    """Button to continue to next question, plus optional manual 'Mark as Done' button."""
    label = "🏁 View Results" if is_last else "➡️ Next Question"
    rows = [[InlineKeyboardButton(text=label, callback_data="quiz:next")]]
    if not is_marked_done:
        rows.append([
            InlineKeyboardButton(
                text="✅ Mark as Done",
                callback_data=f"quiz:mark_done:{question_id}"
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_post_quiz_keyboard(difficulty: str, topic_key: str) -> InlineKeyboardMarkup:
    """Action buttons displayed after quiz completion."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 New Quiz (Same Category)",
                    callback_data=f"gcat:{difficulty}:{topic_key}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📑 Change Category",
                    callback_data=f"glevel:{difficulty}"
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
