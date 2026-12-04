import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["NISHISAMA_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.window import current_window  # noqa: E402

JST = ZoneInfo("Asia/Tokyo")


def t(h, m, s=0):
    return datetime(2026, 12, 4, h, m, s, tzinfo=JST)


def test_window_edges():
    assert current_window(t(12, 0, 0), 5) is not None
    assert current_window(t(12, 4, 59), 5) is not None
    assert current_window(t(12, 5, 0), 5) is None
    assert current_window(t(12, 30), 5) is None
    assert current_window(t(12, 0), 5).start == t(12, 0)


def fake_pipeline(monkeypatch, transcript="そらは なんで あおいの"):
    calls = {"llm": 0}

    def fake_llm(q):
        calls["llm"] += 1
        return "ゆめを みているからじゃ。"

    monkeypatch.setattr(main.stt, "transcribe", lambda p: transcript)
    monkeypatch.setattr(main.llm, "ask", fake_llm)
    monkeypatch.setattr(main.tts, "synthesize", lambda text: b"RIFFfake")
    return calls


def post(client, child="c1"):
    return client.post("/ask", data={"child_id": child}, files={"audio": ("v", b"x", "audio/webm")})


def open_window(monkeypatch, hour):
    w = current_window(t(hour, 1), 5)
    monkeypatch.setattr(main, "get_window", lambda: w)


def test_closed_window_is_silent(monkeypatch):
    fake_pipeline(monkeypatch)
    monkeypatch.setattr(main, "get_window", lambda: None)
    c = TestClient(main.app)
    assert c.get("/state").json() == {"open": False}
    r = post(c)
    assert r.status_code == 204 and r.content == b""


def test_one_question_per_child_per_window(monkeypatch):
    calls = fake_pipeline(monkeypatch)
    open_window(monkeypatch, 13)
    c = TestClient(main.app)

    r = post(c, "c1")
    assert r.status_code == 200 and r.content == b"RIFFfake"
    assert r.headers["X-Retry"] == "0"
    assert post(c, "c1").status_code == 204       # 同じ窓で2回目は無視
    assert post(c, "c2").status_code == 200       # 別の子はOK
    assert post(c, "zzz").status_code == 204      # 知らない子は無視
    assert calls["llm"] == 2

    used = {k["id"]: k["used"] for k in c.get("/state").json()["children"]}
    assert used == {"c1": True, "c2": True, "c3": False}

    open_window(monkeypatch, 14)                  # 次の窓ではまた聞ける
    assert post(c, "c1").status_code == 200


def test_sensitive_question_skips_llm(monkeypatch):
    calls = fake_pipeline(monkeypatch, transcript="ともだちに いじめられてる")
    open_window(monkeypatch, 15)
    c = TestClient(main.app)
    r = post(c, "c1")
    assert r.status_code == 200
    assert calls["llm"] == 0


def test_unheard_voice_gives_slot_back(monkeypatch):
    fake_pipeline(monkeypatch, transcript="")
    open_window(monkeypatch, 16)
    c = TestClient(main.app)
    r = post(c, "c1")
    assert r.status_code == 200 and r.headers["X-Retry"] == "1"
    fake_pipeline(monkeypatch)
    assert post(c, "c1").headers["X-Retry"] == "0"  # 枠は消費されていない
