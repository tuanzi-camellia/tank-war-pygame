"""计分规则与关卡结算数据。"""

from __future__ import annotations

from dataclasses import dataclass


ENEMY_POINTS = {"1": 100, "2": 200, "3": 300, "4": 400}


def enemy_points(tank) -> int:
    return ENEMY_POINTS.get(str(getattr(tank, "tanktype", "1")), 100)


@dataclass(frozen=True)
class LevelResult:
    level: int
    won: bool
    score: int
    kills: int
    shots: int
    clear_bonus: int = 0
