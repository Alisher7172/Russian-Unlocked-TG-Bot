# **Technical Specification (TZ) — Telegram Bot: "Russian unlocked"**

System Architecture & Software Requirements Document

## **1\. Project Overview & Objectives**

* **Bot Name**: Russian Unlocked  
* **Target Audience**: Native and fluent English speakers learning Russian as a foreign language.  
* **Core Purpose**: An interactive educational Telegram bot designed to test, assess, and reinforce students' Russian language proficiency through structured quizzes and practice modules across core language skills.  
* **Key Characteristics**:  
  * **Minimalistic Architecture**: Path-based, intuitive user interface leveraging Telegram inline and reply keyboards.  
  * **Core Modules**: Native support for 4 active skill sections: **Speaking**, **Writing**, **Reading**, and **Listening**.  
  * **Extensibility**: Native placeholder handlers for non-active/future sections (e.g., **Books**) marked with "Coming Soon" notifications.  
  * **Administrative Infrastructure**: Comprehensive Admin Panel enabling direct bulk data ingestion via Excel (`.xlsx`) spreadsheets, manual CRUD operations, and administrative statistics.  
  * **Deployment Target**: Local environment deployment on Windows OS without requiring cloud hosting initially.  
  * **Design Principles**: Modular, maintainable asynchronous codebase structured to support future database migration and scalable extensions.

## **2\. Technology Stack & Framework Selection**

| Technology / Library | Version | Rationale & Architectural Purpose |
| :---- | :---- | :---- |
| **Python** | 3.11+ | Modern runtime environment featuring advanced type hinting and asynchronous performance optimizations. |
| **aiogram** | 3.x | Asynchronous Telegram Bot API framework based on `asyncio`, offering strong typing, routers, and high throughput capability. |
| **SQLite / SQLAlchemy** | 2.0+ (Async) | Lightweight, zero-configuration local database engine coupled with an asynchronous ORM for non-blocking database querying. |
| **Alembic** | 1.12+ | Database schema migration management tool ensuring smooth structural updates to SQLite tables. |
| **pandas & openpyxl** | Latest | High-performance processing and parsing libraries for validating and importing question banks from `.xlsx` files. |
| **pydantic-settings** | 2.x | Strictly-typed environment variable loader ensuring runtime security and validation for tokens and credentials. |

## **3\. User Roles & Access Control**

### **3.1 Standard User (Student)**

* Full access to the user-facing navigation hierarchy and interactive testing modules.  
* Ability to browse and select available skill categories and specific sub-topics.  
* Real-time answer submission, instant evaluation, and session summary reports.  
* Profile tracking for quiz history and performance metric evaluations.

### **3.2 Administrator**

* Restricted access to the administrative control suite, protected by a hardcoded or environment-configured Telegram User ID whitelist.  
* Capability to upload custom `.xlsx` files to dynamically populate or append question banks to the database.  
* Access to operational bot analytics (e.g., total registered users, completed quizzes, active topics).  
* Ability to manage existing questions, toggle topic availability, and broadcast system messages.

## **4\. Functional Requirements**

### **4.1 Navigation & User Interface**

* **Main Menu Layout**: Minimalist keyboard presentation structured as follows:  
  1. 🗣️ **Speaking** *(Active)*  
  2. ✍️ **Writing** *(Active)*  
  3. 📖 **Reading** *(Active)*  
  4. 🎧 **Listening** *(Active)*  
  5. 📚 **Books** *(Coming Soon 🚀)*  
  6. ⚙️ **Settings / My Profile**  
* **In-Development Handlers**: Triggering an inactive section (e.g., Books) displays a clean modal notification or alert message:  
  *"This section is currently under development and will be available soon\! Stay tuned. 🚀"*

### **4.2 Testing & Quiz Module**

* **Quiz Navigation Flow**: `Section` ➡️ `Topic / Level Selection` ➡️ `Quiz Execution`.  
* **Question Presentation**:  
  * Single-question delivery per message to maintain focus.  
  * Multiple Choice Questions (MCQ) utilize inline keyboard buttons labeled A, B, C, D.  
  * Direct free-text input validation for the **Writing** category.  
  * Instant reaction feedback (Correct ✅ / Incorrect ❌) displaying targeted grammatical explanations.  
* **Completion Summary**: Post-quiz screen displaying total score, percentage accuracy, time elapsed, and suggested study topics.

