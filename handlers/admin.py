import asyncio
import html
import io
import logging
import openpyxl
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter, TelegramBadRequest
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from api.server import is_web_api_enabled, set_web_api_enabled
from database import crud
from middlewares.admin_check import AdminCheckMiddleware
from keyboards.admin_kb import (
    get_admin_dashboard_keyboard,
    get_broadcast_confirm_keyboard,
    get_admin_back_keyboard
)
from services.excel_parser import parse_and_import_excel, ExcelParsingError

logger = logging.getLogger(__name__)
admin_router = Router(name="admin_router")

admin_router.message.middleware(AdminCheckMiddleware())
admin_router.callback_query.middleware(AdminCheckMiddleware())


class AdminStates(StatesGroup):
    waiting_for_excel = State()
    waiting_for_broadcast = State()
    confirm_broadcast = State()


def _format_dashboard_text(stats: dict) -> str:
    text = (
        "🛡️ <b>Russian Unlocked — Administrator Suite</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Total Registered Users:</b> {stats['total_users']}\n"
        f"📚 <b>Total Grammar Categories:</b> {stats['total_topics']}\n"
        f"📝 <b>Total Questions in Bank:</b> {stats['total_questions']}\n"
        f"🎯 <b>Total Completed Quizzes:</b> {stats['total_quizzes']}\n\n"
        "<b>Grammar Question Bank Breakdown:</b>\n"
    )
    for cat, count in stats.get("category_questions", {}).items():
        text += f"• <b>{html.escape(str(cat))}:</b> {count} questions\n"
    text += "\nSelect an administrative action below:"
    return text


@admin_router.message(Command("admin"))
@admin_router.message(F.text == "🛡️ Admin Panel")
async def handle_admin_panel(message: Message, session: AsyncSession, state: FSMContext):
    await state.clear()
    stats = await crud.get_admin_overview_stats(session)
    await message.answer(
        text=_format_dashboard_text(stats),
        reply_markup=get_admin_dashboard_keyboard()
    )


