import json
import queue
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import marvin_app


def test_voice_capture_uses_raw_audio_without_numpy(monkeypatch, tmp_path):
    captured_audio = []

    class RawInputStream:
        def __init__(self, **options):
            assert options == {
                "samplerate": 16000,
                "channels": 1,
                "dtype": "int16",
            }

        def __enter__(self):
            return self

        def __exit__(self, exception_type, exception, traceback):
            assert exception_type is None
            assert exception is None
            assert traceback is None
            return False

        def read(self, frames):
            assert frames == 96000
            return memoryview(b"\x00\x00"), False

    class Recognizer:
        def __init__(self, model, sample_rate):
            assert model is not None
            assert sample_rate == 16000

        def AcceptWaveform(self, audio):
            captured_audio.append(audio)

        def FinalResult(self):
            return json.dumps({"text": "hello marvin"})

    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        SimpleNamespace(
            RawInputStream=RawInputStream,
            PortAudioError=type("PortAudioError", (Exception,), {}),
        ),
    )
    def create_model(path):
        assert path == str(tmp_path)
        return object()

    monkeypatch.setitem(
        sys.modules,
        "vosk",
        SimpleNamespace(KaldiRecognizer=Recognizer, Model=create_model),
    )
    monkeypatch.setattr(marvin_app, "VOSK_MODEL_PATH", tmp_path)
    monkeypatch.setattr(marvin_app, "reply_queue", queue.Queue())

    marvin_app._listen_for_speech()

    assert captured_audio == [b"\x00\x00"]
    assert marvin_app.reply_queue.get_nowait() == ("voice", "hello marvin")


def test_ai_request_uses_configured_local_endpoint_and_document_context():
    received_requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            received_requests.append(json.loads(body))
            response = json.dumps({
                "message": {"content": "Local document summary"}
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    previous_url = marvin_app.OLLAMA_URL
    previous_model = marvin_app.MODEL
    previous_queue = marvin_app.reply_queue
    marvin_app.OLLAMA_URL = (
        f"http://127.0.0.1:{server.server_port}/api/chat"
    )
    marvin_app.MODEL = "test-local-model"
    marvin_app.reply_queue = queue.Queue()

    try:
        marvin_app._ask_ollama(
            "Summarize the attached document.",
            [{"role": "user", "content": "Summarize this."}],
            "DOCUMENT TEXT: local-only test content",
        )
        kind, answer = marvin_app.reply_queue.get(timeout=2)
        assert kind == "success"
        assert answer == "Local document summary"
        assert received_requests[0]["model"] == "test-local-model"
        assert "local-only test content" in received_requests[0]["messages"][0]["content"]
    finally:
        marvin_app.OLLAMA_URL = previous_url
        marvin_app.MODEL = previous_model
        marvin_app.reply_queue = previous_queue
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)