### **4.3 Admin Panel & Data Schema**

The Admin Panel supports dynamic batch uploading of questions via Microsoft Excel (`.xlsx`) files.

#### **Required Excel Data Schema**

| Column Name | Data Type | Validation Rules | Description |
| :---- | :---- | :---- | :---- |
| `category` | String | Must be: speaking, writing, reading, or listening | Target core skill module |
| `topic` | String | Max 100 characters | E.g., "Cases \- Genitive", "Verb Conjugation" |
| `difficulty` | String | Must be: beginner, intermediate, or advanced | Skill level tier |
| `question_text` | String | Plain text or Markdown string | The question prompt presented to the user |
| `option_a` | String | Non-empty string | Selection option A |
| `option_b` | String | Non-empty string | Selection option B |
| `option_c` | String | Non-empty string | Selection option C |
| `option_d` | String | Non-empty string | Selection option D |
| `correct_option` | String | Must be single char: A, B, C, or D | The correct option indicator |
| `explanation` | String | Optional explanation text | Educational context shown post-answer |

## **5\. Non-Functional & Security Requirements**

### **5.1 Security Protocol**

* **Secrets Isolation**: Secret keys, Telegram Bot Tokens, and administrative User IDs must be loaded exclusively from localized `.env` environment files. Hardcoded secrets are strictly forbidden.  
* **Middleware Enforcement**: An asynchronous authorization middleware (`AdminCheckMiddleware`) must intercept all administrative commands, matching `event.from_user.id` against the configured whitelist before handler execution.  
* **Input Validation & File Limits**: Uploaded data files must undergo strict MIME-type checking to accept only valid `.xlsx` formats, capped at a maximum file size limit of 10 MB to prevent resource exhaustion attacks.

### **5.2 Scalability & Code Architecture**

* **Decoupled Architecture**: Separation of concerns enforced across Handlers, Services, Keyboards, and Database models.  
* **Asynchronous I/O Operations**: Complete non-blocking processing using `aiosqlite` and `AsyncSession` database pooling to guarantee sub-second response latency across concurrent user requests.

## **6\. Recommended Project Directory Structure**

t  
russian\_unlocked\_bot/  
│  
├── config/  
│   ├── **init**.py  
│   └── config.py            \# Environment settings parser via Pydantic  
│  
├── database/  
│   ├── init.py  
│   ├── connection.py        \# Async SQLAlchemy engine & session maker  
│   ├── models.py            \# ORM schemas (User, Topic, Question, QuizResult)  
│   └── crud.py              \# Data Access Layer (DAL) query methods  
│  
├── handlers/  
│   ├── init.py  
│   ├── start.py             \# Main entry point & home navigation  
│   ├── user\_quiz.py         \# Quiz navigation, question loop & grading  
│   ├── admin.py             \# Administrative handlers & file receivers  
│   └── coming\_soon.py       \# Fallback handlers for unreleased modules  
│  
├── keyboards/  
│   ├── init.py  
│   ├── main\_menu.py         \# Primary navigation reply & inline buttons  
│   ├── quiz\_kb.py           \# Inline answer option layouts  
│   └── admin\_kb.py          \# Administrative controls interface  
│  
├── middlewares/  
│   ├── **init**.py  
│   └── admin\_check.py       \# RBAC Security middleware checking admin IDs  
│  
├── services/  
│   ├── **init**.py  
│   └── excel\_parser.py      \# Pandas parsing & payload validation service  
│  
├── .env.example             \# Template for configuration environment variables  
├── .gitignore               \# Excludes secrets, databases, and build artifacts  
├── main.py                  \# Runtime initialization script  
├── requirements.txt         \# Production dependency manifest  
└── README.md                \# Deployment and setup documentation for Windows

````

## 7. Local Setup & Execution Instructions (Windows)

### Step 1: Environment Setup
Open PowerShell or Command Prompt (cmd.exe) within the root directory and execute:

```cmd
python -m venv venv
venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
````

## **Step 2: Environment Configuration**

Create a `.env` file in the project root directory based on the following template:v  
BOT\_TOKEN=1234567890:ABCdefGhIJKlmNoPQRsTUVwxyZ-example  
ADMIN\_IDS=123456789,987654321  
DATABASE\_URL=sqlite+aiosqlite:///russian\_unlocked.db

````

#### Step 3: Launching the Application
Run the bot locally using the asynchronous entry point script:

```cmd
python main.py
````

