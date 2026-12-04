import httpx

from . import config


def synthesize(text: str) -> bytes:
    """VOICEVOX ENGINE で wav を作る。少しゆっくり、少し低めにして神託っぽくする。"""
    base = config.VOICEVOX_URL
    speaker = config.VOICEVOX_SPEAKER

    q = httpx.post(
        f"{base}/audio_query", params={"text": text, "speaker": speaker}, timeout=30
    )
    q.raise_for_status()
    query = q.json()
    query["speedScale"] = 0.85
    query["pitchScale"] = -0.05
    query["prePhonemeLength"] = 0.6  # 話しはじめる前に、ちょっと間をあける

    s = httpx.post(
        f"{base}/synthesis", params={"speaker": speaker}, json=query, timeout=60
    )
    s.raise_for_status()
    return s.content
