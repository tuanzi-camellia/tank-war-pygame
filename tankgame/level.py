'''
Function:
    用于运行某一游戏关卡
Author:
    Charles
微信公众号:
    Charles的皮卡丘
'''
import pygame
import random
from .sprites import *
from .core import QuitGame
from .effects import EffectManager
from .gamepad import GamepadController
from .scoring import LevelResult, enemy_points


class ReturnToMenu(Exception):
    """玩家从暂停菜单选择返回主菜单。"""


'''用于运行某一游戏关卡'''
class GameLevel():
    def __init__(self, gamelevel, levelfilepath, is_dual_mode, cfg, resource_loader, **kwargs):
        self.cfg = cfg
        # 关卡地图路径
        self.gamelevel = gamelevel
        self.levelfilepath = levelfilepath
        # 本关战绩：得分由击毁坦克和过关奖励组成
        self.score = 0
        self.kills = 0
        self.shots = 0
        self.effects = EffectManager()
        # 资源加载器
        self.resource_loader = resource_loader
        self.sounds = self.resource_loader.sounds
        # 是否为双人模式
        self.is_dual_mode = is_dual_mode
        # 地图规模参数
        self.border_len = cfg.BORDER_LEN
        self.grid_size = cfg.GRID_SIZE
        self.width, self.height = cfg.SCREENSIZE
        self.panel_width = cfg.PANEL_WIDTH
        # 字体
        self.font = resource_loader.fonts['gaming']
        # 关卡场景元素
        self.scene_elems = {
            'brick_group': pygame.sprite.Group(), 
            'iron_group': pygame.sprite.Group(),
            'ice_group': pygame.sprite.Group(), 
            'river_group': pygame.sprite.Group(),
            'tree_group': pygame.sprite.Group()
        }
        # 解析关卡文件
        self.__parseLevelFile()
    '''根据按键状态选择移动方向；最近按下的方向优先'''
    @staticmethod
    def _held_direction(keys, key_directions, preferred=None):
        for key, direction in key_directions.items():
            if direction == preferred and keys[key]:
                return direction
        for key, direction in key_directions.items():
            if keys[key]:
                return direction
        return None
    '''开始游戏'''
    def start(self, screen):
        screen, resource_loader = pygame.display.set_mode((self.width+self.panel_width, self.height)), self.resource_loader
        # 背景图片
        background_img = resource_loader.images['others']['background']
        # 定义精灵组
        player_tanks_group = pygame.sprite.Group()
        enemy_tanks_group = pygame.sprite.Group()
        player_bullets_group = pygame.sprite.Group()
        enemy_bullets_group = pygame.sprite.Group()
        foods_group = pygame.sprite.Group()
        # 定义敌方坦克生成事件
        generate_enemies_event = pygame.constants.USEREVENT
        pygame.time.set_timer(generate_enemies_event, 20000)
        # 我方大本营
        home = Home(position=self.home_position, images=resource_loader.images['home'])
        # 我方坦克
        tank_player1 = PlayerTank(
            name='player1', position=self.player_tank_positions[0], player_tank_images=resource_loader.images['player'], 
            border_len=self.border_len, screensize=[self.width, self.height], bullet_images=resource_loader.images['bullet'], 
            protected_mask=resource_loader.images['others']['protect'], boom_image=resource_loader.images['others']['boom_static']
        )
        player_tanks_group.add(tank_player1)
        if self.is_dual_mode:
            tank_player2 = PlayerTank(
                name='player2', position=self.player_tank_positions[1], player_tank_images=resource_loader.images['player'], 
                border_len=self.border_len, screensize=[self.width, self.height], bullet_images=resource_loader.images['bullet'], 
                protected_mask=resource_loader.images['others']['protect'], boom_image=resource_loader.images['others']['boom_static']
            )
            player_tanks_group.add(tank_player2)
        # 敌方坦克
        for position in self.enemy_tank_positions:
            enemy_tanks_group.add(EnemyTank(
                enemy_tank_images=resource_loader.images['enemy'], appear_image=resource_loader.images['others']['appear'], position=position, 
                border_len=self.border_len, screensize=[self.width, self.height], bullet_images=resource_loader.images['bullet'], 
                food_images=resource_loader.images['food'], boom_image=resource_loader.images['others']['boom_static']
            ))
        # 游戏开始音乐
        self.sounds['start'].play()
        clock = pygame.time.Clock()
        self.effects = EffectManager()
        # 该关卡通过与否的flags
        is_win = False
        is_running = True
        is_paused = False
        # 记录按下瞬间的输入请求，避免短按刚好落在两帧之间而丢失。
        move_keys_p1 = {pygame.K_w: 'up', pygame.K_s: 'down', pygame.K_a: 'left', pygame.K_d: 'right'}
        move_keys_p2 = {pygame.K_UP: 'up', pygame.K_DOWN: 'down', pygame.K_LEFT: 'left', pygame.K_RIGHT: 'right'}
        shoot_keys_p2 = (pygame.K_KP0, pygame.K_RSHIFT)
        move_request_p1 = move_request_p2 = None
        preferred_p1 = preferred_p2 = None
        # 射击请求保留 8 帧，冷却即将结束时按下也能及时响应。
        shoot_request_p1 = shoot_request_p2 = 0
        # 第一名玩家使用手柄 0，第二名玩家使用手柄 1；键盘始终可用。
        gamepads = [GamepadController(0), GamepadController(1)]
        return_to_menu = False
        pause_button_rect = pygame.Rect(self.width + 7, 477, self.panel_width - 14, 34)
        resume_button_rect = pygame.Rect(90, 330, 190, 46)
        menu_button_rect = pygame.Rect(300, 330, 240, 46)
        # 游戏主循环
        while is_running:
            # 用户事件捕捉
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    QuitGame()
                elif event.type == pygame.KEYDOWN:
                    # --暂停切换
                    if event.key in (pygame.K_p, pygame.K_PAUSE):
                        is_paused = not is_paused
                    elif is_paused and event.key in (pygame.K_m, pygame.K_ESCAPE):
                        return_to_menu = True
                    # --记录按下的方向和射击请求
                    elif event.key in move_keys_p1:
                        move_request_p1 = preferred_p1 = move_keys_p1[event.key]
                    elif event.key in move_keys_p2:
                        move_request_p2 = preferred_p2 = move_keys_p2[event.key]
                    elif event.key == pygame.K_SPACE:
                        shoot_request_p1 = 8
                    elif event.key in shoot_keys_p2:
                        shoot_request_p2 = 8
                elif event.type == pygame.KEYUP:
                    if preferred_p1 == move_keys_p1.get(event.key):
                        preferred_p1 = None
                    if preferred_p2 == move_keys_p2.get(event.key):
                        preferred_p2 = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if is_paused:
                        if menu_button_rect.collidepoint(event.pos):
                            return_to_menu = True
                        elif resume_button_rect.collidepoint(event.pos):
                            is_paused = False
                    elif pause_button_rect.collidepoint(event.pos):
                        is_paused = True
                elif event.type == pygame.JOYBUTTONDOWN:
                    for index, pad in enumerate(gamepads):
                        if not pad.matches_event(event):
                            continue
                        if pad.is_resume_button(event.button):
                            is_paused = not is_paused
                        elif pad.is_menu_button(event.button):
                            if is_paused:
                                return_to_menu = True
                            else:
                                is_paused = True
                        elif pad.is_shoot_button(event.button):
                            if index == 0:
                                shoot_request_p1 = 8
                            elif self.is_dual_mode:
                                shoot_request_p2 = 8
                # --敌方坦克生成（暂停期间忽略定时生成）
                elif event.type == generate_enemies_event and not is_paused:
                    if self.max_enemy_num > len(enemy_tanks_group):
                        for position in self.enemy_tank_positions:
                            if len(enemy_tanks_group) == self.total_enemy_num:
                                break
                            enemy_tank = EnemyTank(
                                enemy_tank_images=resource_loader.images['enemy'], appear_image=resource_loader.images['others']['appear'], position=position, 
                                border_len=self.border_len, screensize=[self.width, self.height], bullet_images=resource_loader.images['bullet'], 
                                food_images=resource_loader.images['food'], boom_image=resource_loader.images['others']['boom_static']
                            )
                            if (not pygame.sprite.spritecollide(enemy_tank, enemy_tanks_group, False, None)) and (not pygame.sprite.spritecollide(enemy_tank, player_tanks_group, False, None)):
                                enemy_tanks_group.add(enemy_tank)
            # 暂停时只保留画面和提示，不推进任何游戏逻辑
            if is_paused:
                if return_to_menu:
                    break
                # 暂停时清掉一次性请求，防止恢复瞬间补执行旧操作。
                move_request_p1 = move_request_p2 = None
                shoot_request_p1 = shoot_request_p2 = 0
                self.__showPauseOverlay(screen)
                pygame.display.flip()
                clock.tick(self.cfg.FPS)
                continue
            screen.fill((0, 0, 0))
            screen.blit(background_img, (0, 0))
            # --用户按键
            key_pressed = pygame.key.get_pressed()
            # 玩家一, WSAD移动, 空格键射击
            if tank_player1.num_lifes >= 0:
                pad_direction = gamepads[0].get_direction()
                direction_p1 = move_request_p1 or self._held_direction(key_pressed, move_keys_p1, preferred_p1) or pad_direction
                if direction_p1:
                    player_tanks_group.remove(tank_player1)
                    tank_player1.move(direction_p1, self.scene_elems, player_tanks_group, enemy_tanks_group, home)
                    player_tanks_group.add(tank_player1)
                if shoot_request_p1 > 0 or key_pressed[pygame.K_SPACE] or gamepads[0].is_shooting():
                    bullet = tank_player1.shoot()
                    if bullet:
                        shoot_request_p1 = 0
                        self.shots += 1
                        self.sounds['fire'].play() if tank_player1.tanklevel < 2 else self.sounds['Gunfire'].play()
                        player_bullets_group.add(bullet)
                        self.effects.burst(bullet.rect.center, 'spark', count=5, power=1.7, life=10)
                    elif shoot_request_p1 > 0:
                        shoot_request_p1 -= 1
            # 玩家二, ↑↓←→移动, 小键盘0键射击
            if self.is_dual_mode and (tank_player2.num_lifes >= 0):
                pad_direction_p2 = gamepads[1].get_direction()
                direction_p2 = move_request_p2 or self._held_direction(key_pressed, move_keys_p2, preferred_p2) or pad_direction_p2
                if direction_p2:
                    player_tanks_group.remove(tank_player2)
                    tank_player2.move(direction_p2, self.scene_elems, player_tanks_group, enemy_tanks_group, home)
                    player_tanks_group.add(tank_player2)
                if shoot_request_p2 > 0 or key_pressed[pygame.K_KP0] or key_pressed[pygame.K_RSHIFT] or gamepads[1].is_shooting():
                    bullet = tank_player2.shoot()
                    if bullet:
                        shoot_request_p2 = 0
                        self.shots += 1
                        player_bullets_group.add(bullet)
                        self.sounds['fire'].play() if tank_player2.tanklevel < 2 else self.sounds['Gunfire'].play()
                        self.effects.burst(bullet.rect.center, 'spark', count=5, power=1.7, life=10)
                    elif shoot_request_p2 > 0:
                        shoot_request_p2 -= 1
            # 一次性按键请求只在本帧生效；继续按住则由 key_pressed 持续触发。
            move_request_p1 = move_request_p2 = None
            # 碰撞检测
            # --子弹和砖墙
            for bullet, walls in pygame.sprite.groupcollide(player_bullets_group, self.scene_elems.get('brick_group'), True, True).items():
                self.effects.burst(bullet.rect.center, 'fire', count=6, power=2.2, life=16)
            for bullet, walls in pygame.sprite.groupcollide(enemy_bullets_group, self.scene_elems.get('brick_group'), True, True).items():
                self.effects.burst(bullet.rect.center, 'enemy_trail', count=5, power=2.0, life=14)
            # --子弹和铁墙
            for bullet in player_bullets_group:
                if pygame.sprite.spritecollide(bullet, self.scene_elems.get('iron_group'), bullet.is_stronger, None):
                    self.effects.burst(bullet.rect.center, 'white', count=5, power=1.8, life=12)
                    player_bullets_group.remove(bullet)
            for bullet, walls in pygame.sprite.groupcollide(enemy_bullets_group, self.scene_elems.get('iron_group'), True, False).items():
                self.effects.burst(bullet.rect.center, 'enemy_trail', count=4, power=1.6, life=10)
            # --子弹撞子弹
            pygame.sprite.groupcollide(player_bullets_group, enemy_bullets_group, True, True)
            # --我方子弹撞敌方坦克
            for tank in enemy_tanks_group:
                if pygame.sprite.spritecollide(tank, player_bullets_group, True, None):
                    if tank.food:
                        foods_group.add(tank.food)
                        tank.food = None
                    if tank.decreaseTankLevel():
                        self.sounds['bang'].play()
                        self.total_enemy_num -= 1
                        self.reward_enemy(tank)
            # --敌方子弹撞我方坦克
            for tank in player_tanks_group:
                if pygame.sprite.spritecollide(tank, enemy_bullets_group, True, None):
                    if tank.is_protected:
                        self.sounds['blast'].play()
                        self.effects.burst(tank.rect.center, 'cyan', count=7, power=2.3, life=14)
                    else:
                        if tank.decreaseTankLevel():
                            self.sounds['bang'].play()
                            self.effects.burst(tank.rect.center, 'fire', count=14, power=3.0, life=22)
                            self.effects.shake(3, 7)
                        else:
                            self.effects.burst(tank.rect.center, 'cyan', count=6, power=2.2, life=14)
                        if tank.num_lifes < 0:
                            player_tanks_group.remove(tank)
            # --我方子弹撞我方大本营
            if pygame.sprite.spritecollide(home, player_bullets_group, True, None):
                is_win = False
                is_running = False
                home.setDead()
            # --敌方子弹撞我方大本营
            if pygame.sprite.spritecollide(home, enemy_bullets_group, True, None):
                is_win = False
                is_running = False
                home.setDead()
            # --我方坦克在植物里
            if pygame.sprite.groupcollide(player_tanks_group, self.scene_elems.get('tree_group'), False, False):
                self.sounds['hit'].play()
            # --我方坦克吃到食物
            for player_tank in player_tanks_group:
                for food in foods_group:
                    if pygame.sprite.collide_rect(player_tank, food):
                        if food.name == 'boom':
                            self.sounds['add'].play()
                            alive_enemies = [enemy for enemy in enemy_tanks_group if not enemy.booming_flag]
                            for enemy in alive_enemies:
                                self.sounds['bang'].play()
                                self.reward_enemy(enemy)
                            self.total_enemy_num -= len(alive_enemies)
                            enemy_tanks_group = pygame.sprite.Group()
                        elif food.name == 'clock':
                            self.sounds['add'].play()
                            for enemy_tank in enemy_tanks_group:
                                enemy_tank.setStill()
                        elif food.name == 'gun':
                            self.sounds['add'].play()
                            player_tank.improveTankLevel()
                        elif food.name == 'iron':
                            self.sounds['add'].play()
                            self.__pretectHome()
                        elif food.name == 'protect':
                            self.sounds['add'].play()
                            player_tank.setProtected()
                        elif food.name == 'star':
                            self.sounds['add'].play()
                            player_tank.improveTankLevel()
                            player_tank.improveTankLevel()
                        elif food.name == 'tank':
                            self.sounds['add'].play()
                            player_tank.addLife()
                        foods_group.remove(food)
            # 画场景地图
            for key, value in self.scene_elems.items():
                if key in ['ice_group', 'river_group']:
                    value.draw(screen)
            # 更新并画我方子弹
            for bullet in player_bullets_group:
                self.effects.trail(bullet.rect.center, bullet.direction, 'trail')
                if bullet.move():
                    player_bullets_group.remove(bullet)
            player_bullets_group.draw(screen)
            # 更新并画敌方子弹
            for bullet in enemy_bullets_group:
                self.effects.trail(bullet.rect.center, bullet.direction, 'enemy_trail')
                if bullet.move():
                    enemy_bullets_group.remove(bullet)
            enemy_bullets_group.draw(screen)
            # 更新并画我方坦克
            for tank in player_tanks_group:
                tank.update()
                tank.draw(screen)
            # 更新并画敌方坦克
            for tank in enemy_tanks_group:
                enemy_tanks_group.remove(tank)
                data_return = tank.update(self.scene_elems, player_tanks_group, enemy_tanks_group, home)
                enemy_tanks_group.add(tank)
                if data_return.get('bullet'):
                    enemy_bullets_group.add(data_return.get('bullet'))
                if data_return.get('boomed'):
                    enemy_tanks_group.remove(tank)
            enemy_tanks_group.draw(screen)
            # 画场景地图
            for key, value in self.scene_elems.items():
                if key not in ['ice_group', 'river_group']:
                    value.draw(screen)
            # 画大本营
            home.draw(screen)
            # 更新并显示食物
            for food in foods_group:
                if food.update():
                    foods_group.remove(food)
            foods_group.draw(screen)
            shake_offset = self.effects.update()
            self.effects.draw(screen)
            self.__showGamePanel(screen, tank_player1, tank_player2) if self.is_dual_mode else self.__showGamePanel(screen, tank_player1)
            # 我方坦克都挂了
            if len(player_tanks_group) == 0:
                is_win = False
                is_running = False
            # 敌方坦克都挂了
            if self.total_enemy_num <= 0:
                is_win = True
                is_running = False
            if shake_offset != (0, 0):
                frame = screen.copy()
                screen.fill((0, 0, 0))
                screen.blit(frame, shake_offset)
            pygame.display.flip()
            clock.tick(self.cfg.FPS)
        screen = pygame.display.set_mode((self.width, self.height))
        if return_to_menu:
            raise ReturnToMenu()
        clear_bonus = 0
        if is_win:
            remaining_lives = sum(max(0, tank.num_lifes) for tank in player_tanks_group)
            clear_bonus = self.gamelevel * 300 + remaining_lives * 100
            self.score += clear_bonus
        return LevelResult(
            level=self.gamelevel, won=is_win, score=self.score,
            kills=self.kills, shots=self.shots, clear_bonus=clear_bonus,
        )
    '''击毁一辆敌方坦克后计分'''
    def reward_enemy(self, tank):
        points = enemy_points(tank)
        self.score += points
        self.kills += 1
        if hasattr(tank, 'rect'):
            self.effects.burst(tank.rect.center, 'fire', count=20, power=3.8, life=28)
            self.effects.score(tank.rect.center, f'+{points}', 'spark')
            self.effects.shake(3, 7)
    '''暂停遮罩'''
    def __showPauseOverlay(self, screen):
        panel = pygame.Rect(0, 0, 520, 245)
        panel.center = (self.width // 2, self.height // 2)
        pygame.draw.rect(screen, (8, 25, 35), panel, border_radius=12)
        pygame.draw.rect(screen, (255, 215, 80), panel, width=2, border_radius=12)
        title = self.resource_loader.fonts['pause'].render('PAUSED', True, (255, 215, 80))
        small = self.resource_loader.fonts['gaming']
        screen.blit(title, title.get_rect(center=(self.width // 2, self.height // 2 - 72)))
        hint = small.render('P / START : Resume     M / ESC / BACK : Menu', True, (158, 218, 214))
        screen.blit(hint, hint.get_rect(center=(self.width // 2, self.height // 2 - 30)))
        resume = pygame.Rect(90, 330, 190, 46)
        menu = pygame.Rect(300, 330, 240, 46)
        pygame.draw.rect(screen, (20, 158, 154), resume, border_radius=8)
        pygame.draw.rect(screen, (20, 89, 105), menu, border_radius=8)
        screen.blit(small.render('RESUME', True, (255, 255, 255)), small.render('RESUME', True, (255,255,255)).get_rect(center=resume.center))
        screen.blit(small.render('RETURN TO MENU', True, (255, 255, 255)), small.render('RETURN TO MENU', True, (255,255,255)).get_rect(center=menu.center))
    '''显示游戏面板'''
    def __showLegacyPanel(self, screen, tank_player1, tank_player2=None):
        color_white = (255, 255, 255)
        # 玩家一操作提示
        player1_operate_tip = self.font.render('Operate-P1:', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        player1_operate_tip = self.font.render('K_w: Up', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height*2/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        player1_operate_tip = self.font.render('K_s: Down', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height*3/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        player1_operate_tip = self.font.render('K_a: Left', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height*4/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        player1_operate_tip = self.font.render('K_d: Right', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height*5/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        player1_operate_tip = self.font.render('K_SPACE: Shoot', True, color_white)
        player1_operate_tip_rect = player1_operate_tip.get_rect()
        player1_operate_tip_rect.left, player1_operate_tip_rect.top = self.width+5, self.height*6/30
        screen.blit(player1_operate_tip, player1_operate_tip_rect)
        # 玩家二操作提示
        player2_operate_tip = self.font.render('Operate-P2:', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*8/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        player2_operate_tip = self.font.render('K_UP: Up', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*9/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        player2_operate_tip = self.font.render('K_DOWN: Down', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*10/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        player2_operate_tip = self.font.render('K_LEFT: Left', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*11/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        player2_operate_tip = self.font.render('K_RIGHT: Right', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*12/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        player2_operate_tip = self.font.render('K_KP0: Shoot', True, color_white)
        player2_operate_tip_rect = player2_operate_tip.get_rect()
        player2_operate_tip_rect.left, player2_operate_tip_rect.top = self.width+5, self.height*13/30
        screen.blit(player2_operate_tip, player2_operate_tip_rect)
        # 玩家一状态提示
        player1_state_tip = self.font.render('State-P1:', True, color_white)
        player1_state_tip_rect = player1_state_tip.get_rect()
        player1_state_tip_rect.left, player1_state_tip_rect.top = self.width+5, self.height*15/30
        screen.blit(player1_state_tip, player1_state_tip_rect)
        player1_state_tip = self.font.render('Life: %s' % tank_player1.num_lifes, True, color_white)
        player1_state_tip_rect = player1_state_tip.get_rect()
        player1_state_tip_rect.left, player1_state_tip_rect.top = self.width+5, self.height*16/30
        screen.blit(player1_state_tip, player1_state_tip_rect)
        player1_state_tip = self.font.render('TLevel: %s' % tank_player1.tanklevel, True, color_white)
        player1_state_tip_rect = player1_state_tip.get_rect()
        player1_state_tip_rect.left, player1_state_tip_rect.top = self.width+5, self.height*17/30
        screen.blit(player1_state_tip, player1_state_tip_rect)
        # 玩家二状态提示
        player2_state_tip = self.font.render('State-P2:', True, color_white)
        player2_state_tip_rect = player2_state_tip.get_rect()
        player2_state_tip_rect.left, player2_state_tip_rect.top = self.width+5, self.height*19/30
        screen.blit(player2_state_tip, player2_state_tip_rect)
        player2_state_tip = self.font.render('Life: %s' % tank_player2.num_lifes, True, color_white) if tank_player2 else self.font.render('Life: None', True, color_white)
        player2_state_tip_rect = player2_state_tip.get_rect()
        player2_state_tip_rect.left, player2_state_tip_rect.top = self.width+5, self.height*20/30
        screen.blit(player2_state_tip, player2_state_tip_rect)
        player2_state_tip = self.font.render('TLevel: %s' % tank_player2.tanklevel, True, color_white) if tank_player2 else self.font.render('TLevel: None', True, color_white)
        player2_state_tip_rect = player2_state_tip.get_rect()
        player2_state_tip_rect.left, player2_state_tip_rect.top = self.width+5, self.height*21/30
        screen.blit(player2_state_tip, player2_state_tip_rect)
        # 当前关卡
        game_level_tip = self.font.render('Game Level: %s' % self.gamelevel, True, color_white)
        game_level_tip_rect = game_level_tip.get_rect()
        game_level_tip_rect.left, game_level_tip_rect.top = self.width+5, self.height*23/30
        screen.blit(game_level_tip, game_level_tip_rect)
        # 剩余敌人数量
        remaining_enemy_tip = self.font.render('Remain Enemy: %s' % self.total_enemy_num, True, color_white)
        remaining_enemy_tip_rect = remaining_enemy_tip.get_rect()
        remaining_enemy_tip_rect.left, remaining_enemy_tip_rect.top = self.width+5, self.height*24/30
        screen.blit(remaining_enemy_tip, remaining_enemy_tip_rect)
        # 计分与操作提示
        for index, text in enumerate((f'Score: {self.score}', f'Kills: {self.kills}', 'P: Pause')):
            tip = self.font.render(text, True, (255, 215, 80) if index == 0 else color_white)
            tip_rect = tip.get_rect()
            tip_rect.left, tip_rect.top = self.width + 5, self.height * (26 + index) / 30
            screen.blit(tip, tip_rect)
    '''新版战术 HUD'''
    def __showGamePanel(self, screen, tank_player1, tank_player2=None):
        x = self.width
        panel = pygame.Rect(x, 0, self.panel_width, self.height)
        screen.fill((6, 20, 29), panel)
        pygame.draw.line(screen, (20, 158, 154), (x, 0), (x, self.height), 2)
        pygame.draw.rect(screen, (13, 45, 59), (x + 1, 0, self.panel_width - 1, 52))
        header = self.font.render('TACTICAL HUD', True, (242, 193, 78))
        screen.blit(header, (x + 10, 14))
        pygame.draw.line(screen, (48, 91, 108), (x + 9, 52), (x + self.panel_width - 9, 52), 1)

        def label(text, y, color=(217, 232, 239), left=x + 10):
            screen.blit(self.font.render(text, True, color), (left, y))

        def player_card(title, tank, y, accent):
            pygame.draw.rect(screen, (10, 34, 46), (x + 7, y, self.panel_width - 14, 58), border_radius=6)
            pygame.draw.rect(screen, accent, (x + 7, y, 4, 58), border_radius=2)
            label(title, y + 5, accent, x + 18)
            if tank is not None:
                label(f'LIFE {tank.num_lifes}   LV {tank.tanklevel}', y + 30, (231, 240, 244), x + 18)
            else:
                label('2P / PAD 1 READY', y + 30, (112, 139, 151), x + 18)

        player_card('PLAYER 1', tank_player1, 62, (72, 214, 209))
        player_card('PLAYER 2', tank_player2 if self.is_dual_mode else None, 128, (242, 193, 78))

        label('BATTLE STATUS', 202, (126, 164, 179))
        pygame.draw.rect(screen, (10, 34, 46), (x + 7, 228, self.panel_width - 14, 120), border_radius=6)
        label(f'LEVEL   {self.gamelevel}', 236)
        label(f'ENEMY   {self.total_enemy_num}', 260)
        label(f'SCORE   {self.score}', 286, (242, 193, 78))
        label(f'KILLS   {self.kills}', 316)
        pygame.draw.line(screen, (48, 91, 108), (x + 9, 358), (x + self.panel_width - 9, 358), 1)

        label('CONTROLS', 370, (126, 164, 179))
        label('P1  WASD + SPACE', 398)
        label('P2  ARROWS / PAD 2', 424, (217, 232, 239) if self.is_dual_mode else (100, 124, 135))
        label('PAD  STICK + A', 456, (72, 214, 209))
        pause_rect = pygame.Rect(x + 7, 477, self.panel_width - 14, 34)
        pygame.draw.rect(screen, (16, 107, 116), pause_rect, border_radius=7)
        pause_text = self.font.render('PAUSE  [P]', True, (255, 255, 255))
        screen.blit(pause_text, pause_text.get_rect(center=pause_rect.center))
        pygame.draw.line(screen, (48, 91, 108), (x + 9, 526), (x + self.panel_width - 9, 526), 1)
        label('TIP', 540, (242, 193, 78))
        label('Hold fire for auto', 566, (173, 196, 206))
        label('Latest aim wins', 590, (173, 196, 206))

    '''保护大本营'''
    def __pretectHome(self):
        for x, y in self.home_around_positions:
            self.scene_elems['iron_group'].add(Iron((x, y), self.resource_loader.images['scene']['iron']))
    '''解析关卡文件'''
    def __parseLevelFile(self):
        with open(self.levelfilepath, encoding='utf-8', errors='ignore') as stream:
            lines = stream.readlines()
        num_row = -1
        for line in lines:
            line = line.strip('\n')
            # 注释
            if line.startswith('#') or (not line):
                continue
            # 敌方坦克总数量
            elif line.startswith('%TOTALENEMYNUM'):
                self.total_enemy_num = int(line.split(':')[-1])
            # 场上敌方坦克最大数量
            elif line.startswith('%MAXENEMYNUM'):
                self.max_enemy_num = int(line.split(':')[-1])
            # 大本营位置
            elif line.startswith('%HOMEPOS'):
                self.home_position = line.split(':')[-1]
                self.home_position = [int(self.home_position.split(',')[0]), int(self.home_position.split(',')[1])]
                self.home_position = (self.border_len+self.home_position[0]*self.grid_size, self.border_len+self.home_position[1]*self.grid_size)
            # 大本营周围位置
            elif line.startswith('%HOMEAROUNDPOS'):
                self.home_around_positions = line.split(':')[-1]
                self.home_around_positions = [[int(pos.split(',')[0]), int(pos.split(',')[1])] for pos in self.home_around_positions.split(' ')]
                self.home_around_positions = [(self.border_len+pos[0]*self.grid_size, self.border_len+pos[1]*self.grid_size) for pos in self.home_around_positions]
            # 我方坦克初始位置
            elif line.startswith('%PLAYERTANKPOS'):
                self.player_tank_positions = line.split(':')[-1]
                self.player_tank_positions = [[int(pos.split(',')[0]), int(pos.split(',')[1])] for pos in self.player_tank_positions.split(' ')]
                self.player_tank_positions = [(self.border_len+pos[0]*self.grid_size, self.border_len+pos[1]*self.grid_size) for pos in self.player_tank_positions]
            # 敌方坦克初始位置
            elif line.startswith('%ENEMYTANKPOS'):
                self.enemy_tank_positions = line.split(':')[-1]
                self.enemy_tank_positions = [[int(pos.split(',')[0]), int(pos.split(',')[1])] for pos in self.enemy_tank_positions.split(' ')]
                self.enemy_tank_positions = [(self.border_len+pos[0]*self.grid_size, self.border_len+pos[1]*self.grid_size) for pos in self.enemy_tank_positions]
            # 地图元素
            else:
                num_row += 1
                for num_col, elem in enumerate(line.split(' ')):
                    position = self.border_len+num_col*self.grid_size, self.border_len+num_row*self.grid_size
                    if elem == 'B':
                        self.scene_elems['brick_group'].add(Brick(position, self.resource_loader.images['scene']['brick']))
                    elif elem == 'I':
                        self.scene_elems['iron_group'].add(Iron(position, self.resource_loader.images['scene']['iron']))
                    elif elem == 'R':
                        self.scene_elems['river_group'].add(River(position, random.choice([self.resource_loader.images['scene']['river1'], self.resource_loader.images['scene']['river2']])))
                    elif elem == 'C':
                        self.scene_elems['ice_group'].add(Ice(position, self.resource_loader.images['scene']['ice']))
                    elif elem == 'T':
                        self.scene_elems['tree_group'].add(Tree(position, self.resource_loader.images['scene']['tree']))
