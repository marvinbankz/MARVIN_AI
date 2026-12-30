# MARVIN AI

MARVIN uses Ollama on the local computer for AI responses. It does not need an internet connection after the Ollama model and optional voice model are installed.

## Windows desktop setup

1. Install Ollama and download the configured model, for example `ollama pull qwen2.5:1.5b`.
2. In PowerShell, create the project environment and install dependencies:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
   ```

3. For offline English speech recognition, download its model once while online:

   ```powershell
   .\.venv\Scripts\python.exe download_voice_model.py
   ```

4. Run the app using the project environment:

   ```powershell
   .\run_windows.cmd
   ```

   Speech output uses the installed Windows English voice. If no microphone is available, text chat and speech output still work.

   Do not start `main.py` with a different/global Python interpreter: voice packages are installed in `.venv`. In VS Code, select `.venv\Scripts\python.exe` as the workspace interpreter.

## Documents and privacy

MARVIN can read TXT, Markdown, CSV, PDF, and DOCX files. It extracts up to 30,000 characters per file; scanned PDFs that contain only images need OCR and are not supported. The document text is not saved in chat history or the profile database. It is included with the question sent to the Ollama endpoint shown in Settings, so use `localhost` or a trusted private-network server.

Chat history, profile facts, and settings are stored in SQLite. Clearing the conversation does not delete profile facts. A packaged Windows build stores its database under `%LOCALAPPDATA%\MarvinAI`.

## Tests and Windows packaging

Run focused tests:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Build the Windows app:

```powershell
.\build_windows.cmd
```

The portable app is written to `dist\MARVIN_AI`. If Inno Setup is installed and `ISCC.exe` is on `PATH`, the script also creates `dist\installer\MARVIN_AI_Setup.exe`. The voice model is included in the build only when it has been downloaded first. Run `dist\MARVIN_AI\MARVIN_AI.exe --self-test` to check the packaged speech model and local audio dependencies.

## Web deployment (Render or Vercel)

The web app uses Supabase Auth and Postgres. To deploy with Render, create a
Supabase project, then create a Render Blueprint from this repository's
`render.yaml`. Render will prompt for the environment variables marked
`sync: false`. For Vercel, create a project from this repository and configure
the same server-side variables:

- `SUPABASE_URL`: Supabase project URL.
- `SUPABASE_ANON_KEY`: Supabase publishable/anon key.
- `DATABASE_URL`: Supabase Postgres connection string, preferably the session
  pooler URL.
- `GEMINI_API_KEY` (optional): enables Gemini; without it, the app stays in demo
  mode. If set, all users share this key and its usage may incur charges.
- `GEMINI_MODEL` (optional): defaults to `gemini-2.5-flash`.

The app creates its private database schema during startup. Enable email/password
sign-up in Supabase Auth. The browser client uses the public anon key; keep the
database connection string and Gemini key server-side only. Enter secret values
in the hosting provider's environment settings; never commit them to GitHub or
put them in frontend code.
For $0 AI usage, leave `GEMINI_API_KEY` unset; demo replies will be used.
New accounts are private to each Supabase user. Configure Supabase's **Site URL**
to the deployed HTTPS app URL after the first deployment.

To keep existing desktop history, sign up in the deployed app, then copy that
account's UUID from Supabase **Authentication > Users**. In PowerShell, set
`DATABASE_URL` to the Supabase connection string and run:

```powershell
.\.venv\Scripts\python.exe migrate_web_data.py .\marvin_ai.db SUPABASE-USER-UUID
```

The import is recorded and the same database cannot be imported twice for that
account. The desktop database is not modified by web deployment.

For a custom domain on Vercel, add it under the project's **Settings > Domains**
and follow the DNS records Vercel provides.

Hosting and Supabase plans have usage limits. Check provider pricing and limits;
Gemini API usage and domain registration or renewal may incur separate charges.

## Android
MARVIN AI includes a responsive PWA and FastAPI backend that can be installed on Android and packaged as a Trusted Web Activity.

Run the web app:

```powershell
.\.venv\Scripts\python.exe -m uvicorn web_app:app --host 0.0.0.0 --port 8000
```

Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL` before running the
web app locally; user data is separated by Supabase account. The demo AI mode
works without a Gemini key. Set `GEMINI_API_KEY` to enable Gemini:

```powershell
$env:GEMINI_API_KEY="your-key"
$env:GEMINI_MODEL="gemini-2.5-flash"
```

Do not place the API key in web or Android source files. Deploy the app over HTTPS before creating a TWA. Deployment instructions are in `android/README.md`.
