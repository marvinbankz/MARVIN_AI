import json
import os
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from web_storage import (
    clear_conversations,
    create_database,
    get_conversations,
    get_fact,
    save_chat,
    save_fact,
)


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.getenv("MARVIN_WEB_DB_PATH", str(BASE_DIR / "marvin_web.db"))
)
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

@asynccontextmanager
async def lifespan(_app):
    create_database(DATABASE_PATH)
    yield


app = FastAPI(title="MARVIN AI", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


class ChatRequest(BaseModel):
    message: str


class ProfileRequest(BaseModel):
    name: str = ""
    favorite_sport: str = ""


def demo_reply(message, user_id):
    normalized = message.casefold()
    name = get_fact("name", user_id, DATABASE_PATH) or ""
    sport = get_fact("favorite sport", user_id, DATABASE_PATH) or ""

    if "my name is" in normalized:
        return "Thanks. I have saved that in your profile."
    if "name" in normalized and name:
        return f"Your name is {name}."
    if "sport" in normalized and sport:
        return f"Your favourite sport is {sport}."
    if "hello" in normalized or "hi " in normalized:
        return f"Hello{' ' + name if name else ''}. How can I help?"
    return (
        "I received your message. Demo mode is active; set GEMINI_API_KEY "
        "to enable the hosted Gemini model."
    )


def gemini_reply(message, user_id):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    name = get_fact("name", user_id, DATABASE_PATH) or ""
    sport = get_fact("favorite sport", user_id, DATABASE_PATH) or ""
    system_instruction = (
        "You are MARVIN AI, a helpful personal assistant. "
        "Give clear, useful, friendly answers."
    )
    if name:
        system_instruction += f" The user's name is {name}."
    if sport:
        system_instruction += f" The user's favourite sport is {sport}."

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
        ":generateContent"
    )
    payload = json.dumps({
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": message}]}],
    }).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except (urllib.error.URLError, KeyError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini request failed: {error}",
        ) from error


async def authenticated_user_id(request: Request):
    supabase_url = os.getenv("SUPABASE_URL")
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    authorization = request.headers.get("authorization", "")
    if not supabase_url or not anon_key:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured on the server.",
        )
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")

    auth_request = urllib.request.Request(
        f"{supabase_url.rstrip('/')}/auth/v1/user",
        headers={
            "apikey": anon_key,
            "Authorization": authorization,
        },
    )
    try:
        with urllib.request.urlopen(auth_request, timeout=10) as response:
            user = json.loads(response.read().decode("utf-8"))
        return str(user["id"])
    except urllib.error.HTTPError as error:
        if error.code in (400, 401, 403):
            raise HTTPException(
                status_code=401,
                detail="Your session is invalid or expired. Please sign in again.",
            ) from error
        raise HTTPException(
            status_code=503,
            detail="Authentication service is temporarily unavailable.",
        ) from error
    except (urllib.error.URLError, KeyError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="Could not verify your sign-in. Please try again.",
        ) from error


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {"name": ""},
    )


@app.get("/api/auth/config")
async def auth_config():
    return {
        "url": os.getenv("SUPABASE_URL", ""),
        "anonKey": os.getenv("SUPABASE_ANON_KEY", ""),
    }


@app.get("/api/status")
async def status():
    return {
        "service": "MARVIN AI",
        "ai": "gemini" if os.getenv("GEMINI_API_KEY") else "demo",
        "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    }


@app.get("/api/conversations")
async def conversations(user_id: str = Depends(authenticated_user_id)):
    return get_conversations(user_id, DATABASE_PATH)


@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    user_id: str = Depends(authenticated_user_id),
):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message is required")

    save_chat("user", message, user_id, DATABASE_PATH)
    answer = gemini_reply(message, user_id) or demo_reply(message, user_id)
    save_chat("assistant", answer, user_id, DATABASE_PATH)
    return {"reply": answer}


@app.post("/api/conversations/clear")
async def clear_conversation_history(
    user_id: str = Depends(authenticated_user_id),
):
    clear_conversations(user_id, DATABASE_PATH)
    return {"ok": True}


@app.get("/api/profile")
async def profile(user_id: str = Depends(authenticated_user_id)):
    return {
        "name": get_fact("name", user_id, DATABASE_PATH) or "",
        "favorite_sport": get_fact("favorite sport", user_id, DATABASE_PATH) or "",
    }


@app.post("/api/profile")
async def update_profile(
    request: ProfileRequest,
    user_id: str = Depends(authenticated_user_id),
):
    name = request.name.strip()
    sport = request.favorite_sport.strip()
    if name:
        save_fact("name", name, user_id, DATABASE_PATH)
    if sport:
        save_fact("favorite sport", sport, user_id, DATABASE_PATH)
    return {"name": name, "favorite_sport": sport}


@app.get("/manifest.webmanifest")
async def manifest():
    return FileResponse(STATIC_DIR / "manifest.webmanifest")


@app.get("/sw.js")
async def service_worker():
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/privacy")
async def privacy():
    return HTMLResponse("""
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MARVIN AI Privacy Policy</title></head>
<body style="max-width:760px;margin:40px auto;padding:0 20px;font-family:Arial,sans-serif">
<h1>MARVIN AI Privacy Policy</h1>
<p>MARVIN AI stores chat history and profile details in the server database to provide the service.</p>
<p>When Gemini is enabled, message text may be sent securely to Google's Gemini API for response generation.</p>
<p>Do not enter passwords, payment details, government identifiers, or other sensitive information.</p>
<p>Users can clear chat history from the app. Profile details can be changed or removed from Profile settings.</p>
<p>Contact the app publisher before launch to provide a real support and account deletion contact.</p>
</body>
</html>
""")
