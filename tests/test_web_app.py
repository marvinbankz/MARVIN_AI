from fastapi.testclient import TestClient

import web_app
import web_storage


USER_A = "00000000-0000-0000-0000-000000000001"
USER_B = "00000000-0000-0000-0000-000000000002"


def test_web_status_and_profile(tmp_path, monkeypatch):
    database_path = tmp_path / "web.db"
    monkeypatch.setattr(web_app, "DATABASE_PATH", database_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setitem(
        web_app.app.dependency_overrides,
        web_app.authenticated_user_id,
        lambda: USER_A,
    )

    with TestClient(web_app.app) as client:
        assert client.get("/").status_code == 200
        response = client.post(
            "/api/profile",
            json={"name": "Alex", "favorite_sport": "Basketball"},
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Alex"
        assert client.get("/api/profile").json()["favorite_sport"] == "Basketball"


def test_web_chat_demo_and_clear(tmp_path, monkeypatch):
    database_path = tmp_path / "web-chat.db"
    monkeypatch.setattr(web_app, "DATABASE_PATH", database_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setitem(
        web_app.app.dependency_overrides,
        web_app.authenticated_user_id,
        lambda: USER_A,
    )

    with TestClient(web_app.app) as client:
        response = client.post("/api/chat", json={"message": "Hello MARVIN"})
        assert response.status_code == 200
        assert "Hello" in response.json()["reply"]

        conversations = client.get("/api/conversations").json()
        assert [item["role"] for item in conversations] == ["user", "assistant"]

        assert client.post("/api/conversations/clear").json() == {"ok": True}
        assert client.get("/api/conversations").json() == []


def test_users_only_read_their_own_data(tmp_path, monkeypatch):
    database_path = tmp_path / "web-users.db"
    monkeypatch.setattr(web_app, "DATABASE_PATH", database_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setitem(
        web_app.app.dependency_overrides,
        web_app.authenticated_user_id,
        lambda: USER_A,
    )

    with TestClient(web_app.app) as client:
        client.post("/api/profile", json={"name": "Alex"})
        client.post("/api/chat", json={"message": "private for Alex"})

        web_app.app.dependency_overrides[web_app.authenticated_user_id] = (
            lambda: USER_B
        )
        assert client.get("/api/profile").json()["name"] == ""
        assert client.get("/api/conversations").json() == []

        web_app.app.dependency_overrides[web_app.authenticated_user_id] = (
            lambda: USER_A
        )
        assert client.get("/api/profile").json()["name"] == "Alex"
        assert len(client.get("/api/conversations").json()) == 2


def test_web_api_requires_a_supabase_session(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "DATABASE_PATH", tmp_path / "auth.db")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "public-test-key")

    with TestClient(web_app.app) as client:
        assert client.get("/api/profile").status_code == 401
        assert client.get("/api/auth/config").json() == {
            "url": "https://example.supabase.co",
            "anonKey": "public-test-key",
        }


def test_vercel_requires_durable_database_configuration(tmp_path, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    try:
        web_storage.create_database(tmp_path / "should-not-be-created.db")
    except RuntimeError as error:
        assert "DATABASE_URL is required" in str(error)
    else:
        raise AssertionError("Vercel must not silently use ephemeral SQLite storage.")