@admin_router.callback_query(F.data == "admin:dashboard")
async def handle_admin_dashboard_callback(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await state.clear()
    await callback.answer()
    stats = await crud.get_admin_overview_stats(session)
    await callback.message.edit_text(
        text=_format_dashboard_text(stats),
        reply_markup=get_admin_dashboard_keyboard()
    )


@admin_router.callback_query(F.data == "admin:toggle_web")
async def handle_toggle_web_api(callback: CallbackQuery):
    new_state = not is_web_api_enabled()
    set_web_api_enabled(new_state)
    label = "ON (Web & Mini App active)" if new_state else "OFF (Web & Mini App paused)"
    await callback.answer(f"🌐 Web Page API turned {label}", show_alert=True)
    await callback.message.edit_reply_markup(reply_markup=get_admin_dashboard_keyboard())


@admin_router.callback_query(F.data == "admin:stats")
async def handle_admin_stats(callback: CallbackQuery, session: AsyncSession):
    await callback.answer()
    stats = await crud.get_admin_overview_stats(session)
    breakdown_str = "\n".join([
        f"• <b>{html.escape(str(k))}:</b> {v}"
        for k, v in stats.get("category_questions", {}).items()
    ])

    text = (
        "📊 <b>Detailed System Analytics</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>Total Users:</b> {stats['total_users']}\n"
        f"<b>Total Categories:</b> {stats['total_topics']}\n"
        f"<b>Total Questions:</b> {stats['total_questions']}\n"
        f"<b>Total Quizzes Run:</b> {stats['total_quizzes']}\n\n"
        f"<b>Category Distribution:</b>\n{breakdown_str or 'None'}"
    )
    await callback.message.edit_text(text=text, reply_markup=get_admin_back_keyboard())


# ---------------------------------------------------------
# Broadcast Notification to All Users
# ---------------------------------------------------------

@admin_router.callback_query(F.data == "admin:broadcast")
async def handle_admin_broadcast_prompt(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AdminStates.waiting_for_broadcast)
    await callback.message.edit_text(
        "📢 <b>Broadcast Notification to All Users</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Send the message you would like to broadcast to all registered bot users.\n"
        "<i>Supports text, photos, videos, or documents with captions.</i>\n\n"
        "Send your message now or click Back to cancel:",
        reply_markup=get_admin_back_keyboard()
    )


@admin_router.message(AdminStates.waiting_for_broadcast)
async def handle_admin_broadcast_preview(message: Message, session: AsyncSession, state: FSMContext):
    user_ids = await crud.get_all_user_ids(session)
    if not user_ids:
        await state.clear()
        await message.answer(
            "ℹ️ There are currently no registered users to broadcast to.",
            reply_markup=get_admin_back_keyboard()
        )
        return

    await state.update_data(
        broadcast_chat_id=message.chat.id,
        broadcast_message_id=message.message_id
    )
    await state.set_state(AdminStates.confirm_broadcast)

    await message.answer(
        f"📢 <b>Confirm Broadcast</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Your message above will be sent to <b>{len(user_ids)}</b> registered user(s).\n\n"
        f"Proceed with sending?",
        reply_markup=get_broadcast_confirm_keyboard()
    )


@admin_router.callback_query(AdminStates.confirm_broadcast, F.data == "admin:broadcast_confirm")
async def handle_admin_broadcast_send(
    callback: CallbackQuery,
    session: AsyncSession,
    state: FSMContext,
    bot: Bot
):
    await callback.answer()
    data = await state.get_data()
    from_chat_id = data.get("broadcast_chat_id")
    message_id = data.get("broadcast_message_id")
    await state.clear()

    if not from_chat_id or not message_id:
        await callback.message.edit_text(
            "❌ Broadcast payload expired. Please try again.",
            reply_markup=get_admin_back_keyboard()
        )
        return

    user_ids = await crud.get_all_user_ids(session)
    status_msg = await callback.message.edit_text(
        f"⏳ <i>Sending broadcast to {len(user_ids)} user(s)...</i>"
    )

    sent_count = 0
    failed_count = 0

    for uid in user_ids:
        try:
            await bot.copy_message(
                chat_id=uid,
                from_chat_id=from_chat_id,
                message_id=message_id
            )
            sent_count += 1
        except TelegramRetryAfter as retry_err:
            await asyncio.sleep(retry_err.retry_after)
            try:
                await bot.copy_message(
                    chat_id=uid,
                    from_chat_id=from_chat_id,
                    message_id=message_id
                )
                sent_count += 1
            except Exception:
                failed_count += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed_count += 1
        except Exception as e:
            logger.warning(f"Broadcast error for user {uid}: {e}")
            failed_count += 1

        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        "✅ <b>Broadcast Completed!</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📨 <b>Successfully Delivered:</b> {sent_count}\n"
        f"🚫 <b>Failed / Blocked Bot:</b> {failed_count}",
        reply_markup=get_admin_back_keyboard()
    )


# ---------------------------------------------------------
# Excel Upload & Template Download
# ---------------------------------------------------------

@admin_router.callback_query(F.data == "admin:upload_info")
async def handle_admin_upload_info(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AdminStates.waiting_for_excel)

    text = (
        "📥 <b>Upload Grammar Question Bank (.xlsx)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Please send your Microsoft Excel (<code>.xlsx</code>) file as a document attachment.\n\n"
        "<b>Required Columns:</b>\n"
        "• <code>category</code> (e.g. 'Food', 'Person', 'General Questions')\n"
        "• <code>difficulty</code> (beginner / intermediate / advanced)\n"
        "• <code>question_text</code> (The prompt or sentence)\n"
        "• <code>correct_option</code> (A/B/C/D or text/synonyms separated by |)\n\n"
        "<b>Optional Columns:</b>\n"
        "• <code>option_a</code>, <code>option_b</code>, <code>option_c</code>, <code>option_d</code>\n"
        "• <code>explanation</code>\n"
        "• <code>question_type</code> (mcq / text_input)\n\n"
        "<i>Upload file now or click back to cancel:</i>"
    )
    await callback.message.edit_text(text=text, reply_markup=get_admin_back_keyboard())


