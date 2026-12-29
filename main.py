"""游戏启动入口：python main.py"""

from tankgame import TankWarGame


def main() -> None:
    game = TankWarGame()
    try:
        game.run()
    finally:
        import pygame

        pygame.quit()


if __name__ == "__main__":
    main()
