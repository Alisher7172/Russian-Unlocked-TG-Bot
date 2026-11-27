import io
import logging
from typing import Dict, Any, List, Tuple
import openpyxl
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import insert_or_update_question

logger = logging.getLogger(__name__)

VALID_CATEGORIES = {"speaking", "writing", "reading", "listening"}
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
    Safely parses an Excel file using openpyxl in read-only mode and imports questions.
    Returns summary statistics: added, updated, skipped, errors.
    """
    validate_excel_file_bytes(file_bytes, max_mb=max_mb)

    file_stream = io.BytesIO(file_bytes)
    try:
        # read_only=True ensures low memory footprint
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

    # Map headers to indices
    header_map = {}
    for idx, cell in enumerate(header_row):
        if cell is not None:
            clean_hdr = str(cell).strip().lower().replace(" ", "_")
            header_map[clean_hdr] = idx

    # Validate required headers
    # Accept both 'correct_option' and 'correct_answer'
    correct_col_name = "correct_option" if "correct_option" in header_map else "correct_answer"
    required = ["category", "topic", "difficulty", "question_text", correct_col_name]
    missing = [col for col in required if col not in header_map]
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

        # Check if entire row is empty
        if not any(row):
            continue

        try:
            def get_val(key: str, default: str = "") -> str:
                idx = header_map.get(key)
                if idx is not None and idx < len(row) and row[idx] is not None:
                    return str(row[idx]).strip()
                return default

            category = get_val("category").lower()
            topic = get_val("topic")
            difficulty = get_val("difficulty").lower()
            question_text = get_val("question_text")
            correct_val = get_val(correct_col_name)

            if not category or not topic or not question_text or not correct_val:
                skipped_count += 1
                continue

            if category not in VALID_CATEGORIES:
                errors.append(f"Row {row_number}: Invalid category '{category}'. Must be one of {VALID_CATEGORIES}.")
                skipped_count += 1
                continue

            if difficulty not in VALID_DIFFICULTIES:
                difficulty = "beginner"

            option_a = get_val("option_a") or None
            option_b = get_val("option_b") or None
            option_c = get_val("option_c") or None
            option_d = get_val("option_d") or None
            explanation = get_val("explanation") or None
            media_ref = get_val("media_ref") or None

            # Infer question type
            raw_q_type = get_val("question_type").lower()
            if raw_q_type in {"mcq", "text_input", "voice_input", "audio_mcq"}:
                question_type = raw_q_type
            else:
                if category == "writing" and not option_a:
                    question_type = "text_input"
                elif category == "speaking" and not option_a:
                    question_type = "voice_input"
                elif category == "listening" and option_a:
                    question_type = "audio_mcq"
                else:
                    question_type = "mcq"

            # Insert or update
            _, is_new = await insert_or_update_question(
                session=session,
                category=category,
                topic_name=topic,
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
