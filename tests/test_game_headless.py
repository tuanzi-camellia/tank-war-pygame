from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from tankgame import TankWarGame
from tankgame.game import Config
from tankgame.level import GameLevel
from tankgame.scoring import LevelResult
from tankgame.sprites import EnemyTank, Home, PlayerTank


class HeadlessGameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = TankWarGame()
        cls.cfg = Config
        cls.loader = cls.game.resource_loader

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_required_assets_exist(self):
        level_files = sorted(Path(Config.LEVELFILEDIR).glob("*.lvl"))
        self.assertEqual([p.name for p in level_files], ["1.lvl", "2.lvl", "3.lvl"])
        for group in self.loader.images.values():
            self.assertTrue(group)
        self.assertEqual(set(self.loader.fonts), {"start", "switch", "end", "gaming", "score", "pause"})
        self.assertEqual(len(self.loader.sounds), 7)

    def test_level_parser_and_reward_rules(self):
        level = GameLevel(1, Path(Config.LEVELFILEDIR) / "1.lvl", False, self.cfg, self.loader)
        self.assertGreater(level.total_enemy_num, 0)
        self.assertGreaterEqual(level.max_enemy_num, 1)
        self.assertGreater(len(level.scene_elems["brick_group"]), 0)
        self.assertEqual(len(level.player_tank_positions), 2)
        level.reward_enemy(type("Tank", (), {"tanktype": "4"})())
        self.assertEqual((level.score, level.kills), (400, 1))

    def test_player_can_move_shoot_and_has_cooldown(self):
        level = self._level()
        tank = PlayerTank(
            name="player1", position=(100, 100),
            player_tank_images=self.loader.images["player"], border_len=Config.BORDER_LEN,
            screensize=[630, 630], bullet_images=self.loader.images["bullet"],
            protected_mask=self.loader.images["others"]["protect"],
            boom_image=self.loader.images["others"]["boom_static"],
        )
        first = tank.shoot()
        self.assertIsNotNone(first)
        self.assertFalse(tank.shoot(), "冷却期间不应连续发射")
        self.assertEqual(tank.move_cache_time, 1, "玩家坦克应逐帧移动")
        self.assertEqual(tank.speed, 3)
        start_y = first.rect.y
        self.assertFalse(first.move())
        self.assertEqual(first.rect.y, start_y - first.speed)
        for _ in range(tank.bullet_cooling_time):
            tank.update()
        # 在空场地中向右移动，验证方向切换、矩形位移和履带动画入口。
        tanks = pygame.sprite.Group(tank)
        tanks.remove(tank)
        empty_scene = {
            "brick_group": pygame.sprite.Group(), "iron_group": pygame.sprite.Group(),
            "river_group": pygame.sprite.Group(), "ice_group": pygame.sprite.Group(),
        }
        home = Home(position=(600, 0), images=self.loader.images["home"])
        start_x = tank.rect.x
        tank.move("right", empty_scene, tanks, pygame.sprite.Group(), home)
        tanks.add(tank)
        self.assertEqual(tank.direction, "right")
        self.assertEqual(tank.rect.x, start_x + tank.speed)
        self.assertIsNotNone(tank.shoot(), "冷却结束后应能再次发射")
        self.assertTrue(tank.decreaseTankLevel())
        self.assertEqual(tank.num_lifes, 2)
        self.assertTrue(tank.booming_flag)

    def test_a_cleared_level_returns_score_and_bonus(self):
        level = self._level()
        level.total_enemy_num = 0
        result = level.start(pygame.display.get_surface())
        self.assertIsInstance(result, LevelResult)
        self.assertTrue(result.won)
        # 第 1 关基础奖励 300，单人初始尚有 3 条备用生命，共 300 奖励。
        self.assertEqual(result.clear_bonus, 600)
        self.assertEqual(result.score, 600)
        self.assertEqual(result.kills, 0)

    def test_pause_loop_and_spawn_event_are_exercised(self):
        level = self._level()
        frames = {"count": 0}
        moved_directions = []
        original_move = PlayerTank.move

        def record_move(tank, direction, *args, **kwargs):
            moved_directions.append(direction)
            return original_move(tank, direction, *args, **kwargs)

        class StopSmoke(Exception):
            pass

        def scripted_events():
            frames["count"] += 1
            if frames["count"] == 8:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p)]
            if frames["count"] == 14:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p)]
            if frames["count"] == 15:
                # 同一帧内按下并松开空格，模拟一次极短的快速点击。
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE)]
            if frames["count"] == 16:
                # 同样模拟一次快速点按 W，不应因为帧间松开而丢失。
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w),
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_w)]
            if frames["count"] == 18:
                return [pygame.event.Event(pygame.constants.USEREVENT)]
            if frames["count"] == 28:
                raise StopSmoke
            return []

        with patch.object(pygame.event, "get", side_effect=scripted_events), patch.object(PlayerTank, "move", new=record_move):
            with self.assertRaises(StopSmoke):
                level.start(pygame.display.get_surface())
        self.assertEqual(frames["count"], 28)
        self.assertEqual(level.shots, 1, "快速点击空格也应成功发射")
        self.assertIn("up", moved_directions, "快速点按方向键也应移动")

    def test_enemy_ai_roles_aiming_and_targeted_movement(self):
        enemy = EnemyTank(
            enemy_tank_images=self.loader.images["enemy"], appear_image=self.loader.images["others"]["appear"],
            position=(100, 100), border_len=Config.BORDER_LEN, screensize=[630, 630],
            bullet_images=self.loader.images["bullet"], food_images=self.loader.images["food"],
            boom_image=self.loader.images["others"]["boom_static"],
        )
        player = pygame.sprite.Sprite()
        player.rect = pygame.Rect(300, 100, 48, 48)
        player.num_lifes = 3
        players = pygame.sprite.Group(player)
        home = Home(position=(520, 500), images=self.loader.images["home"])
        # 快速型追最近玩家，重型优先大本营。
        enemy.tanktype = "1"
        self.assertEqual(enemy._target_rect(players, home), player.rect)
        enemy.tanktype = "2"
        self.assertEqual(enemy._target_rect(players, home), home.rect)
        # 回到快速型：目标在右侧同一行，应朝右瞄准并可向右开火。
        enemy.tanktype = "1"
        enemy.speed = 4
        enemy.direction = "up"
        enemy.move_cache_time = 1
        enemy.move_cache_count = 0
        empty_scene = {k: pygame.sprite.Group() for k in ("brick_group", "iron_group", "ice_group", "river_group")}
        enemy.move(empty_scene, players, pygame.sprite.Group(), home)
        self.assertEqual(enemy.direction, "right")
        self.assertEqual(enemy.aim_direction, "right")
        bullet = enemy.shoot()
        self.assertIsNotNone(bullet)
        self.assertEqual(bullet.direction, "right")

        # 正前方放一段铁墙，路径应绕行而不是停住。
        detour = EnemyTank(
            enemy_tank_images=self.loader.images["enemy"], appear_image=self.loader.images["others"]["appear"],
            position=(99, 99), border_len=Config.BORDER_LEN, screensize=[630, 630],
            bullet_images=self.loader.images["bullet"], food_images=self.loader.images["food"],
            boom_image=self.loader.images["others"]["boom_static"],
        )
        detour.tanktype = "1"
        wall = pygame.sprite.Group()
        for row in (4, 5):
            block = pygame.sprite.Sprite()
            block.rect = pygame.Rect(3 + 7 * 24, 3 + row * 24, 24, 24)
            wall.add(block)
        obstacle_scene = dict(empty_scene)
        obstacle_scene["iron_group"] = wall
        goal_player = pygame.sprite.Sprite()
        goal_player.rect = pygame.Rect(243, 99, 48, 48)
        goal_player.num_lifes = 3
        goal_group = pygame.sprite.Group(goal_player)
        path = detour._find_path(obstacle_scene, goal_player.rect, home)
        self.assertGreater(len(path), 2, "遇到铁墙应规划出绕行路线")
        before = detour.rect.copy()
        detour._path_move(obstacle_scene, goal_group, pygame.sprite.Group(), home)
        self.assertNotEqual(detour.rect, before, "有可行绕行路线时敌人不应原地不动")

    def _level(self):
        return GameLevel(1, Path(Config.LEVELFILEDIR) / "1.lvl", False, self.cfg, self.loader)


if __name__ == "__main__":
    unittest.main()
