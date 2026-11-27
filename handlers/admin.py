import io
import openpyxl
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database import crud
from middlewares.admin_check import AdminCheckMiddleware
from keyboards.admin_kb import get_admin_dashboard_keyboard, get_admin_back_keyboard
from services.excel_parser import parse_and_import_excel, ExcelParsingError

admin_router = Router(name="admin_router")

# Attach RBAC Admin authorization middleware to both messages and callbacks in this router
admin_router.message.middleware(AdminCheckMiddleware())
admin_router.callback_query.middleware(AdminCheckMiddleware())


class AdminStates(StatesGroup):
    waiting_for_excel = State()


@admin_router.message(Command("admin"))
@admin_router.message(F.text == "🛡️ Admin Panel")
async def handle_admin_panel(message: Message, session: AsyncSession, state: FSMContext):
    await state.clear()
    stats = await crud.get_admin_overview_stats(session)

    text = (
        "🛡️ <b>Russian Unlocked — Administrator Suite</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Total Registered Users:</b> {stats['total_users']}\n"
        f"📚 <b>Total Active Topics:</b> {stats['total_topics']}\n"
        f"📝 <b>Total Questions in Bank:</b> {stats['total_questions']}\n"
        f"🎯 <b>Total Completed Quizzes:</b> {stats['total_quizzes']}\n\n"
        "<b>Question Bank Breakdown:</b>\n"
    )

    for cat, count in stats.get("category_questions", {}).items():
        text += f"• <b>{cat.capitalize()}:</b> {count} questions\n"

    text += "\nSelect an administrative action below:"

    await message.answer(text=text, reply_markup=get_admin_dashboard_keyboard())


