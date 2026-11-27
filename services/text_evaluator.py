import re
import unicodedata
from typing import Tuple, List


def normalize_russian_text(text: str) -> str:
    """
    Normalizes Russian text for comparison:
    1. Unicode NFKC normalization
    2. Lowercase
    3. Replaces 'ё' with 'е'
    4. Strips leading/trailing punctuation and whitespace
    5. Normalizes internal whitespace to single spaces
    """
    if not text:
        return ""

    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)

    # Lowercase
    text = text.lower()

    # Replace 'ё' with 'е'
    text = text.replace("ё", "е")

    # Remove all punctuation except apostrophes or hyphens within words
    # Replace common Russian and English punctuation with spaces
    text = re.sub(r"[!?,.:;\"'«»\(\)\[\]\{\}—–\-]+", " ", text)

    # Collapse multiple whitespace characters into a single space
    text = re.sub(r"\s+", " ", text).strip()
    return text


def evaluate_free_text_answer(user_input: str, target_answer_field: str) -> Tuple[bool, str]:
    """
    Evaluates a student's free-text submission against target answers.
    Supports multiple acceptable synonyms separated by '|' or ','.
    
    Returns:
        (is_correct: bool, feedback_message: str)
    """
    normalized_user = normalize_russian_text(user_input)

    if not normalized_user:
        return False, "Empty or invalid response."

    # Parse acceptable target answers
    # Support pipe '|' as primary separator, fallback to comma if no pipe
    separator = "|" if "|" in target_answer_field else ","
    targets = [
        normalize_russian_text(t)
        for t in target_answer_field.split(separator)
        if t.strip()
    ]

    if not targets:
        # Fallback to direct normalization of raw string
        targets = [normalize_russian_text(target_answer_field)]

    # Check for direct match
    for target in targets:
        if normalized_user == target:
            return True, "Excellent! Correct answer."

    # Return mismatch with first primary expected answer
    primary_answer = target_answer_field.split(separator)[0].strip()
    return False, f"Not quite. Expected: {primary_answer}"
