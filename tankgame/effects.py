"""轻量像素风战斗特效：粒子、尾迹、浮动得分和屏幕震动。"""

from __future__ import annotations

import random
import pygame


def _rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


class Particle:
    __slots__ = ('x', 'y', 'vx', 'vy', 'life', 'max_life', 'color', 'size', 'gravity')

    def __init__(self, x, y, vx, vy, life, color, size, gravity=0.06):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.gravity = color, size, gravity


class FloatingText:
    __slots__ = ('x', 'y', 'text', 'life', 'max_life', 'color')

    def __init__(self, x, y, text, color, life=46):
        self.x, self.y, self.text, self.color = x, y, text, color
        self.life = self.max_life = life


class EffectManager:
    """只负责视觉效果，不参与碰撞、计分等游戏规则。"""

    COLORS = {
        'spark': _rgb('#FFD166'), 'fire': _rgb('#FF7A45'), 'cyan': _rgb('#48D6D1'),
        'trail': _rgb('#FFE6A3'), 'enemy_trail': _rgb('#FF8D7A'), 'white': _rgb('#FFF6D6'),
    }

    def __init__(self):
        self.particles = []
        self.texts = []
        self.rng = random.Random()
        self.shake_left = 0
        self.shake_power = 0
        # 使用 pygame 内置字体，避免部分 Windows 系统字体注册表异常时崩溃。
        self.font = pygame.font.Font(None, 22)

    def _color(self, color):
        if isinstance(color, str) and color in self.COLORS:
            return self.COLORS[color]
        return _rgb(color) if isinstance(color, str) else color

    def burst(self, position, color='spark', count=14, power=3.2, life=26):
        rgb = self._color(color)
        x, y = position
        for _ in range(count):
            angle = self.rng.uniform(0, 6.28318)
            speed = self.rng.uniform(0.7, power)
            self.particles.append(Particle(x, y, __import__('math').cos(angle) * speed,
                                           __import__('math').sin(angle) * speed,
                                           self.rng.randint(max(8, life // 2), life), rgb,
                                           self.rng.choice((2, 2, 3, 4))))

    def trail(self, position, direction, color='trail'):
        rgb = self._color(color)
        x, y = position
        jitter = self.rng.uniform(-2, 2)
        dx, dy = {'up': (0, 1), 'down': (0, -1), 'left': (1, 0), 'right': (-1, 0)}.get(direction, (0, 0))
        self.particles.append(Particle(x + jitter, y + jitter, dx * 0.4, dy * 0.4, 10, rgb,
                                       self.rng.choice((2, 3, 4)), gravity=0))

    def score(self, position, text, color='spark'):
        rgb = self._color(color)
        self.texts.append(FloatingText(position[0], position[1], text, rgb))

    def shake(self, power=3, frames=7):
        self.shake_power = max(self.shake_power, power)
        self.shake_left = max(self.shake_left, frames)

    def update(self):
        alive = []
        for p in self.particles:
            p.x += p.vx; p.y += p.vy; p.vy += p.gravity; p.vx *= 0.96; p.vy *= 0.96
            p.life -= 1
            if p.life > 0:
                alive.append(p)
        self.particles = alive
        alive_text = []
        for t in self.texts:
            t.y -= 0.55; t.life -= 1
            if t.life > 0:
                alive_text.append(t)
        self.texts = alive_text
        if self.shake_left > 0:
            self.shake_left -= 1
            offset = (self.rng.randint(-self.shake_power, self.shake_power),
                      self.rng.randint(-self.shake_power, self.shake_power))
            if self.shake_left == 0:
                self.shake_power = 0
            return offset
        return (0, 0)

    def draw(self, screen):
        for p in self.particles:
            fade = max(0.25, p.life / p.max_life)
            color = tuple(int(c * fade) for c in p.color)
            size = max(1, int(p.size * (0.55 + 0.45 * fade)))
            pygame.draw.rect(screen, color, (int(p.x), int(p.y), size, size))
        for t in self.texts:
            fade = max(0.0, t.life / t.max_life)
            color = tuple(int(c * max(0.35, fade)) for c in t.color)
            image = self.font.render(t.text, True, color)
            screen.blit(image, image.get_rect(center=(int(t.x), int(t.y))))
