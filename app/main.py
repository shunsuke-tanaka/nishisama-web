import html
import os
import tempfile
import threading
from datetime import datetime
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from . import config, guard, llm, stt, tts
from .store import Store
from .window import Window, current_window

app = FastAPI()
store = Store(config.DB_PATH)
gpu_lock = threading.Lock()  # STT → LLM → TTS は1人ずつ順番に通す
CHILD_IDS = {c["id"] for c in config.CHILDREN}


def get_window() -> Window | None:
    return current_window(datetime.now(config.TZ), config.WINDOW_MINUTES, config.DEV_ALWAYS_OPEN)


@app.get("/")
def index():
    return FileResponse(config.BASE_DIR / "static" / "index.html")


@app.get("/state")
def state(response: Response):
    response.headers["Cache-Control"] = "no-store"
    w = get_window()
    if w is None:
        return {"open": False}  # 時間外は、何も教えない
    used = store.used_children(w.start.isoformat())
    left = int((w.end - datetime.now(config.TZ)).total_seconds())
    return {
        "open": True,
        "seconds_left": max(left, 0),
        "children": [{**c, "used": c["id"] in used} for c in config.CHILDREN],
    }


def _wav_response(text: str, wav: bytes, retry: bool) -> Response:
    # 日本語はヘッダに直接入れられないので URL エンコードする
    return Response(
        content=wav,
        media_type="audio/wav",
        headers={"X-Answer": quote(text), "X-Retry": "1" if retry else "0"},
    )


@app.post("/ask")
def ask(child_id: str = Form(...), audio: UploadFile = File(...)):
    w = get_window()
    # 時間外・知らない子・聞いたあと。どれも同じく、黙って何も返さない
    if w is None or child_id not in CHILD_IDS:
        return Response(status_code=204)
    key = w.start.isoformat()
    if not store.reserve(child_id, key):
        return Response(status_code=204)

    suffix = ".mp4" if "mp4" in (audio.content_type or "") else ".webm"
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    try:
        tmp.write(audio.file.read())
        tmp.close()

        with gpu_lock:
            question = stt.transcribe(tmp.name)
            if not question:
                store.release(child_id, key)  # 聞き取れなかったら、もう一度ためせる
                return _wav_response(guard.RETRY_REPLY, tts.synthesize(guard.RETRY_REPLY), retry=True)

            answer = guard.SAFE_REPLY if guard.needs_adult(question) else llm.ask(question)
            wav = tts.synthesize(answer)

        store.finish(child_id, key, question, answer)
        return _wav_response(answer, wav, retry=False)
    except Exception:
        store.release(child_id, key)
        raise
    finally:
        os.unlink(tmp.name)


@app.get("/log", response_class=HTMLResponse)
def log(token: str = ""):
    """親用。子どもたちが何を聞いて、何を答えたか。"""
    if not config.ADMIN_TOKEN or token != config.ADMIN_TOKEN:
        raise HTTPException(status_code=404)
    rows = "".join(
        f"<tr><td>{html.escape(w)}</td><td>{html.escape(c)}</td>"
        f"<td>{html.escape(q or '')}</td><td>{html.escape(a or '')}</td></tr>"
        for w, c, q, a in store.recent()
    )
    return (
        "<meta charset=utf-8><meta name=viewport content='width=device-width'>"
        "<style>body{font:14px sans-serif;padding:8px}td{border-bottom:1px solid #ccc;padding:4px}</style>"
        f"<table>{rows}</table>"
    )
