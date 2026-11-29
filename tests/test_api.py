import hashlib
import hmac
import json
import time
from urllib.parse import urlencode
import pytest
from fastapi.testclient import TestClient

from api.auth import generate_web_login_code
from api.server import app, get_db, set_web_api_enabled
from config.settings import settings
from database import crud


@pytest.fixture
def api_client(async_session):
    async def override_get_db():
        yield async_session

    app.dependency_overrides[get_db] = override_get_db
    set_web_api_enabled(True)
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    set_web_api_enabled(True)


def test_health_and_runtime_toggle(api_client):
    res = api_client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["web_enabled"] is True

    set_web_api_enabled(False)
    paused = api_client.get("/api/health")
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    blocked = api_client.get("/api/grammar/overview")
    assert blocked.status_code == 503


@pytest.mark.asyncio
async def test_guest_and_authenticated_quiz_flow(api_client, async_session):
    q1, _ = await crud.insert_or_update_question(
        async_session,
        topic_name="Food",
        difficulty="beginner",
        question_type="mcq",
        question_text="Coffee?",
        option_a="кофе",
        option_b="чай",
        option_c="вода",
        option_d="сок",
        correct_answer="A",
        explanation="Masculine noun."
    )
    await async_session.commit()

    # 1. Guest can start quiz, and correct_answer is never leaked
    start_res = api_client.post("/api/grammar/quiz/start", json={
        "difficulty": "beginner",
        "limit": 5
    })
    assert start_res.status_code == 200
    data = start_res.json()
    assert data["authenticated"] is False
    assert len(data["questions"]) == 1
    assert "correct_answer" not in data["questions"][0]

    # 2. Guest answer is evaluated but not saved to DB
    ans_res = api_client.post("/api/grammar/quiz/answer", json={
        "question_id": q1.id,
        "submitted_answer": "A"
    })
    assert ans_res.status_code == 200
    assert ans_res.json()["is_correct"] is True
    assert ans_res.json()["saved_to_account"] is False

    # 3. Profile requires authentication
    assert api_client.get("/api/profile").status_code == 401

    # 4. Login via /weblogin 6-digit code
    code = generate_web_login_code(777111, "alisher", "Alisher")
    login_res = api_client.post("/api/auth/code", json={"code": code})
    assert login_res.status_code == 200
    token = login_res.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 5. Authenticated answer marks solved in DB
    auth_ans = api_client.post("/api/grammar/quiz/answer", json={
        "question_id": q1.id,
        "submitted_answer": "A"
    }, headers=headers)
    assert auth_ans.status_code == 200
    assert auth_ans.json()["saved_to_account"] is True

    # 6. Profile now shows 1 solved beginner question
    prof = api_client.get("/api/profile", headers=headers)
    assert prof.status_code == 200
    assert prof.json()["grammar_progress"]["beginner"]["solved"] == 1


def test_telegram_init_data_auth(api_client):
    settings.bot_token = "123456:TEST_BOT_TOKEN"
    user_json = json.dumps({"id": 555222, "first_name": "Elena", "username": "elena_ru"})
    params = {
        "auth_date": str(int(time.time())),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": user_json,
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret_key = hmac.new(b"WebAppData", settings.bot_token.encode("utf-8"), hashlib.sha256).digest()
    params["hash"] = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    init_data = urlencode(params)

    res = api_client.post("/api/auth/telegram", json={"init_data": init_data})
    assert res.status_code == 200
    assert res.json()["user"]["telegram_id"] == 555222


def test_visitor_analytics_and_admin_rbac(api_client):
    settings.admin_ids = [888999]

    # 1. Record 2 web visits from visitor-1 and 1 mini_app visit from visitor-2
    assert api_client.post("/api/analytics/visit", json={
        "visitor_id": "visitor-1", "path": "/", "source": "web"
    }).status_code == 200
    assert api_client.post("/api/analytics/visit", json={
        "visitor_id": "visitor-1", "path": "/quiz", "source": "web"
    }).status_code == 200
    assert api_client.post("/api/analytics/visit", json={
        "visitor_id": "visitor-2", "path": "/", "source": "mini_app"
    }).status_code == 200

    # 2. Unauthenticated -> 401
    assert api_client.get("/api/admin/analytics").status_code == 401

    # 3. Non-admin user -> 403
    non_admin_code = generate_web_login_code(123456, "student", "Student")
    non_admin_tok = api_client.post("/api/auth/code", json={"code": non_admin_code}).json()["token"]
    assert api_client.get(
        "/api/admin/analytics",
        headers={"Authorization": f"Bearer {non_admin_tok}"}
    ).status_code == 403

    # 4. Admin user -> 200 with accurate visit counts
    admin_code = generate_web_login_code(888999, "adminuser", "Admin")
    admin_login = api_client.post("/api/auth/code", json={"code": admin_code}).json()
    assert admin_login["user"]["is_admin"] is True
    admin_headers = {"Authorization": f"Bearer {admin_login['token']}"}

    stats_res = api_client.get("/api/admin/analytics", headers=admin_headers)
    assert stats_res.status_code == 200
    body = stats_res.json()
    assert body["total_visits"] == 3
    assert body["unique_visitors"] == 2
    assert body["visits_today"] == 3
    assert body["source_breakdown"]["web"] == 2
    assert body["source_breakdown"]["mini_app"] == 1
    assert len(body["daily_visits"]) == 7

    # 5. Admin can toggle web off and back on even while paused
    t1 = api_client.post("/api/admin/toggle-web", headers=admin_headers)
    assert t1.status_code == 200
    assert t1.json()["web_enabled"] is False
    assert api_client.get("/api/grammar/overview").status_code == 503

    t2 = api_client.post("/api/admin/toggle-web", headers=admin_headers)
    assert t2.status_code == 200
    assert t2.json()["web_enabled"] is True

