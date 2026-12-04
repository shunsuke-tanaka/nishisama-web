import re

import httpx

from . import config
from .guard import FALLBACK_REPLY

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
    r = httpx.post(
        f"{config.OLLAMA_URL}/api/chat",
        json={
            "model": config.OLLAMA_MODEL,
            "messages": _messages(question),
            "stream": False,
            "keep_alive": "3m",  # 窓の中で3人続けて聞くあいだだけ載せておく
            "options": {"temperature": 1.0, "num_predict": 80},
        },
        timeout=120,
    )
    r.raise_for_status()
    return _clean(r.json()["message"]["content"]) or FALLBACK_REPLY
