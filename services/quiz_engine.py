import html
import time
from typing import Dict, Any, List, Optional, Tuple
from database.models import Question
from services.text_evaluator import evaluate_free_text_answer


def format_question_message(
    question: Question,
    current_index: int,
    total_count: int
) -> str:
    """
    Renders a question securely in HTML parse mode.
    Escapes all raw database content to prevent Telegram HTML injection.
    """
    category_emojis = {
        "speaking": "🗣️",
        "writing": "✍️",
        "reading": "📖",
        "listening": "🎧"
    }
    emoji = category_emojis.get(question.category.lower(), "📝")
    cat_title = question.category.capitalize()
    diff_title = question.difficulty.capitalize()

    lines = [
        f"<b>{emoji} {cat_title} Practice</b> | <i>{diff_title}</i>",
        f"<b>Question {current_index + 1} of {total_count}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"<b>{html.escape(question.question_text)}</b>",
        ""
    ]

    # If it's an MCQ, list the options cleanly
    if question.question_type in {"mcq", "audio_mcq"}:
        if question.option_a:
            lines.append(f"<b>A)</b> {html.escape(question.option_a)}")
        if question.option_b:
            lines.append(f"<b>B)</b> {html.escape(question.option_b)}")
        if question.option_c:
            lines.append(f"<b>C)</b> {html.escape(question.option_c)}")
        if question.option_d:
            lines.append(f"<b>D)</b> {html.escape(question.option_d)}")
        lines.append("\n👉 <i>Select your answer below:</i>")

    elif question.question_type == "text_input":
        lines.append("✍️ <i>Type your answer in Russian and send it as a message:</i>")

    elif question.question_type == "voice_input":
        lines.append("🎙️ <i>Hold the microphone button and send a voice message with your pronunciation:</i>")

    return "\n".join(lines)


def evaluate_mcq_answer(submitted_option: str, question: Question) -> Tuple[bool, str]:
    """Evaluates an A/B/C/D MCQ choice."""
    clean_sub = submitted_option.strip().upper()
    clean_target = question.correct_answer.strip().upper()
    is_correct = (clean_sub == clean_target)
    
    if is_correct:
        msg = f"✅ <b>Correct!</b> Option {clean_target} is right."
    else:
        msg = f"❌ <b>Incorrect.</b> The correct option was <b>{clean_target}</b>."
    
    if question.explanation:
        msg += f"\n\n💡 <b>Explanation:</b>\n{html.escape(question.explanation)}"
    return is_correct, msg


def evaluate_question_answer(
    submitted_value: str,
    question: Question
) -> Tuple[bool, str]:
    """
    General dispatcher for evaluating user answers across MCQ and Text types.
    """
    if question.question_type in {"mcq", "audio_mcq"}:
        return evaluate_mcq_answer(submitted_value, question)
    elif question.question_type == "text_input":
        is_corr, note = evaluate_free_text_answer(submitted_value, question.correct_answer)
        prefix = "✅ <b>Correct!</b>" if is_corr else "❌ <b>Incorrect.</b>"
        msg = f"{prefix} {html.escape(note)}"
        if question.explanation:
            msg += f"\n\n💡 <b>Explanation:</b>\n{html.escape(question.explanation)}"
        return is_corr, msg
    else:
        # Voice or custom
        return True, "Response accepted."


def format_quiz_summary(
    category: str,
    difficulty: str,
    total_questions: int,
    correct_count: int,
    elapsed_seconds: float
) -> str:
    """Generates the post-quiz summary report."""
    accuracy = (correct_count / total_questions * 100.0) if total_questions > 0 else 0.0
    
    # Select trophy/status based on accuracy
    if accuracy >= 90:
        grade = "🏆 Outstanding Mastery! Отлично!"
    elif accuracy >= 70:
        grade = "🌟 Good Job! Хорошо!"
    elif accuracy >= 50:
        grade = "👍 Keep Practicing! Нормально!"
    else:
        grade = "📚 Needs Review! Повторите материал!"

    mins = int(elapsed_seconds // 60)
    secs = int(elapsed_seconds % 60)
    time_str = f"{mins}m {secs}s" if mins > 0 else f"{secs}s"

    lines = [
        "🎉 <b>Quiz Completed!</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"<b>Skill Category:</b> {category.capitalize()}",
        f"<b>Difficulty:</b> {difficulty.capitalize()}",
        f"<b>Score:</b> {correct_count} / {total_questions}",
        f"<b>Accuracy:</b> {accuracy:.1f}%",
        f"<b>Time Elapsed:</b> {time_str}",
        f"<b>Assessment:</b> {grade}",
        "━━━━━━━━━━━━━━━━━━━━",
        "Choose an action below to continue learning:"
    ]
    return "\n".join(lines)
