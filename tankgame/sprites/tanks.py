'''
Function:
    坦克类
Author:
    Charles
微信公众号:
    Charles的皮卡丘
'''
import pygame
import random
import heapq
from .foods import Foods
from .bullet import Bullet


'''玩家坦克类'''
class PlayerTank(pygame.sprite.Sprite):
    def __init__(self, name, player_tank_images, position, border_len, screensize, direction='up', bullet_images=None, protected_mask=None, boom_image=None, **kwargs):
        pygame.sprite.Sprite.__init__(self)
        # 玩家1/玩家2
        self.name = name
        # 坦克图片路径
        self.player_tank_images = player_tank_images.get(name)
        # 地图边缘宽度
        self.border_len = border_len
        # 屏幕大小
        self.screensize = screensize
        # 初始坦克方向
        self.init_direction = direction
        # 初始位置
        self.init_position = position
        # 子弹图片
        self.bullet_images = bullet_images
        # 保护罩图片路径
        self.protected_mask = protected_mask
        self.protected_mask_flash_time = 25
        self.protected_mask_flash_count = 0
        self.protected_mask_pointer = False
        # 坦克爆炸图
        self.boom_image = boom_image
        self.boom_last_time = 5
        self.booming_flag = False
        self.boom_count = 0
        # 坦克生命数量
        self.num_lifes = 3
        # 重置
        self.reset()
    '''移动'''
    def move(self, direction, scene_elems, player_tanks_group, enemy_tanks_group, home):
        # 爆炸时无法移动
        if self.booming_flag:
            return
        # 方向不一致先改变方向
        if self.direction != direction:
            self.setDirection(direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
        # 移动(使用缓冲)
        self.move_cache_count += 1
        if self.move_cache_count < self.move_cache_time:
            return
        self.move_cache_count = 0
        if self.direction == 'up':
            speed = (0, -self.speed)
        elif self.direction == 'down':
            speed = (0, self.speed)
        elif self.direction == 'left':
            speed = (-self.speed, 0)
        elif self.direction == 'right':
            speed = (self.speed, 0)
        rect_ori = self.rect
        self.rect = self.rect.move(speed)
        # --碰到场景元素
        for key, value in scene_elems.items():
            if key in ['brick_group', 'iron_group', 'river_group']:
                if pygame.sprite.spritecollide(self, value, False, None):
                    self.rect = rect_ori
            elif key in ['ice_group']:
                if pygame.sprite.spritecollide(self, value, False, None):
                    self.rect = self.rect.move(speed)
        # --碰到其他玩家坦克
        if pygame.sprite.spritecollide(self, player_tanks_group, False, None):
            self.rect = rect_ori
        # --碰到敌方坦克
        if pygame.sprite.spritecollide(self, enemy_tanks_group, False, None):
            self.rect = rect_ori
        # --碰到玩家大本营
        if pygame.sprite.collide_rect(self, home):
            self.rect = rect_ori
        # --碰到边界
        if self.rect.left < self.border_len:
            self.rect.left = self.border_len
        elif self.rect.right > self.screensize[0]-self.border_len:
            self.rect.right = self.screensize[0] - self.border_len
        elif self.rect.top < self.border_len:
            self.rect.top = self.border_len
        elif self.rect.bottom > self.screensize[1]-self.border_len:
            self.rect.bottom = self.screensize[1] - self.border_len
        # 为了坦克轮动特效切换图片
        self.switch_count += 1
        if self.switch_count > self.switch_time:
            self.switch_count = 0
            self.switch_pointer = not self.switch_pointer
            self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
    '''更新'''
    def update(self):
        # 坦克子弹冷却更新
        if self.is_bullet_cooling:
            self.bullet_cooling_count += 1
            if self.bullet_cooling_count >= self.bullet_cooling_time:
                self.bullet_cooling_count = 0
                self.is_bullet_cooling = False
        # 无敌状态更新
        if self.is_protected:
            self.protected_count += 1
            if self.protected_count > self.protected_time:
                self.is_protected = False
                self.protected_count = 0
        # 爆炸状态更新
        if self.booming_flag:
            self.image = self.boom_image
            self.boom_count += 1
            if self.boom_count > self.boom_last_time:
                self.boom_count = 0
                self.booming_flag = False
                self.reset()
    '''设置坦克方向'''
    def setDirection(self, direction):
        self.direction = direction
        if self.direction == 'up':
            self.tank_direction_image = self.tank_image.subsurface((0, 0), (96, 48))
        elif self.direction == 'down':
            self.tank_direction_image = self.tank_image.subsurface((0, 48), (96, 48))
        elif self.direction == 'left':
            self.tank_direction_image = self.tank_image.subsurface((0, 96), (96, 48))
        elif self.direction == 'right':
            self.tank_direction_image = self.tank_image.subsurface((0, 144), (96, 48))
    '''射击'''
    def shoot(self):
        # 爆炸时无法射击
        if self.booming_flag:
            return False
        # 子弹不在冷却状态时
        if not self.is_bullet_cooling:
            self.is_bullet_cooling = True
            shot_direction = getattr(self, 'aim_direction', None) or self.direction
            if self.tanklevel == 0:
                is_stronger = False
                speed = 8
            elif self.tanklevel == 1:
                is_stronger = False
                speed = 10
            elif self.tanklevel >= 2:
                is_stronger = True
                speed = 10
            if shot_direction == 'up':
                position = (self.rect.centerx, self.rect.top-1)
            elif shot_direction == 'down':
                position = (self.rect.centerx, self.rect.bottom+1)
            elif shot_direction == 'left':
                position = (self.rect.left-1, self.rect.centery)
            elif shot_direction == 'right':
                position = (self.rect.right+1, self.rect.centery)
            return Bullet(bullet_images=self.bullet_images, screensize=self.screensize, direction=shot_direction, position=position, border_len=self.border_len, is_stronger=is_stronger, speed=speed)
        return False
    '''提高坦克等级'''
    def improveTankLevel(self):
        if self.booming_flag:
            return False
        self.tanklevel = min(self.tanklevel+1, len(self.player_tank_images)-1)
        self.tank_image = self.player_tank_images[self.tanklevel].convert_alpha()
        self.setDirection(self.direction)
        self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
        return True
    '''降低坦克等级'''
    def decreaseTankLevel(self):
        if self.booming_flag:
            return False
        self.tanklevel -= 1
        if self.tanklevel < 0:
            self.num_lifes -= 1
            self.booming_flag = True
        else:
            self.tank_image = self.player_tank_images[self.tanklevel].convert_alpha()
            self.setDirection(self.direction)
            self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
        return True if self.tanklevel < 0 else False
    '''增加生命值'''
    def addLife(self):
        self.num_lifes += 1
    '''设置为无敌状态'''
    def setProtected(self):
        self.is_protected = True
    '''画我方坦克'''
    def draw(self, screen):
        screen.blit(self.image, self.rect)
        if self.is_protected:
            self.protected_mask_flash_count += 1
            if self.protected_mask_flash_count > self.protected_mask_flash_time:
                self.protected_mask_pointer = not self.protected_mask_pointer
                self.protected_mask_flash_count = 0
            screen.blit(self.protected_mask.subsurface((48*self.protected_mask_pointer, 0), (48, 48)), self.rect)
    '''重置坦克, 重生的时候用'''
    def reset(self):
        # 坦克方向
        self.direction = self.init_direction
        # 玩家坦克每帧移动一小步，起步和转向更及时。
        self.move_cache_time = 1
        self.move_cache_count = 0
        # 是否无敌状态
        self.is_protected = False
        self.protected_time = 1500
        self.protected_count = 0
        # 坦克移动速度：每帧 3 像素，约 180 像素/秒
        self.speed = 3
        # 子弹冷却时间
        self.bullet_cooling_time = 30
        self.bullet_cooling_count = 0
        self.is_bullet_cooling = False
        # 坦克等级
        self.tanklevel = 0
        # 坦克轮子转动效果
        self.switch_count = 0
        self.switch_time = 1
        self.switch_pointer = False
        # 坦克图片
        self.tank_image = self.player_tank_images[self.tanklevel].convert_alpha()
        self.setDirection(self.direction)
        self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
        self.rect = self.image.get_rect()
        self.rect.left, self.rect.top = self.init_position


'''敌方坦克类'''
class EnemyTank(pygame.sprite.Sprite):
    def __init__(self, enemy_tank_images, appear_image, position, border_len, screensize, bullet_images=None, food_images=None, boom_image=None, **kwargs):
        pygame.sprite.Sprite.__init__(self)
        self.bullet_images = bullet_images
        self.border_len = border_len
        self.screensize = screensize
        # 坦克出场特效
        appear_image = appear_image.convert_alpha()
        self.appear_images = [appear_image.subsurface((0, 0), (48, 48)), appear_image.subsurface((48, 0), (48, 48)), appear_image.subsurface((96, 0), (48, 48))]
        # 坦克类型
        self.tanktype = random.choice(list(enemy_tank_images.keys()))
        self.enemy_tank_images = enemy_tank_images.get(self.tanktype)
        # 坦克等级
        self.tanklevel = random.randint(0, len(self.enemy_tank_images)-2)
        self.food = None
        if (random.random() >= 0.6) and (self.tanklevel == len(self.enemy_tank_images)-2):
            self.tanklevel += 1
            self.food = Foods(food_images=food_images, screensize=self.screensize)
        # 坦克轮子转动效果
        self.switch_count = 0
        self.switch_time = 1
        self.switch_pointer = False
        # 移动缓冲
        self.move_cache_time = 4
        self.move_cache_count = 0
        # 坦克图片路径
        self.tank_image = self.enemy_tank_images[self.tanklevel].convert_alpha()
        self.direction = random.choice(['up', 'down', 'left', 'right'])
        self.setDirection(self.direction)
        self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
        self.rect = self.image.get_rect()
        self.rect.left, self.rect.top = position
        self.image = self.appear_images[0]
        # 坦克爆炸图
        self.boom_image = boom_image
        self.boom_last_time = 5
        self.boom_count = 0
        self.booming_flag = False
        # 子弹冷却时间
        self.bullet_cooling_time = 120 - self.tanklevel * 10
        self.bullet_cooling_count = 0
        self.is_bullet_cooling = False
        # 用于给刚生成的坦克播放出生特效
        self.is_borning = True
        self.borning_left_time = 90
        # 坦克是否可以行动(玩家坦克捡到食物clock可以触发为True)
        self.is_keep_still = False
        self.keep_still_time = 500
        self.keep_still_count = 0
        # 坦克移动速度
        self.speed = 10 - int(self.tanktype) * 2
    '''射击'''
    def shoot(self):
        if not self.is_bullet_cooling:
            self.is_bullet_cooling = True
            shot_direction = getattr(self, 'aim_direction', None) or self.direction
            if self.tanklevel == 0:
                is_stronger = False
                speed = 8
            elif self.tanklevel == 1:
                is_stronger = False
                speed = 10
            elif self.tanklevel >= 2:
                is_stronger = False
                speed = 10
            if shot_direction == 'up':
                position = (self.rect.centerx, self.rect.top-1)
            elif shot_direction == 'down':
                position = (self.rect.centerx, self.rect.bottom+1)
            elif shot_direction == 'left':
                position = (self.rect.left-1, self.rect.centery)
            elif shot_direction == 'right':
                position = (self.rect.right+1, self.rect.centery)
            return Bullet(bullet_images=self.bullet_images, screensize=self.screensize, direction=shot_direction, position=position, border_len=self.border_len, is_stronger=is_stronger, speed=speed)
        return False
    '''实时更新坦克'''
    def update(self, scene_elems, player_tanks_group, enemy_tanks_group, home):
        data_return = dict()
        # 死后爆炸
        if self.booming_flag:
            self.image = self.boom_image
            self.boom_count += 1
            data_return['boomed'] = False
            if self.boom_count > self.boom_last_time:
                self.boom_count = 0
                self.booming_flag = False
                data_return['boomed'] = True
            return data_return
        # 禁止行动时不更新
        if self.is_keep_still:
            self.keep_still_count += 1
            if self.keep_still_count > self.keep_still_time:
                self.is_keep_still = False
                self.keep_still_count = 0
            return data_return
        # 播放出生特效
        if self.is_borning:
            self.borning_left_time -= 1
            if self.borning_left_time < 0:
                self.is_borning = False
            elif self.borning_left_time <= 10:
                self.image = self.appear_images[2]
            elif self.borning_left_time <= 20:
                self.image = self.appear_images[1]
            elif self.borning_left_time <= 30:
                self.image = self.appear_images[0]
            elif self.borning_left_time <= 40:
                self.image = self.appear_images[2]
            elif self.borning_left_time <= 50:
                self.image = self.appear_images[1]
            elif self.borning_left_time <= 60:
                self.image = self.appear_images[0]
            elif self.borning_left_time <= 70:
                self.image = self.appear_images[2]
            elif self.borning_left_time <= 80:
                self.image = self.appear_images[1]
            elif self.borning_left_time <= 90:
                self.image = self.appear_images[0]
        # 出生后实时更新
        else:
            # --坦克移动
            self.move(scene_elems, player_tanks_group, enemy_tanks_group, home)
            # --坦克子弹冷却更新
            if self.is_bullet_cooling:
                self.bullet_cooling_count += 1
                if self.bullet_cooling_count >= self.bullet_cooling_time:
                    self.bullet_cooling_count = 0
                    self.is_bullet_cooling = False
            # --能射击就射击
            data_return['bullet'] = self.shoot()
        return data_return
    '''目标导向移动：快速型追玩家，重型进攻大本营'''
    def move(self, scene_elems, player_tanks_group, enemy_tanks_group, home):
        self.move_cache_count += 1
        if self.move_cache_count < self.move_cache_time:
            return
        self.move_cache_count = 0
        return self._path_move(scene_elems, player_tanks_group, enemy_tanks_group, home)
        target = self._target_rect(player_tanks_group, home)
        if target is None:
            return
        self._ai_target = target

        # 同一直线上时记住瞄准方向，射击不必等车体完全对准。
        dx = target.centerx - self.rect.centerx
        dy = target.centery - self.rect.centery
        if abs(dx) <= 15 and abs(dy) > 15:
            self.aim_direction = 'down' if dy > 0 else 'up'
        elif abs(dy) <= 15 and abs(dx) > 15:
            self.aim_direction = 'right' if dx > 0 else 'left'
        else:
            self.aim_direction = None

        choices = []
        vectors = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
        for direction, (ux, uy) in vectors.items():
            candidate = self.rect.move(ux * self.speed, uy * self.speed)
            if self._blocked(candidate, scene_elems, player_tanks_group, enemy_tanks_group, home):
                continue
            distance = abs(target.centerx - candidate.centerx) + abs(target.centery - candidate.centery)
            # 保持当前方向可减少来回抖动；朝向目标的直线方向略微优先。
            score = distance + (0 if direction == self.direction else 5)
            if (ux < 0 and dx < 0) or (ux > 0 and dx > 0) or (uy < 0 and dy < 0) or (uy > 0 and dy > 0):
                score -= 2
            choices.append((score, direction))

        if choices:
            choices.sort(key=lambda item: item[0])
            next_direction = choices[0][1]
        else:
            # 四面包围时短暂停止，不强行随机抖动。
            return

        if next_direction != self.direction:
            self.direction = next_direction
            self.setDirection(self.direction)
            self.switch_count = self.switch_time

        speed = (vectors[self.direction][0] * self.speed, vectors[self.direction][1] * self.speed)
        self.rect = self.rect.move(speed)
        # 冰面上继续按原方向滑行一步。
        if pygame.sprite.spritecollide(self, scene_elems.get('ice_group', []), False, None):
            ice_rect = self.rect.move(speed)
            if not self._blocked(ice_rect, scene_elems, player_tanks_group, enemy_tanks_group, home):
                self.rect = ice_rect
        self.switch_count += 1
        if self.switch_count > self.switch_time:
            self.switch_count = 0
            self.switch_pointer = not self.switch_pointer
            self.image = self.tank_direction_image.subsurface((48 * int(self.switch_pointer), 0), (48, 48))

    def _path_move(self, scene_elems, player_tanks_group, enemy_tanks_group, home):
        target = self._target_rect(player_tanks_group, home)
        if target is None:
            return
        self._ai_target = target
        # 先保持直线瞄准能力，再按路径移动。
        dx = target.centerx - self.rect.centerx
        dy = target.centery - self.rect.centery
        if abs(dx) <= 15 and abs(dy) > 15:
            self.aim_direction = 'down' if dy > 0 else 'up'
        elif abs(dy) <= 15 and abs(dx) > 15:
            self.aim_direction = 'right' if dx > 0 else 'left'
        else:
            self.aim_direction = None

        path = getattr(self, '_ai_path', [])
        goal_sample = getattr(self, '_ai_goal_sample', None)
        age = getattr(self, '_ai_path_age', 99) + 1
        self._ai_path_age = age
        goal_now = (target.centerx // 12, target.centery // 12)
        if not path or goal_sample != goal_now or age >= 18:
            path = self._find_path(scene_elems, target, home)
            self._ai_path, self._ai_goal_sample, self._ai_path_age = path, goal_now, 0
        if len(path) < 2:
            # 已靠近目标或暂时无路，保持当前位置与瞄准方向。
            return
        current = path[0]
        nxt = path[1]
        dc, dr = nxt[0] - current[0], nxt[1] - current[1]
        direction = {(1, 0): 'right', (-1, 0): 'left', (0, 1): 'down', (0, -1): 'up'}.get((dc, dr))
        if direction is None:
            self._ai_path = []
            return
        vectors = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
        ux, uy = vectors[direction]
        candidate = self.rect.move(ux * self.speed, uy * self.speed)

        # 路径允许穿过砖墙：前方是砖墙时原地转向并射击，把墙打穿。
        brick_hit = candidate.collidelist([s.rect for s in scene_elems.get('brick_group', [])]) >= 0
        hard_blocked = candidate.collidelist([s.rect for s in scene_elems.get('iron_group', [])]) >= 0 or candidate.collidelist([s.rect for s in scene_elems.get('river_group', [])]) >= 0
        dynamic_blocked = False
        for group in (player_tanks_group, enemy_tanks_group):
            if candidate.collidelist([s.rect for s in group]) >= 0:
                dynamic_blocked = True
                break
        dynamic_blocked = dynamic_blocked or candidate.colliderect(home.rect)

        if brick_hit and not hard_blocked:
            self.aim_direction = direction
            if self.direction != direction:
                self.direction = direction
                self.setDirection(direction)
            return
        if hard_blocked or dynamic_blocked:
            # 地图已变化或前车临时挡路，下一帧重新规划；动态障碍通常很快离开。
            self._ai_path = []
            return

        if direction != self.direction:
            self.direction = direction
            self.setDirection(direction)
            self.switch_count = self.switch_time
        self.rect = candidate
        self._ai_path = path[1:]
        # 推进缓存路径；若由于位置微小偏差不在预期格，下一帧会重新规划。
        if pygame.sprite.spritecollide(self, scene_elems.get('ice_group', []), False, None):
            ice_rect = self.rect.move(ux * self.speed, uy * self.speed)
            if not self._blocked(ice_rect, scene_elems, player_tanks_group, enemy_tanks_group, home):
                self.rect = ice_rect
                self._ai_path = []
        self.switch_count += 1
        if self.switch_count > self.switch_time:
            self.switch_count = 0
            self.switch_pointer = not self.switch_pointer
            self.image = self.tank_direction_image.subsurface((48 * int(self.switch_pointer), 0), (48, 48))

    def _find_path(self, scene_elems, target_rect, home):
        """以 24 像素格为单位运行 Dijkstra；砖墙代价更高，铁墙/水/大本营不可进入。"""
        cell = 24
        border = self.border_len
        cols = (self.screensize[0] - border * 2) // cell
        rows = (self.screensize[1] - border * 2) // cell
        bricks, hard = set(), set()
        def cells_of(sprite):
            c = round((sprite.rect.left - border) / cell)
            r = round((sprite.rect.top - border) / cell)
            return c, r
        for s in scene_elems.get('brick_group', []):
            bricks.add(cells_of(s))
        for key in ('iron_group', 'river_group'):
            for s in scene_elems.get(key, []):
                hard.add(cells_of(s))
        hc, hr = round((home.rect.left - border) / cell), round((home.rect.top - border) / cell)
        for dc in (0, 1):
            for dr in (0, 1):
                hard.add((hc + dc, hr + dr))

        start = (max(0, min(cols - 2, round((self.rect.left - border) / cell))),
                 max(0, min(rows - 2, round((self.rect.top - border) / cell))))
        target_home = target_rect == home.rect

        def state_rect(state):
            return pygame.Rect(border + state[0] * cell, border + state[1] * cell, 48, 48)

        def is_goal(state, rect):
            if state == start:
                return False
            if target_home:
                near = home.rect.inflate(64, 64)
                return rect.colliderect(near) and not rect.colliderect(home.rect)
            return rect.colliderect(target_rect.inflate(8, 8))

        def footprint(state):
            c, r = state
            return ((c, r), (c + 1, r), (c, r + 1), (c + 1, r + 1))

        def valid(state):
            if state[0] < 0 or state[1] < 0 or state[0] > cols - 2 or state[1] > rows - 2:
                return False
            return not any(f in hard for f in footprint(state))

        if not valid(start):
            return []
        counter = 0
        heap = [(0, counter, start)]
        cost, parent = {start: 0}, {}
        goal = None
        while heap:
            current_cost, _, state = heapq.heappop(heap)
            if current_cost != cost.get(state):
                continue
            rect = state_rect(state)
            if is_goal(state, rect):
                goal = state
                break
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (state[0] + dc, state[1] + dr)
                if not valid(nxt):
                    continue
                # 每穿过一块砖需要多花 6 步代价；若绕路更近就绕路，否则打穿砖墙。
                step_cost = 1 + 6 * sum(1 for f in footprint(nxt) if f in bricks)
                new_cost = current_cost + step_cost
                if new_cost < cost.get(nxt, 10 ** 9):
                    cost[nxt] = new_cost
                    parent[nxt] = state
                    counter += 1
                    heapq.heappush(heap, (new_cost, counter, nxt))
        if goal is None:
            return []
        path = [goal]
        while path[-1] != start:
            path.append(parent[path[-1]])
        path.reverse()
        return path

    def _target_rect(self, player_tanks_group, home):
        """1、3 型追最近玩家；2、4 型进攻大本营，玩家很近时先自卫。"""
        players = [tank for tank in player_tanks_group if tank.alive() and tank.num_lifes >= 0]
        nearest = None
        nearest_distance = 10 ** 9
        for tank in players:
            distance = abs(tank.rect.centerx - self.rect.centerx) + abs(tank.rect.centery - self.rect.centery)
            if distance < nearest_distance:
                nearest, nearest_distance = tank.rect, distance
        if str(self.tanktype) in ('1', '3'):
            return nearest if nearest is not None else home.rect
        if nearest is not None and nearest_distance < 110:
            return nearest
        return home.rect

    def _blocked(self, rect, scene_elems, player_tanks_group, enemy_tanks_group, home):
        if rect.left < self.border_len or rect.right > self.screensize[0] - self.border_len:
            return True
        if rect.top < self.border_len or rect.bottom > self.screensize[1] - self.border_len:
            return True
        for key in ('brick_group', 'iron_group', 'river_group'):
            if rect.collidelist([sprite.rect for sprite in scene_elems.get(key, [])]) >= 0:
                return True
        for group in (player_tanks_group, enemy_tanks_group):
            if rect.collidelist([sprite.rect for sprite in group if getattr(sprite, 'alive', lambda: True)()]) >= 0:
                return True
        return rect.colliderect(home.rect)

    '''保留原随机移动作为行为对照，不参与当前 AI 更新'''
    def _legacy_random_move(self, scene_elems, player_tanks_group, enemy_tanks_group, home):
        # 移动(使用缓冲)
        self.move_cache_count += 1
        if self.move_cache_count < self.move_cache_time:
            return
        self.move_cache_count = 0
        if self.direction == 'up':
            speed = (0, -self.speed)
        elif self.direction == 'down':
            speed = (0, self.speed)
        elif self.direction == 'left':
            speed = (-self.speed, 0)
        elif self.direction == 'right':
            speed = (self.speed, 0)
        rect_ori = self.rect
        self.rect = self.rect.move(speed)
        # --碰到场景元素
        for key, value in scene_elems.items():
            if key in ['brick_group', 'iron_group', 'river_group']:
                if pygame.sprite.spritecollide(self, value, False, None):
                    self.rect = rect_ori
                    directions = ['up', 'down', 'left', 'right']
                    directions.remove(self.direction)
                    self.direction = random.choice(directions)
                    self.setDirection(self.direction)
                    self.switch_count = self.switch_time
                    self.move_cache_count = self.move_cache_time
            elif key in ['ice_group']:
                if pygame.sprite.spritecollide(self, value, False, None):
                    self.rect = self.rect.move(speed)
        # --碰到玩家坦克
        if pygame.sprite.spritecollide(self, player_tanks_group, False, None):
            self.rect = rect_ori
            self.direction = random.choice(['up', 'down', 'left', 'right'])
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
        # --碰到其他敌方坦克
        if pygame.sprite.spritecollide(self, enemy_tanks_group, False, None):
            self.rect = rect_ori
            self.direction = random.choice(['up', 'down', 'left', 'right'])
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
        # --碰到玩家大本营
        if pygame.sprite.collide_rect(self, home):
            self.rect = rect_ori
            self.direction = random.choice(['up', 'down', 'left', 'right'])
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
        # --碰到边界
        if self.rect.left < self.border_len:
            directions = ['up', 'down', 'left', 'right']
            directions.remove(self.direction)
            self.direction = random.choice(directions)
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
            self.rect.left = self.border_len
        elif self.rect.right > self.screensize[0]-self.border_len:
            directions = ['up', 'down', 'left', 'right']
            directions.remove(self.direction)
            self.direction = random.choice(directions)
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
            self.rect.right = self.screensize[0] - self.border_len
        elif self.rect.top < self.border_len:
            directions = ['up', 'down', 'left', 'right']
            directions.remove(self.direction)
            self.direction = random.choice(directions)
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
            self.rect.top = self.border_len
        elif self.rect.bottom > self.screensize[1]-self.border_len:
            directions = ['up', 'down', 'left', 'right']
            directions.remove(self.direction)
            self.direction = random.choice(directions)
            self.setDirection(self.direction)
            self.switch_count = self.switch_time
            self.move_cache_count = self.move_cache_time
            self.rect.bottom = self.screensize[1] - self.border_len
        # 为了坦克轮动特效切换图片
        self.switch_count += 1
        if self.switch_count > self.switch_time:
            self.switch_count = 0
            self.switch_pointer = not self.switch_pointer
            self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
    '''设置坦克方向'''
    def setDirection(self, direction):
        self.direction = direction
        if self.direction == 'up':
            self.tank_direction_image = self.tank_image.subsurface((0, 0), (96, 48))
        elif self.direction == 'down':
            self.tank_direction_image = self.tank_image.subsurface((0, 48), (96, 48))
        elif self.direction == 'left':
            self.tank_direction_image = self.tank_image.subsurface((0, 96), (96, 48))
        elif self.direction == 'right':
            self.tank_direction_image = self.tank_image.subsurface((0, 144), (96, 48))
    '''降低坦克等级'''
    def decreaseTankLevel(self):
        if self.booming_flag:
            return False
        self.tanklevel -= 1
        self.tank_image = self.enemy_tank_images[self.tanklevel].convert_alpha()
        self.setDirection(self.direction)
        self.image = self.tank_direction_image.subsurface((48*int(self.switch_pointer), 0), (48, 48))
        if self.tanklevel < 0:
            self.booming_flag = True
        return True if self.tanklevel < 0 else False
    '''设置静止'''
    def setStill(self):
        self.is_keep_still = True
