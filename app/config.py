import os
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent

# 神託の時間窓。毎時 00 分から WINDOW_MINUTES 分間だけ受け付ける
TZ = ZoneInfo(os.getenv("NISHISAMA_TZ", "Asia/Tokyo"))
WINDOW_MINUTES = int(os.getenv("NISHISAMA_WINDOW_MINUTES", "5"))

# 開発用。1 にすると毎分ひらく(本番では設定しない)
DEV_ALWAYS_OPEN = os.getenv("NISHISAMA_DEV_ALWAYS_OPEN") == "1"

# 開発用。1 にすると、STT / LLM / TTS のデバッグログをコンソールに出す
# (子どもの発話と答えの文字も出るので、本番では設定しない)
DEBUG = os.getenv("NISHISAMA_DEBUG") == "1"

DB_PATH =Path(os.getenv("NISHISAMA_DB", BASE_DIR / "nishisama.db"))

# 親用のログ画面の合言葉。空ならログ画面は無効
ADMIN_TOKEN = os.getenv("NISHISAMA_ADMIN_TOKEN", "")

# 画面に並べる子ども。名前は使わず、アイコンで選ばせる
CHILDREN = [
    {"id": "c1", "icon": "🐻"},
    {"id": "c2", "icon": "🐰"},
    {"id": "c3", "icon": "🐥"},
]

# 音声認識(faster-whisper)
# RTX 5070 で CUDA が動かないときは NISHISAMA_WHISPER_DEVICE=cpu, COMPUTE=int8, MODEL=small
WHISPER_MODEL = os.getenv("NISHISAMA_WHISPER_MODEL", "large-v3-turbo")
WHISPER_DEVICE = os.getenv("NISHISAMA_WHISPER_DEVICE", "cuda")
WHISPER_COMPUTE = os.getenv("NISHISAMA_WHISPER_COMPUTE", "float16")

# LLM(Ollama)
OLLAMA_URL = os.getenv("NISHISAMA_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("NISHISAMA_OLLAMA_MODEL", "gemma3:12b")
# qwen3 のような「考えてから答える」モデルは、考える部分で出力の上限を使い切って
# content が空になる。そのため think を切る。gemma3 などには送らない
OLLAMA_THINK_OFF = os.getenv(
    "NISHISAMA_OLLAMA_THINK_OFF", "1" if OLLAMA_MODEL.startswith("qwen3") else "0"
) == "1"

# 音声合成(VOICEVOX ENGINE)
VOICEVOX_URL = os.getenv("NISHISAMA_VOICEVOX_URL", "http://127.0.0.1:50021")
VOICEVOX_SPEAKER = int(os.getenv("NISHISAMA_VOICEVOX_SPEAKER", "3"))
