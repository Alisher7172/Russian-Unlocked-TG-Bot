import io
import logging
from typing import Dict, Any, List
import openpyxl
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import insert_or_update_question

logger = logging.getLogger(__name__)

LEGACY_SKILL_NAMES = {"speaking", "writing", "reading", "listening", "grammar"}
VALID_DIFFICULTIES = {"beginner", "intermediate", "advanced"}
MAX_ROWS_LIMIT = 5000
MAGIC_XLSX_HEADER = b"PK\x03\x04"


class ExcelParsingError(Exception):
    pass


def validate_excel_file_bytes(file_bytes: bytes, max_mb: int = 10) -> None:
    """Validates file magic bytes and size constraints."""
    if len(file_bytes) > max_mb * 1024 * 1024:
        raise ExcelParsingError(f"File size exceeds maximum allowed limit ({max_mb} MB).")

    if not file_bytes.startswith(MAGIC_XLSX_HEADER):
        raise ExcelParsingError("Invalid file signature: File is not a valid Microsoft Excel (.xlsx) spreadsheet.")


async def parse_and_import_excel(
    session: AsyncSession,
    file_bytes: bytes,
    max_mb: int = 10
) -> Dict[str, Any]:
    """
    Safely parses an Excel file using openpyxl in read-only mode and imports Grammar questions.
    Accepts thematic categories (e.g. Food, Person, General Questions) in `category` or `topic`.
    Returns summary statistics: added, updated, skipped, errors.
    """
    validate_excel_file_bytes(file_bytes, max_mb=max_mb)

    file_stream = io.BytesIO(file_bytes)
    try:
        wb = openpyxl.load_workbook(file_stream, read_only=True, data_only=True)
    except Exception as e:
        raise ExcelParsingError(f"Failed to open workbook: {str(e)}")

    sheet = wb.active
    if sheet is None:
        raise ExcelParsingError("Spreadsheet has no active sheet.")

    rows_iterator = sheet.iter_rows(values_only=True)
    try:
        header_row = next(rows_iterator)
    except StopIteration:
        raise ExcelParsingError("Spreadsheet is empty.")

    if not header_row:
        raise ExcelParsingError("No header row found.")

    header_map: Dict[str, int] = {}
    for idx, cell in enumerate(header_row):
        if cell is not None:
            clean_hdr = str(cell).strip().lower().replace(" ", "_")
            header_map[clean_hdr] = idx

    correct_col_name = "correct_option" if "correct_option" in header_map else "correct_answer"
    has_category_or_topic = ("category" in header_map) or ("topic" in header_map)
    required = ["difficulty", "question_text", correct_col_name]
    missing = [col for col in required if col not in header_map]
    if not has_category_or_topic:
        missing.insert(0, "category (or topic)")
    if missing:
        raise ExcelParsingError(f"Missing required columns: {', '.join(missing)}")

    added_count = 0
    updated_count = 0
    skipped_count = 0
    errors: List[str] = []

    row_number = 1
    for row in rows_iterator:
        row_number += 1
        if row_number > MAX_ROWS_LIMIT:
            errors.append(f"Reached safety row limit ({MAX_ROWS_LIMIT}). Remaining rows skipped.")
            break

        if not any(row):
            continue

        try:
            def get_val(key: str, default: str = "") -> str:
                idx = header_map.get(key)
                if idx is not None and idx < len(row) and row[idx] is not None:
                    return str(row[idx]).strip()
                return default

            raw_category = get_val("category")
            raw_topic = get_val("topic")
            difficulty = get_val("difficulty").lower()
            question_text = get_val("question_text")
            correct_val = get_val(correct_col_name)

            # Resolve thematic Grammar category name:
            # Prefer `category` when it's a thematic name (e.g. Food, Person, General Questions);
            # fall back to `topic` when `category` is a legacy skill label or omitted.
            if raw_category and raw_category.lower() not in LEGACY_SKILL_NAMES:
                topic_name = raw_category
            elif raw_topic:
                topic_name = raw_topic
            else:
                topic_name = "General Questions"

            if not question_text or not correct_val:
                skipped_count += 1
                continue

            if len(topic_name) > 128:
                topic_name = topic_name[:128]

            if difficulty not in VALID_DIFFICULTIES:
                difficulty = "beginner"

            option_a = get_val("option_a") or None
            option_b = get_val("option_b") or None
            option_c = get_val("option_c") or None
            option_d = get_val("option_d") or None
            explanation = get_val("explanation") or None
            media_ref = get_val("media_ref") or None

            raw_q_type = get_val("question_type").lower()
            if raw_q_type in {"mcq", "text_input", "voice_input", "audio_mcq"}:
                question_type = raw_q_type
            elif option_a:
                question_type = "audio_mcq" if media_ref else "mcq"
            else:
                question_type = "text_input"

            _, is_new = await insert_or_update_question(
                session=session,
                topic_name=topic_name,
                difficulty=difficulty,
                question_type=question_type,
                question_text=question_text,
                option_a=option_a,
                option_b=option_b,
                option_c=option_c,
                option_d=option_d,
                correct_answer=correct_val,
                explanation=explanation,
                media_ref=media_ref
            )

            if is_new:
                added_count += 1
            else:
                updated_count += 1

        except Exception as row_err:
            logger.error(f"Error processing row {row_number}: {row_err}")
            errors.append(f"Row {row_number}: {str(row_err)}")
            skipped_count += 1

    await session.commit()
    wb.close()

    return {
        "added": added_count,
        "updated": updated_count,
        "skipped": skipped_count,
        "errors": errors[:10],
        "total_processed": added_count + updated_count + skipped_count
    }