@admin_router.callback_query(F.data == "admin:dashboard")
async def handle_admin_dashboard_callback(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await state.clear()
    await callback.answer()
    stats = await crud.get_admin_overview_stats(session)

    text = (
        "🛡️ <b>Russian Unlocked — Administrator Suite</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Total Registered Users:</b> {stats['total_users']}\n"
        f"📚 <b>Total Active Topics:</b> {stats['total_topics']}\n"
        f"📝 <b>Total Questions in Bank:</b> {stats['total_questions']}\n"
        f"🎯 <b>Total Completed Quizzes:</b> {stats['total_quizzes']}\n\n"
        "<b>Question Bank Breakdown:</b>\n"
    )

    for cat, count in stats.get("category_questions", {}).items():
        text += f"• <b>{cat.capitalize()}:</b> {count} questions\n"

    text += "\nSelect an administrative action below:"

    await callback.message.edit_text(text=text, reply_markup=get_admin_dashboard_keyboard())


@admin_router.callback_query(F.data == "admin:stats")
async def handle_admin_stats(callback: CallbackQuery, session: AsyncSession):
    await callback.answer()
    stats = await crud.get_admin_overview_stats(session)
    breakdown_str = "\n".join([f"• <b>{k.capitalize()}:</b> {v}" for k, v in stats.get("category_questions", {}).items()])

    text = (
        "📊 <b>Detailed System Analytics</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>Total Users:</b> {stats['total_users']}\n"
        f"<b>Total Topics:</b> {stats['total_topics']}\n"
        f"<b>Total Questions:</b> {stats['total_questions']}\n"
        f"<b>Total Quizzes Run:</b> {stats['total_quizzes']}\n\n"
        f"<b>Category Distribution:</b>\n{breakdown_str or 'None'}"
    )
    await callback.message.edit_text(text=text, reply_markup=get_admin_back_keyboard())


@admin_router.callback_query(F.data == "admin:upload_info")
async def handle_admin_upload_info(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AdminStates.waiting_for_excel)

    text = (
        "📥 <b>Upload Question Bank (.xlsx)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Please send your Microsoft Excel (<code>.xlsx</code>) file as a document attachment in this chat.\n\n"
        "<b>Required Columns:</b>\n"
        "• <code>category</code> (speaking / writing / reading / listening)\n"
        "• <code>topic</code> (e.g. 'Cases - Genitive')\n"
        "• <code>difficulty</code> (beginner / intermediate / advanced)\n"
        "• <code>question_text</code> (The prompt or sentence)\n"
        "• <code>correct_option</code> (A/B/C/D or text/synonyms separated by |)\n\n"
        "<b>Optional Columns:</b>\n"
        "• <code>option_a</code>, <code>option_b</code>, <code>option_c</code>, <code>option_d</code>\n"
        "• <code>explanation</code>\n"
        "• <code>media_ref</code> (Audio filename in media/audio/)\n"
        "• <code>question_type</code> (mcq / text_input / voice_input / audio_mcq)\n\n"
        "<i>Upload file now or click back to cancel:</i>"
    )
    await callback.message.edit_text(text=text, reply_markup=get_admin_back_keyboard())


@admin_router.message(AdminStates.waiting_for_excel, F.document)
async def handle_excel_file_upload(message: Message, session: AsyncSession, state: FSMContext, bot: Bot):
    doc = message.document
    if not doc:
        return

    # Check extension
    filename = (doc.file_name or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
        await message.answer(
            "❌ <b>Invalid File Type</b>: Please upload a valid Microsoft Excel file ending with <code>.xlsx</code>."
        )
        return

    # Check file size limit
    max_bytes = settings.max_excel_file_size_mb * 1024 * 1024
    if doc.file_size and doc.file_size > max_bytes:
        await message.answer(
            f"❌ <b>File Too Large</b>: Uploaded file exceeds the {settings.max_excel_file_size_mb} MB limit."
        )
        return

    status_msg = await message.answer("⏳ <i>Processing and validating spreadsheet... Please wait.</i>")

    try:
        # Download document into in-memory stream
        file_io = io.BytesIO()
        await bot.download(doc, destination=file_io)
        file_bytes = file_io.getvalue()

        # Parse and import
        result = await parse_and_import_excel(
            session=session,
            file_bytes=file_bytes,
            max_mb=settings.max_excel_file_size_mb
        )

        added = result["added"]
        updated = result["updated"]
        skipped = result["skipped"]
        errors = result["errors"]

        report = (
            "✅ <b>Spreadsheet Successfully Ingested!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"➕ <b>New Questions Added:</b> {added}\n"
            f"🔄 <b>Existing Updated:</b> {updated}\n"
            f"⏭️ <b>Rows Skipped:</b> {skipped}\n"
        )

        if errors:
            report += "\n⚠️ <b>Validation Notices:</b>\n"
            for err in errors[:5]:
                report += f"• <code>{err}</code>\n"

        await status_msg.edit_text(text=report, reply_markup=get_admin_back_keyboard())
        await state.clear()

    except ExcelParsingError as pe:
        await status_msg.edit_text(
            f"❌ <b>Parsing Error:</b> {str(pe)}",
            reply_markup=get_admin_back_keyboard()
        )
    except Exception as e:
        await status_msg.edit_text(
            f"❌ <b>Unexpected Ingestion Error:</b> {str(e)}",
            reply_markup=get_admin_back_keyboard()
        )


@admin_router.callback_query(F.data == "admin:download_template")
async def handle_download_template(callback: CallbackQuery):
    await callback.answer()
    
    # Generate in-memory sample Excel template
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Questions"

    headers = [
        "category", "topic", "difficulty", "question_type", "question_text",
        "option_a", "option_b", "option_c", "option_d", "correct_option", "explanation", "media_ref"
    ]
    ws.append(headers)

    # Sample rows for each category
    samples = [
        [
            "reading", "Cases - Prepositional", "beginner", "mcq",
            "Where do you live? — Я живу в _____ (Москва).",
            "Москве", "Москву", "Москвой", "Москвы", "A",
            "In Russian, location with 'в' takes the Prepositional case: Москва -> в Москве.", ""
        ],
        [
            "writing", "Greetings & Basics", "beginner", "text_input",
            "Translate 'Hello' (formal) to Russian:",
            "", "", "", "", "здравствуйте | добрый день",
            "'Здравствуйте' is the polite, formal greeting for anyone.", ""
        ],
        [
            "listening", "Basic Dialogue", "beginner", "audio_mcq",
            "Listen to the dialogue. What did the speaker buy?",
            "Хлеб и молоко", "Чай и кофе", "Яблоки и груши", "Сок и воду", "A",
            "The speaker clearly said: 'Я купил хлеб и молоко'.", "dialogue_sample.mp3"
        ],
        [
            "speaking", "Pronunciation Practice", "beginner", "voice_input",
            "Read aloud and record: «Спасибо большое!»",
            "", "", "", "", "спасибо большое",
            "Pay attention to soft signs and vowel reduction.", ""
        ]
    ]

    for row in samples:
        ws.append(row)

    stream = io.BytesIO()
    wb.save(stream)
    wb.close()
    file_bytes = stream.getvalue()

    doc = BufferedInputFile(file_bytes, filename="russian_unlocked_template.xlsx")
    await callback.message.answer_document(
        document=doc,
        caption="📄 <b>Here is the question bank template (.xlsx)</b> with examples across all 4 categories."
    )
