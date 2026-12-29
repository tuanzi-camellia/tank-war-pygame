"""pygame 初始化、资源加载与退出工具。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

import pygame


class _SilentSound:
    """没有可用音频设备时使用的静音对象，保证游戏仍可运行。"""

    def play(self, *args, **kwargs):
        return None

    def stop(self, *args, **kwargs):
        return None


def init_pygame(screensize: tuple[int, int], title: str) -> pygame.Surface:
    pygame.init()
    try:
        pygame.joystick.init()
    except pygame.error:
        pass
    try:
        pygame.mixer.init()
    except pygame.error:
        # 无声卡、远程桌面或 CI 环境中只关闭音效，不影响其余逻辑。
        pass
    screen = pygame.display.set_mode(screensize)
    pygame.display.set_caption(title)
    return screen


def quit_game() -> None:
    pygame.quit()
    raise SystemExit(0)


# 保留上游项目使用的函数名，便于对照原实现。
QuitGame = quit_game


class PygameResourceLoader:
    """按照配置字典递归加载图像、声音与字体。"""

    def __init__(self, image_paths=None, sound_paths=None, font_paths=None):
        self.images = self._default_load(image_paths or {}, pygame.image.load)
        self.sounds = self._default_load(sound_paths or {}, self._load_sound)
        self.fonts = {
            key: pygame.font.Font(item["name"], item["size"])
            for key, item in (font_paths or {}).items()
            if not item.get("system_font", False)
        }

    @staticmethod
    def _load_sound(path: str):
        if pygame.mixer.get_init():
            return pygame.mixer.Sound(path)
        return _SilentSound()

    @classmethod
    def _default_load(cls, resources: dict, loader: Callable):
        loaded = {}
        for key, value in resources.items():
            if isinstance(value, dict):
                loaded[key] = cls._default_load(value, loader)
            elif isinstance(value, list):
                loaded[key] = [loader(path) for path in value]
            else:
                loaded[key] = loader(value)
        return loaded


class PygameBaseGame:
    """封装窗口与资源加载的游戏基类。"""

    def __init__(self, config):
        self.config = config
        self.screen = init_pygame(config.SCREENSIZE, config.TITLE)
        self.resource_loader = PygameResourceLoader(
            image_paths=getattr(config, "IMAGE_PATHS_DICT", None),
            sound_paths=getattr(config, "SOUND_PATHS_DICT", None),
            font_paths=getattr(config, "FONT_PATHS_DICT", None),
        )

    def run(self):
        raise NotImplementedError


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent
