"""最高分的持久化读写。"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


class HighScoreStore:
    """把最高分保存为可读的 JSON；写入失败时不破坏旧纪录。"""

    def __init__(self, path: str | os.PathLike | None = None):
        default = Path(__file__).resolve().parent.parent / "data" / "records.json"
        self.path = Path(os.environ.get("TANKWAR_SAVE_PATH", path or default))

    def load(self) -> int:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            score = data.get("best_score", 0)
            return score if isinstance(score, int) and score >= 0 else 0
        except (OSError, ValueError, TypeError, AttributeError):
            return 0

    def save(self, score: int) -> bool:
        if not isinstance(score, int) or score < 0:
            raise ValueError("score must be a non-negative integer")
        tmp_name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix="records-", suffix=".tmp", dir=self.path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump({"best_score": score}, stream, ensure_ascii=False)
                stream.write("\n")
            os.replace(tmp_name, self.path)
            return True
        except OSError:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            return False

    def update(self, score: int) -> tuple[int, bool]:
        """返回 (历史最高分, 是否刷新纪录)。"""
        previous = self.load()
        if score > previous:
            self.save(score)
            return score, True
        return previous, False
