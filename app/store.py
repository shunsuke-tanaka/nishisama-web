import sqlite3
import threading
from datetime import datetime


class Store:
    """質問のログと「この窓でこの子はもう聞いたか」を持つ。"""

    def __init__(self, path):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS asks (
                    child_id TEXT NOT NULL,
                    window_start TEXT NOT NULL,
                    question TEXT,
                    answer TEXT,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (child_id, window_start)
                )
                """
            )
            self._conn.commit()

    def reserve(self, child_id: str, window_start: str) -> bool:
        """枠を先に押さえる。すでに聞いていたら False。連打や二重送信はここで止まる。"""
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO asks (child_id, window_start, created_at) VALUES (?, ?, ?)",
                    (child_id, window_start, datetime.now().isoformat(timespec="seconds")),
                )
                self._conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    def release(self, child_id: str, window_start: str) -> None:
        """聞き取れなかったときなど、枠を返す。"""
        with self._lock:
            self._conn.execute(
                "DELETE FROM asks WHERE child_id = ? AND window_start = ?",
                (child_id, window_start),
            )
            self._conn.commit()

    def finish(self, child_id: str, window_start: str, question: str, answer: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE asks SET question = ?, answer = ? WHERE child_id = ? AND window_start = ?",
                (question, answer, child_id, window_start),
            )
            self._conn.commit()

    def used_children(self, window_start: str) -> set[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT child_id FROM asks WHERE window_start = ?", (window_start,)
            ).fetchall()
        return {r[0] for r in rows}

    def recent(self, limit: int = 100):
        with self._lock:
            return self._conn.execute(
                "SELECT window_start, child_id, question, answer FROM asks "
                "WHERE question IS NOT NULL ORDER BY window_start DESC, created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
