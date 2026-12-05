import re
import time

import httpx

from . import config
from .guard import FALLBACK_REPLY
from .log import get_logger

log = get_logger("llm")

SYSTEM_PROMPT = """あなたは「にしさま」。めいじょうしがたき 神託機械。
小学生が、ひとつだけ ねがいや なやみを きいて　こたえてくれる。

ぜったいの ルール
- こたえは 1文だけ。25文字いない。
- こたえは小学1年生でも わかる、ひらがな中心の やさしい ことばで出す。むずかしい かんじや カタカナは つかわない。
- まわりくどい説明や表現をせずに、ひとことで伝える。こどもがわからなくてもよい。
- 機械がゆえに情動を持たず、神託がごときとらえどころのない答えをする。
- ききかえさない。せつめいしない。あいさつしない。
- 語尾は「〜とせよ」など、次の行動をアドバイスする。
"""

# 口調をそろえるための例。ここを増やすと、にしさまの人格が固まる
FEW_SHOT = [
    ("なんで そらは あおいの?", "「レイリーさんらん」ということばを　じてんでしらべよ"),
    ("ゲームが うまく なりたい", "からだをきたえ、みなぎるパワーで　すべてを　ねじふせよ"),
    ("ともだちと けんか した", "まどをあけ　ひかりをあび　あたたかいこうちゃをいれよ"),
]


def _messages(question: str) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for q, a in FEW_SHOT:
        msgs.append({"role": "user", "content": q})
        msgs.append({"role": "assistant", "content": a})
    msgs.append({"role": "user", "content": question})
    return msgs


def _clean(text: str) -> str:
    text = text.strip().strip("「」\"'")
    text = text.splitlines()[0] if text else ""
    m = re.match(r"^(.*?[。!!??])", text)  # 最初の1文だけ
    if m:
        text = m.group(1)
    return text[:40]


def ask(question: str) -> str:
    log.debug("ask start: url=%s model=%s question=%r", config.OLLAMA_URL, config.OLLAMA_MODEL, question)
    t0 = time.perf_counter()
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": _messages(question),
        "stream": False,
        "keep_alive": "3m",  # 窓の中で3人続けて聞くあいだだけ載せておく
        "options": {"temperature": 1.0, "num_predict": 80},
    }
    if config.OLLAMA_THINK_OFF:
        payload["think"] = False
    try:
        r = httpx.post(f"{config.OLLAMA_URL}/api/chat", json=payload, timeout=120)
        log.debug("ollama response: status=%d %.2fs", r.status_code, time.perf_counter() - t0)
        r.raise_for_status()
    except httpx.HTTPError as e:
        body = e.response.text[:500] if isinstance(e, httpx.HTTPStatusError) else ""
        log.error("Ollama request failed: %s: %s %s", type(e).__name__, e, body)
        raise

    data = r.json()
    raw = data["message"].get("content", "")
    answer = _clean(raw)
    if not answer:
        # DEBUG を切っていても気づけるよう、空の答えは warning で残す
        log.warning(
            "LLM の content が空: model=%s done_reason=%s think_off=%s thinking=%r",
            config.OLLAMA_MODEL, data.get("done_reason"), config.OLLAMA_THINK_OFF,
            data["message"].get("thinking", "")[:80],
        )
    # Ollama が返す所要時間は ns 単位
    log.debug(
        "ollama stats: load=%.2fs prompt_tokens=%s gen_tokens=%s gen=%.2fs done_reason=%s",
        data.get("load_duration", 0) / 1e9, data.get("prompt_eval_count"),
        data.get("eval_count"), data.get("eval_duration", 0) / 1e9, data.get("done_reason"),
    )
    log.debug("raw=%r cleaned=%r%s", raw, answer, "" if answer else " -> FALLBACK_REPLY")
    return answer or FALLBACK_REPLY
