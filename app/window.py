from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime


def current_window(now: datetime, minutes: int, dev_always_open: bool = False) -> Window | None:
    """now が神託の時間窓の中なら Window を、外なら None を返す。

    通常は毎時 00 分から minutes 分間。開発用に、毎分ひらく窓も作れる。
    """
    if dev_always_open:
        start = now.replace(second=0, microsecond=0)
        return Window(start, start + timedelta(minutes=1))

    start = now.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=minutes)
    if start <= now < end:
        return Window(start, end)
    return None
