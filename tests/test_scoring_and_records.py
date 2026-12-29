from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tankgame.records import HighScoreStore
from tankgame.scoring import enemy_points


class HighScoreStoreTests(unittest.TestCase):
    def test_missing_and_corrupt_file_fall_back_to_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            store = HighScoreStore(path)
            self.assertEqual(store.load(), 0)
            path.write_text("{not-json", encoding="utf-8")
            self.assertEqual(store.load(), 0)

    def test_update_only_persists_a_higher_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "records.json"
            store = HighScoreStore(path)
            self.assertEqual(store.update(800), (800, True))
            self.assertEqual(store.load(), 800)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"best_score": 800})
            self.assertEqual(store.update(500), (800, False))
            self.assertEqual(store.load(), 800)
            self.assertEqual(store.update(800), (800, False))

    def test_negative_score_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = HighScoreStore(Path(tmp) / "records.json")
            with self.assertRaises(ValueError):
                store.save(-1)


class ScoringTests(unittest.TestCase):
    def test_points_follow_enemy_type(self):
        expected = {"1": 100, "2": 200, "3": 300, "4": 400}
        for tank_type, points in expected.items():
            self.assertEqual(enemy_points(SimpleNamespace(tanktype=tank_type)), points)
        self.assertEqual(enemy_points(SimpleNamespace(tanktype="unknown")), 100)


if __name__ == "__main__":
    unittest.main()