@admin_router.message(AdminStates.waiting_for_excel, F.document)
async def handle_excel_file_upload(message: Message, session: AsyncSession, state: FSMContext, bot: Bot):
    doc = message.document
    if not doc:
        return

    filename = (doc.file_name or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
        await message.answer(
            "❌ <b>Invalid File Type</b>: Please upload a valid Microsoft Excel file ending with <code>.xlsx</code>."
        )
        return

    max_bytes = settings.max_excel_file_size_mb * 1024 * 1024
    if doc.file_size and doc.file_size > max_bytes:
        await message.answer(
            f"❌ <b>File Too Large</b>: Uploaded file exceeds the {settings.max_excel_file_size_mb} MB limit."
        )
        return

    status_msg = await message.answer("⏳ <i>Processing and validating spreadsheet... Please wait.</i>")

    try:
        file_io = io.BytesIO()
        await bot.download(doc, destination=file_io)
        file_bytes = file_io.getvalue()

        result = await parse_and_import_excel(
            session=session,
            file_bytes=file_bytes,
            max_mb=settings.max_excel_file_size_mb
        )

        report = (
            "✅ <b>Spreadsheet Successfully Ingested into Grammar!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"➕ <b>New Questions Added:</b> {result['added']}\n"
            f"🔄 <b>Existing Updated:</b> {result['updated']}\n"
            f"⏭️ <b>Rows Skipped:</b> {result['skipped']}\n"
        )

        if result["errors"]:
            report += "\n⚠️ <b>Validation Notices:</b>\n"
            for err in result["errors"][:5]:
                report += f"• <code>{html.escape(str(err))}</code>\n"

        await status_msg.edit_text(text=report, reply_markup=get_admin_back_keyboard())
        await state.clear()

    except ExcelParsingError as pe:
        await status_msg.edit_text(
            f"❌ <b>Parsing Error:</b> {html.escape(str(pe))}",
            reply_markup=get_admin_back_keyboard()
        )
    except Exception as e:
        await status_msg.edit_text(
            f"❌ <b>Unexpected Ingestion Error:</b> {html.escape(str(e))}",
            reply_markup=get_admin_back_keyboard()
        )


@admin_router.callback_query(F.data == "admin:download_template")
async def handle_download_template(callback: CallbackQuery):
    await callback.answer()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "GrammarQuestions"

    headers = [
        "category", "difficulty", "question_type", "question_text",
        "option_a", "option_b", "option_c", "option_d", "correct_option", "explanation"
    ]
    ws.append(headers)

    samples = [
        [
            "Food", "beginner", "mcq",
            "Я люблю пить утренний _____ (кофе).",
            "кофе", "чай", "молоко", "сок", "A",
            "'Кофе' is masculine (and indeclinable) in Russian."
        ],
        [
            "Person", "beginner", "mcq",
            "Это мой старший _____ (брат).",
            "сестра", "брат", "мама", "тетя", "B",
            "'Старший' is masculine singular, matching 'брат'."
        ],
        [
            "General Questions", "beginner", "text_input",
            "Translate 'How are you?' to Russian:",
            "", "", "", "", "как дела | как вы",
            "'Как дела?' is the standard friendly way to ask 'How are you?'."
        ]
    ]

    for row in samples:
        ws.append(row)

    stream = io.BytesIO()
    wb.save(stream)
    wb.close()

    doc = BufferedInputFile(stream.getvalue(), filename="russian_unlocked_grammar_template.xlsx")
    await callback.message.answer_document(
        document=doc,
        caption="📄 <b>Here is the Grammar question bank template (.xlsx)</b> with thematic categories (Food, Person, General Questions)."
    )
