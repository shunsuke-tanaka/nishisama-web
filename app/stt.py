import gc
import os
import time

from . import config
from .log import get_logger

log = get_logger("stt")


def transcribe(path: str) -> str:
    """音声ファイル(webm でも mp4 でも)を日本語の文字にする。

    1時間に1回しか使わないので、モデルは毎回ロードして、終わったら捨てる。
    その間 VRAM は LLM が使える。
    """
    from faster_whisper import WhisperModel  # 重いので使うときに読む

    log.debug(
        "transcribe start: file=%s size=%dB model=%s device=%s compute=%s",
        path, os.path.getsize(path), config.WHISPER_MODEL, config.WHISPER_DEVICE, config.WHISPER_COMPUTE,
    )
    t0 = time.perf_counter()
    model = WhisperModel(
        config.WHISPER_MODEL,
        device=config.WHISPER_DEVICE,
        compute_type=config.WHISPER_COMPUTE,
    )
    t1 = time.perf_counter()
    log.debug("model loaded: %.2fs", t1 - t0)
    try:
        segments, info = model.transcribe(path, language="ja", vad_filter=True, beam_size=1)
        # segments は遅延評価なので、join するところで本当の認識が走る
        parts = []
        for s in segments:
            log.debug("segment [%.2f-%.2f] %r", s.start, s.end, s.text)
            parts.append(s.text)
        text = "".join(parts).strip()
        log.debug(
            "transcribe done: %.2fs audio=%.2fs lang=%s(p=%.2f) segments=%d text=%r",
            time.perf_counter() - t1, info.duration, info.language, info.language_probability,
            len(parts), text,
        )
        return text
    except Exception:
        log.exception("transcribe failed")
        raise
    finally:
        del model
        gc.collect()
        log.debug("model released")
