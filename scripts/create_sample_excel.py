import os
import openpyxl

os.makedirs('sample_data', exist_ok=True)
os.makedirs('media/audio', exist_ok=True)

wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'Questions'

headers = [
    'category', 'topic', 'difficulty', 'question_type', 'question_text',
    'option_a', 'option_b', 'option_c', 'option_d', 'correct_option', 'explanation', 'media_ref'
]
ws.append(headers)

sample_rows = [
    # Reading
    [
        'reading', 'Cases - Prepositional', 'beginner', 'mcq',
        'Where do you live? — Я живу в _____ (Москва).',
        'Москве', 'Москву', 'Москвой', 'Москвы', 'A',
        'Location with «в» takes Prepositional case: Москва -> в Москве.', ''
    ],
    [
        'reading', 'Cases - Prepositional', 'beginner', 'mcq',
        'Книга лежит на _____ (стол).',
        'стола', 'столу', 'столе', 'столом', 'C',
        'Location on a surface with «на» takes Prepositional: стол -> на столе.', ''
    ],
    [
        'reading', 'Verb Conjugation', 'beginner', 'mcq',
        'Они _____ (читать) интересную книгу.',
        'читает', 'читаем', 'читают', 'читаете', 'C',
        '3rd person plural for читать is они читают.', ''
    ],
    [
        'reading', 'Verb Conjugation', 'intermediate', 'mcq',
        'Мы часто _____ (видеться) с друзьями по выходным.',
        'видимся', 'видятся', 'видишься', 'виделся', 'A',
        '1st person plural reflexive: мы видимся.', ''
    ],

    # Writing
    [
        'writing', 'Greetings & Basics', 'beginner', 'text_input',
        'Translate formal greeting "Hello":',
        '', '', '', '', 'здравствуйте | добрый день',
        'Здравствуйте is the formal polite Russian greeting.', ''
    ],
    [
        'writing', 'Greetings & Basics', 'beginner', 'text_input',
        'Translate "Thank you very much":',
        '', '', '', '', 'спасибо большое | большое спасибо',
        '«Спасибо большое» expresses heartfelt thanks.', ''
    ],
    [
        'writing', 'Everyday Phrases', 'intermediate', 'text_input',
        'Translate "Nice to meet you":',
        '', '', '', '', 'приятно познакомиться | очень приятно',
        '«Приятно познакомиться» is standard introduction etiquette.', ''
    ],

    # Listening
    [
        'listening', 'Conversational Russian', 'beginner', 'audio_mcq',
        'Listen to the phrase: What is the speaker ordering?',
        'Кофе с молоком', 'Черный чай', 'Апельсиновый сок', 'Минеральную воду', 'A',
        'The speaker asked: «Один кофе с молоком, пожалуйста».', 'sample_coffee.mp3'
    ],

    # Speaking
    [
        'speaking', 'Phonetics & Intonation', 'beginner', 'voice_input',
        'Record voice reading: «Доброе утро!»',
        '', '', '', '', 'доброе утро',
        'Clear stress on ДО-брое УТ-ро.', ''
    ]
]

for row in sample_rows:
    ws.append(row)

wb.save('sample_data/russian_unlocked_questions.xlsx')
wb.close()
print('Successfully generated sample Excel bank at sample_data/russian_unlocked_questions.xlsx')
