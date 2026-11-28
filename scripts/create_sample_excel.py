import os
import openpyxl

os.makedirs("sample_data", exist_ok=True)

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "GrammarQuestions"

headers = [
    "category", "difficulty", "question_type", "question_text",
    "option_a", "option_b", "option_c", "option_d", "correct_option", "explanation"
]
ws.append(headers)

sample_rows = [
    # Food
    [
        "Food", "beginner", "mcq",
        "Я люблю пить горячий _____ (кофе).",
        "кофе", "чай", "молоко", "вода", "A",
        "«Кофе» is masculine in Russian: горячий кофе."
    ],
    [
        "Food", "beginner", "mcq",
        "На столе лежит свежий _____ (хлеб).",
        "хлеба", "хлебу", "хлеб", "хлебом", "C",
        "Nominative singular subject: свежий хлеб."
    ],
    [
        "Food", "intermediate", "text_input",
        "Translate 'I would like tea with lemon' (Я хотел бы _____):",
        "", "", "", "", "чай с лимоном",
        "«С лимоном» uses the Instrumental case after preposition «с»."
    ],

    # Person
    [
        "Person", "beginner", "mcq",
        "Это мой старший _____ (брат).",
        "сестра", "брат", "мама", "подруга", "B",
        "«Мой старший» is masculine singular, matching «брат»."
    ],
    [
        "Person", "beginner", "mcq",
        "Где работает твоя _____ (мама)?",
        "папа", "брат", "мама", "друг", "C",
        "«Твоя» is feminine singular possessive pronoun."
    ],
    [
        "Person", "intermediate", "mcq",
        "Мы часто _____ (видеться) с друзьями по выходным.",
        "видимся", "видятся", "видишься", "виделся", "A",
        "1st person plural reflexive: мы видимся."
    ],

    # General Questions
    [
        "General Questions", "beginner", "mcq",
        "Where do you live? — Я живу в _____ (Москва).",
        "Москве", "Москву", "Москвой", "Москвы", "A",
        "Location with «в» takes Prepositional case: Москва -> в Москве."
    ],
    [
        "General Questions", "beginner", "text_input",
        "Translate formal greeting 'Hello':",
        "", "", "", "", "здравствуйте | добрый день",
        "«Здравствуйте» is the formal polite Russian greeting."
    ],
    [
        "General Questions", "intermediate", "text_input",
        "Translate 'Nice to meet you':",
        "", "", "", "", "приятно познакомиться | очень приятно",
        "«Приятно познакомиться» is standard introduction etiquette."
    ],
]

for row in sample_rows:
    ws.append(row)

wb.save("sample_data/russian_unlocked_questions.xlsx")
wb.close()
print("Successfully generated sample Grammar Excel bank at sample_data/russian_unlocked_questions.xlsx")
