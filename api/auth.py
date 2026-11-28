import hashlib
import hmac
import json
import secrets
import time
from typing import Dict, Optional, Tuple
from urllib.parse import parse_qsl
from config.settings import settings

# In-memory 6-digit /weblogin codes: code -> (telegram_id, username, full_name, expires_at)
_LOGIN_CODES: Dict[str, Tuple[int, Optional[str], Optional[str], float]] = {}


def _get_signing_secret() -> bytes:
    token = settings.bot_token or "dev-fallback-secret"
    return hashlib.sha256(f"ru-unlocked-session:{token}".encode("utf-8")).digest()


def generate_web_login_code(
    telegram_id: int,
    username: Optional[str],
    full_name: Optional[str],
    ttl_seconds: int = 300
) -> str:
    """Generates a 6-digit one-time login code for syncing standalone browser sessions."""
    now = time.time()
    # Prune expired codes
    expired = [k for k, v in _LOGIN_CODES.items() if v[3] < now]
    for k in expired:
        _LOGIN_CODES.pop(k, None)

    code = f"{secrets.randbelow(900000) + 100000}"
    _LOGIN_CODES[code] = (telegram_id, username, full_name, now + ttl_seconds)
    return code


def consume_web_login_code(code: str) -> Optional[Tuple[int, Optional[str], Optional[str]]]:
    """Validates and consumes a 6-digit login code."""
    clean = code.strip()
    entry = _LOGIN_CODES.pop(clean, None)
    if not entry:
        return None
    tg_id, username, full_name, expires_at = entry
    if time.time() > expires_at:
        return None
    return tg_id, username, full_name


def verify_telegram_init_data(init_data: str, max_age_seconds: int = 86400) -> Optional[Dict]:
    """
    Verifies Telegram WebApp initData using HMAC-SHA256 per official Telegram docs:
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not init_data or not settings.bot_token:
        return None

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return None

    auth_date_str = parsed.get("auth_date")
    if auth_date_str:
        try:
            if time.time() - int(auth_date_str) > max_age_seconds:
                return None
        except ValueError:
            return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(
        b"WebAppData",
        settings.bot_token.encode("utf-8"),
        hashlib.sha256
    ).digest()
    expected_hash = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        return None

    user_raw = parsed.get("user")
    if not user_raw:
        return None
    try:
        return json.loads(user_raw)
    except json.JSONDecodeError:
        return None


def create_session_token(telegram_id: int, ttl_seconds: int = 60 * 60 * 24 * 7) -> str:
    """Creates a compact HMAC-signed bearer token for the web frontend."""
    exp = int(time.time()) + ttl_seconds
    payload = f"{telegram_id}:{exp}"
    sig = hmac.new(
        _get_signing_secret(),
        payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
    return f"{payload}:{sig}"


def verify_session_token(token: str) -> Optional[int]:
    """Verifies a bearer token and returns telegram_id, or None if invalid/expired."""
    try:
        tg_str, exp_str, sig = token.strip().split(":")
        payload = f"{tg_str}:{exp_str}"
        expected_sig = hmac.new(
            _get_signing_secret(),
            payload.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected_sig, sig):
            return None
        if int(time.time()) > int(exp_str):
            return None
        return int(tg_str)
    except Exception:
        return None
