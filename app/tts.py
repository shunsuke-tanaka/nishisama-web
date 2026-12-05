import time

import httpx

from . import config
from .log import get_logger

log = get_logger("tts")


def synthesize(text: str) -> bytes:
    """VOICEVOX ENGINE で wav を作る。少しゆっくり、少し低めにして神託っぽくする。"""
    base = config.VOICEVOX_URL
    speaker = config.VOICEVOX_SPEAKER

    log.debug("synthesize start: url=%s speaker=%d text=%r", base, speaker, text)
    t0 = time.perf_counter()
    try:
        q = httpx.post(
            f"{base}/audio_query", params={"text": text, "speaker": speaker}, timeout=30
        )
        log.debug("audio_query: status=%d %.2fs", q.status_code, time.perf_counter() - t0)
        q.raise_for_status()
        query = q.json()
        query["speedScale"] = 0.85
        query["pitchScale"] = -0.05
        query["prePhonemeLength"] = 0.6  # 話しはじめる前に、ちょっと間をあける

        t1 = time.perf_counter()
        s = httpx.post(
            f"{base}/synthesis", params={"speaker": speaker}, json=query, timeout=60
        )
        log.debug("synthesis: status=%d %.2fs", s.status_code, time.perf_counter() - t1)
        s.raise_for_status()
    except httpx.HTTPError as e:
        body = e.response.text[:500] if isinstance(e, httpx.HTTPStatusError) else ""
        log.error("VOICEVOX request failed: %s: %s %s", type(e).__name__, e, body)
        raise
    log.debug("synthesize done: %.2fs wav=%dB", time.perf_counter() - t0, len(s.content))
    return s.content
