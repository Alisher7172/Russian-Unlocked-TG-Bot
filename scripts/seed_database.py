import asyncio
import os
from database.connection import init_db, async_session_factory
from services.excel_parser import parse_and_import_excel

SAMPLE_FILE = "sample_data/russian_unlocked_questions.xlsx"


async def seed():
    print("Initializing database...")
    await init_db()

    if not os.path.exists(SAMPLE_FILE):
        print(f"Sample file {SAMPLE_FILE} not found.")
        return

    with open(SAMPLE_FILE, "rb") as f:
        file_bytes = f.read()

    print("Importing initial question bank...")
    async with async_session_factory() as session:
        result = await parse_and_import_excel(session, file_bytes)
        print(f"Done! Added {result['added']} questions, updated {result['updated']}.")


if __name__ == "__main__":
    asyncio.run(seed())
