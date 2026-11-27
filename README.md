# Russian Unlocked — Telegram Bot

An asynchronous, production-grade educational Telegram bot designed to test, assess, and reinforce students' Russian language proficiency through structured practice modules across the four core language skills: **Speaking**, **Writing**, **Reading**, and **Listening**, with extensible support for graded readers (**Books**).

---

## 🌟 Key Features

1. **4 Core Skill Modules**:
   - 📖 **Reading**: Multiple-Choice Questions (MCQ) testing vocabulary, grammatical cases, and sentence comprehension.
   - ✍️ **Writing**: Free-text Russian sentence construction with intelligent normalization (Russian `ё`/`е` equivalence, whitespace and punctuation stripping, and synonym support via `|` or `,`).
   - 🎧 **Listening**: Comprehension audio clips delivered from local files (`media/audio/`), direct web URLs, or Telegram `file_id`s, coupled with comprehension questions.
   - 🗣️ **Speaking**: Speech pronunciation analysis supporting offline Russian speech recognition via Vosk/Faster-Whisper on Windows.
2. 📚 **Books (Coming Soon 🚀)**:
   - Built-in placeholder router offering clean modal notices for features under active development.
3. ⚙️ **Student Analytics & Profile**:
   - Tracks total quizzes completed, questions answered, accuracy percentage, and historical performance breakdowns per skill.
4. 🛡️ **Administrator Control Suite & Dynamic Ingestion**:
   - Hardened RBAC middleware (`AdminCheckMiddleware`) restricting administrative handlers to configured Telegram user IDs.
   - Streaming Excel (`.xlsx`) parser using `openpyxl` (`read_only=True`), magic-byte validation, and row limits (up to 5,000 rows) to prevent decompression/ZIP bomb attacks.
   - Smart deduplication of uploaded questions on `category` + `topic` + `question_text`.
   - Real-time operational analytics (total registered learners, active topics, question bank breakdown).

---

## 🏗️ Architecture & Security Mitigations

- **Framework**: `aiogram` 3.x (asynchronous Telegram framework) with router-based architecture.
- **Database**: SQLite with SQLAlchemy 2.0 (async via `aiosqlite`).
- **Concurrency & WAL Mode**: Enforces `PRAGMA journal_mode=WAL;`, `PRAGMA busy_timeout=30000;`, and `PRAGMA synchronous=NORMAL;` to guarantee non-blocking concurrent database writes.
- **Injection Defense**: All dynamic user and database content is safely rendered using `html.escape` and `ParseMode.HTML`, preventing Telegram entity parsing crashes.
- **State Machine (FSM)**: Manages multi-step quiz state transitions to prevent race conditions and duplicate answer submissions.
- **Anti-Flood Throttling**: Memory-cached rate limiting to prevent Telegram API 429 flood bans.

---

## 📁 Project Directory Structure

```
Russian Unlocked/
├── config/
│   ├── __init__.py
│   └── settings.py          # Strict Pydantic Settings (.env validator)
├── database/
│   ├── __init__.py
│   ├── connection.py        # Async engine with SQLite WAL PRAGMAs & session factory
│   ├── models.py            # SQLAlchemy 2.0 ORM models (User, Topic, Question, QuizResult, UserAnswer)
│   └── crud.py              # Asynchronous Data Access Layer (DAL)
├── handlers/
│   ├── __init__.py
│   ├── start.py             # /start command & main menu navigation
│   ├── quiz.py              # Quiz FSM engine (MCQ, Text, Voice handlers)
│   ├── profile.py           # User stats & learning progress
│   ├── admin.py             # Admin analytics & Excel file receiver
│   └── coming_soon.py       # Placeholder handlers for future modules ("Books")
├── keyboards/
│   ├── __init__.py
│   ├── main_menu.py         # Persistent reply keyboard & category pickers
│   ├── quiz_kb.py           # Inline answer buttons, difficulty tiers & navigation
│   └── admin_kb.py          # Administrative dashboard controls
├── middlewares/
│   ├── __init__.py
│   ├── admin_check.py       # RBAC admin authorization middleware
│   ├── db_session.py        # AsyncSession dependency injection
│   └── throttling.py        # Anti-flood rate limiting
├── services/
│   ├── __init__.py
│   ├── text_evaluator.py    # Russian text normalization (ё->е, punctuation, synonyms)
│   ├── speech_service.py    # Voice note evaluation & offline Vosk speech integration
│   ├── excel_parser.py      # Openpyxl stream parser, validation & deduplication
│   └── quiz_engine.py       # Question formatting & scoring
├── media/
│   └── audio/               # Directory for listening module audio files (.mp3, .ogg, .wav)
├── sample_data/
│   └── russian_unlocked_questions.xlsx  # Ready-to-use template with sample questions
├── scripts/
│   ├── create_sample_excel.py
│   └── seed_database.py
├── tests/
│   ├── conftest.py
│   ├── test_db_and_admin.py
│   ├── test_excel_parser.py
│   ├── test_quiz_engine.py
│   └── test_text_evaluator.py
├── .env.example             # Configuration environment template
├── .gitignore               # Exclude DB, audio binaries, venv, secrets
├── requirements.txt         # Production dependency manifest
└── main.py                  # Bot entry point & runtime initialization
```

---

## 🚀 Quickstart & Local Setup (Windows)

### 1. Environment Preparation
Open PowerShell in the project directory:

```powershell
python -m venv venv
.\venv\Scripts\activate
python -m pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with your credentials:
```env
BOT_TOKEN=1234567890:ABCdefGhIJKlmNoPQRsTUVwxyZ-example
ADMIN_IDS=123456789,987654321
DATABASE_URL=sqlite+aiosqlite:///russian_unlocked.db
QUIZ_QUESTIONS_PER_SESSION=5
MAX_EXCEL_FILE_SIZE_MB=10
```

### 3. Seed Initial Question Bank (Optional)
Populate the database with pre-built Russian learning questions:

```powershell
.\venv\Scripts\python.exe -m scripts.seed_database
```

### 4. Run Automated Tests
```powershell
.\venv\Scripts\python.exe -m pytest -v
```

### 5. Launch the Bot
```powershell
.\venv\Scripts\python.exe main.py
```

---

## 📊 Excel Question Bank Schema

Spreadsheets uploaded via the Admin Panel must have an active sheet with the following headers:

| Header | Required? | Accepted Values | Description |
| :--- | :--- | :--- | :--- |
| `category` | Yes | `speaking`, `writing`, `reading`, `listening` | Target skill module |
| `topic` | Yes | String (up to 100 characters) | E.g. "Cases - Prepositional" |
| `difficulty` | Yes | `beginner`, `intermediate`, `advanced` | Skill difficulty tier |
| `question_type` | No | `mcq`, `text_input`, `voice_input`, `audio_mcq` | Auto-inferred if blank |
| `question_text` | Yes | String | Question prompt or phrase |
| `option_a` | MCQ only | String | Option A |
| `option_b` | MCQ only | String | Option B |
| `option_c` | MCQ only | String | Option C |
| `option_d` | MCQ only | String | Option D |
| `correct_option`| Yes | `A`/`B`/`C`/`D` OR Russian text / synonyms separated by `|` | Correct answer |
| `explanation` | No | String | Contextual explanation shown post-answer |
| `media_ref` | No | Filename (in `media/audio/`), URL, or Telegram `file_id` | Audio asset for Listening/Speaking |
