import pytest
from services.excel_parser import parse_and_import_excel, validate_excel_file_bytes, ExcelParsingError
from database import crud


def test_validate_excel_file_bytes():
    # Invalid header
    with pytest.raises(ExcelParsingError, match="Invalid file signature"):
        validate_excel_file_bytes(b"NOT_A_ZIP_HEADER_DATA")

    # Oversized
    with pytest.raises(ExcelParsingError, match="exceeds maximum allowed limit"):
        validate_excel_file_bytes(b"PK\x03\x04" + b"0" * 100, max_mb=0)


@pytest.mark.asyncio
async def test_parse_and_import_sample_excel(async_session):
    with open("sample_data/russian_unlocked_questions.xlsx", "rb") as f:
        file_bytes = f.read()

    result = await parse_and_import_excel(async_session, file_bytes)

    assert result["added"] > 0
    assert result["skipped"] == 0

    # Test deduplication: importing the exact same file should update, not re-add
    second_result = await parse_and_import_excel(async_session, file_bytes)
    assert second_result["added"] == 0
    assert second_result["updated"] == result["added"]

    # Verify questions exist in DB
    topics = await crud.get_active_topics(async_session, "reading")
    assert len(topics) >= 1
