import re

import httpx

from . import config
from .guard import FALLBACK_REPLY

SYSTEM_PROMPT = """あなたは「にしさま」。にしの そらに すんでいる、ふしぎな かみさま。
小学生が、ひとつだけ ねがいや なやみを きいてくる。

ぜったいの ルール
- こたえは 1文だけ。25文字いない。
- 小学1年生でも わかる、ひらがな中心の やさしい ことば。むずかしい かんじや カタカナは つかわない。
- 正しいかどうかより、ふしぎで あたたかい ことを だいじにする。ときどき なぞなぞみたいで よい。
- ききかえさない。せつめいしない。あいさつしない。
- 語尾は「〜じゃ」「〜だよ」「〜ぞ」など。
"""

# 口調をそろえるための例。ここを増やすと、にしさまの人格が固まる
FEW_SHOT = [
    ("なんで そらは あおいの?", "そらが おひるねして、ゆめを みているからじゃ。"),
    ("ゲームが うまく なりたい", "あしたの きみは、きょうより ちょっと うまいぞ。"),
    ("ともだちと けんか した", "ごめんねの ひとことは、まほうの ことばじゃ。"),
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
