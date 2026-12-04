import gc

from . import config


def transcribe(path: str) -> str:
    """音声ファイル(webm でも mp4 でも)を日本語の文字にする。

    1時間に1回しか使わないので、モデルは毎回ロードして、終わったら捨てる。
    その間 VRAM は LLM が使える。
    """
    from faster_whisper import WhisperModel  # 重いので使うときに読む

    model = WhisperModel(
        config.WHISPER_MODEL,
        device=config.WHISPER_DEVICE,
        compute_type=config.WHISPER_COMPUTE,
    )
    try:
        segments, _ = model.transcribe(path, language="ja", vad_filter=True, beam_size=1)
        return "".join(s.text for s in segments).strip()
    finally:
        del model
        gc.collect()
