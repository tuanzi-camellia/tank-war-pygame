import unittest

from tankgame.gamepad import GamepadController


class FakeJoystick:
    def __init__(self, axes=(0.0, 0.0), hat=(0, 0), buttons=None):
        self.axes = axes
        self.hat = hat
        self.buttons = buttons or {}

    def get_numhats(self):
        return 1

    def get_hat(self, index):
        return self.hat

    def get_numaxes(self):
        return len(self.axes)

    def get_axis(self, index):
        return self.axes[index]

    def get_button(self, index):
        return self.buttons.get(index, False)


class GamepadTests(unittest.TestCase):
    def make(self, device):
        pad = object.__new__(GamepadController)
        pad.joystick = device
        return pad

    def test_left_stick_direction_and_deadzone(self):
        pad = self.make(FakeJoystick(axes=(0.1, -0.8)))
        self.assertEqual(pad.get_direction(), 'up')
        pad.joystick.axes = (0.9, 0.2)
        self.assertEqual(pad.get_direction(), 'right')
        pad.joystick.axes = (0.2, -0.2)
        self.assertIsNone(pad.get_direction())

    def test_dpad_direction(self):
        pad = self.make(FakeJoystick(hat=(-1, 0)))
        self.assertEqual(pad.get_direction(), 'left')
        pad.joystick.hat = (0, -1)
        self.assertEqual(pad.get_direction(), 'down')

    def test_shoot_and_pause_buttons(self):
        pad = self.make(FakeJoystick(buttons={0: True}))
        self.assertTrue(pad.is_shooting())
        self.assertTrue(pad.is_shoot_button(0))
        self.assertTrue(pad.is_shoot_button(2))
        self.assertTrue(pad.is_pause_button(7))
        self.assertFalse(pad.is_pause_button(0))


if __name__ == '__main__':
    unittest.main()
