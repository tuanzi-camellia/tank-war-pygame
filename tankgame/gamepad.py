"""单人模式手柄输入。"""

from __future__ import annotations

import pygame


class GamepadController:
    """读取第一个已连接手柄；没有手柄时静默返回无输入。"""

    DEADZONE = 0.45
    SHOOT_BUTTONS = (0, 2)   # 常见布局：A / X（方块 / 叉）
    PAUSE_BUTTONS = (6, 7)   # Back / Start 均可暂停

    def __init__(self, index=0):
        self.index = index
        self.joystick = None
        try:
            pygame.joystick.init()
            self._open_device()
        except pygame.error:
            self.joystick = None

    def _open_device(self):
        if self.joystick is None and pygame.joystick.get_count() > self.index:
            device = pygame.joystick.Joystick(self.index)
            device.init()
            self.joystick = device

    @property
    def connected(self):
        self._safe_open()
        return self.joystick is not None

    def _safe_open(self):
        try:
            self._open_device()
        except pygame.error:
            self.joystick = None

    @staticmethod
    def is_shoot_button(button):
        return button in GamepadController.SHOOT_BUTTONS

    @staticmethod
    def is_pause_button(button):
        return button in GamepadController.PAUSE_BUTTONS

    @staticmethod
    def is_resume_button(button):
        return button == 7

    @staticmethod
    def is_menu_button(button):
        return button == 6

    def matches_event(self, event):
        """JOYBUTTONDOWN 事件是否来自当前手柄。"""
        return self.joystick is not None and getattr(event, 'instance_id', -1) == self.joystick.get_instance_id()

    def is_shooting(self):
        self._safe_open()
        if self.joystick is None:
            return False
        try:
            return any(self.joystick.get_button(button) for button in self.SHOOT_BUTTONS)
        except pygame.error:
            self.joystick = None
            return False

    def get_direction(self):
        self._safe_open()
        if self.joystick is None:
            return None
        try:
            # 十字方向键优先。
            if self.joystick.get_numhats() > 0:
                hat_x, hat_y = self.joystick.get_hat(0)
                if hat_x < 0:
                    return 'left'
                if hat_x > 0:
                    return 'right'
                if hat_y > 0:
                    return 'up'
                if hat_y < 0:
                    return 'down'

            # 左摇杆：选择偏移更大的轴，并使用死区过滤轻微漂移。
            if self.joystick.get_numaxes() >= 2:
                axis_x = self.joystick.get_axis(0)
                axis_y = self.joystick.get_axis(1)
                if max(abs(axis_x), abs(axis_y)) >= self.DEADZONE:
                    if abs(axis_y) >= abs(axis_x):
                        return 'down' if axis_y > 0 else 'up'
                    return 'right' if axis_x > 0 else 'left'
            return None
        except pygame.error:
            self.joystick = None
            return None
