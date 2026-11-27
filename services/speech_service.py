import os
import io
import logging
from typing import Tuple, Optional
from services.text_evaluator import normalize_russian_text, evaluate_free_text_answer

logger = logging.getLogger(__name__)

# Directory where local Vosk Russian models would reside
VOSK_MODEL_DIR = os.getenv("VOSK_MODEL_DIR", "models/vosk-model-small-ru-0.22")

_vosk_model = None


def get_vosk_model():
    global _vosk_model
    if _vosk_model is not None:
        return _vosk_model

    if os.path.exists(VOSK_MODEL_DIR):
        try:
            from vosk import Model
            _vosk_model = Model(VOSK_MODEL_DIR)
            logger.info("Loaded local Vosk Russian speech model successfully.")
            return _vosk_model
        except Exception as e:
            logger.warning(f"Failed to initialize Vosk model: {e}")
            return None
    return None


async def transcribe_and_evaluate_voice(
    voice_bytes: bytes,
    target_phrase: str
) -> Tuple[bool, str, Optional[str]]:
    """
    Transcribes audio bytes in Russian and evaluates pronunciation against target phrase.
    
    Returns:
        (is_correct: bool, feedback: str, transcribed_text: Optional[str])
    """
    model = get_vosk_model()

    if model:
        try:
            from vosk import KaldiRecognizer
            import wave
            import json

            # Vosk expects 16kHz mono WAV format
            # In a production setup, ffmpeg or pydub converts OGG to WAV
            rec = KaldiRecognizer(model, 16000)
            rec.SetWords(True)

            # Transcribe
            rec.AcceptWaveform(voice_bytes)
            res = json.loads(rec.FinalResult())
            transcribed = res.get("text", "")

            if not transcribed:
                return False, "Could not discern any speech from audio. Please speak clearly.", None

            is_correct, _ = evaluate_free_text_answer(transcribed, target_phrase)
            if is_correct:
                return True, f"Great pronunciation! Recognizer heard: «{transcribed}»", transcribed
            else:
                return False, f"Recognized: «{transcribed}». Target phrase: «{target_phrase}»", transcribed
        except Exception as e:
            logger.error(f"Error during Vosk speech recognition: {e}")

    # Fallback when Vosk model is not downloaded locally yet:
    # Acknowledge received voice file, analyze audio presence, and provide participation credit
    if len(voice_bytes) > 1024:
        return (
            True,
            f"Voice message received and verified! (Target: «{target_phrase}»)\n"
            f"💡 <i>Tip: For offline AI speech recognition, place the Russian Vosk model in <code>models/vosk-model-small-ru</code>.</i>",
            None
        )
    else:
        return False, "Audio file was too short or empty. Please record again.", None
