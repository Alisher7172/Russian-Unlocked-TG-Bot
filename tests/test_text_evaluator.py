from services.text_evaluator import normalize_russian_text, evaluate_free_text_answer


def test_normalize_russian_text():
    # Case normalization
    assert normalize_russian_text("Привет") == "привет"

    # Yo to Ye normalization
    assert normalize_russian_text("Ещё") == "еще"
    assert normalize_russian_text("САМОЛЁТ") == "самолет"

    # Punctuation and whitespace stripping
    assert normalize_russian_text("  Привет,   друг!  ") == "привет друг"
    assert normalize_russian_text("«Здравствуйте» — сказал он.") == "здравствуйте сказал он"


def test_evaluate_free_text_answer():
    target = "здравствуйте | добрый день"

    # Matching primary
    is_corr, _ = evaluate_free_text_answer("Здравствуйте!", target)
    assert is_corr is True

    # Matching synonym
    is_corr, _ = evaluate_free_text_answer("Добрый день.", target)
    assert is_corr is True

    # Matching with 'ё'
    is_corr, _ = evaluate_free_text_answer("ещё раз", "еще раз")
    assert is_corr is True

    # Incorrect answer
    is_corr, feedback = evaluate_free_text_answer("пока", target)
    assert is_corr is False
    assert "Expected: здравствуйте" in feedback

    # Empty answer
    is_corr, _ = evaluate_free_text_answer("", target)
    assert is_corr is False
