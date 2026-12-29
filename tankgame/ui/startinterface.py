'''
Function:
    游戏开始界面
Author:
    Charles
微信公众号:
    Charles的皮卡丘
'''
import pygame
from ..core import QuitGame


'''游戏开始界面'''
def GameStartInterface(screen, cfg, resource_loader, best_score=0):
    background_img = resource_loader.images['others']['background']
    color_white = (255, 255, 255)
    color_red = (255, 0, 0)
    font = resource_loader.fonts['start']
    logo_img = resource_loader.images['others']['logo']
    logo_img = pygame.transform.scale(logo_img, (446, 70))
    logo_rect = logo_img.get_rect()
    logo_rect.centerx, logo_rect.centery = cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] // 4
    tank_cursor = resource_loader.images['player']['player1'][0].convert_alpha().subsurface((0, 144), (48, 48))
    tank_rect = tank_cursor.get_rect()
    # 玩家数量选择
    player_render_white = font.render('1 PLAYER', True, color_white)
    player_render_red = font.render('1 PLAYER', True, color_red)
    player_rect = player_render_white.get_rect()
    player_rect.left, player_rect.top = cfg.SCREENSIZE[0] / 2.8, cfg.SCREENSIZE[1] / 2.5
    players_render_white = font.render('2 PLAYERS', True, color_white)
    players_render_red = font.render('2 PLAYERS', True, color_red)
    players_rect = players_render_white.get_rect()
    players_rect.left, players_rect.top = cfg.SCREENSIZE[0] / 2.8, cfg.SCREENSIZE[1] / 2
    # 游戏提示
    game_tip = font.render('press <Enter> to start', True, color_white)
    game_tip_rect = game_tip.get_rect()
    game_tip_rect.centerx, game_tip_rect.top = cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] * 0.59
    game_tip_flash_time = 25
    game_tip_flash_count = 0
    game_tip_show_flag = True
    # 历史最高分与暂停提示
    small_font = resource_loader.fonts['gaming']
    best_render = small_font.render(f'BEST SCORE: {best_score}', True, (255, 215, 80))
    best_rect = best_render.get_rect(centerx=cfg.SCREENSIZE[0] / 2, bottom=cfg.SCREENSIZE[1] - 62)
    help_render = small_font.render('Enter / Pad A: Confirm    Start: Pause in game', True, color_white)
    help_rect = help_render.get_rect(centerx=cfg.SCREENSIZE[0] / 2, bottom=cfg.SCREENSIZE[1] - 24)
    # 主循环
    clock = pygame.time.Clock()
    is_dual_mode = False
    level_start = 0
    level_buttons = [pygame.Rect(225 + i * 66, 478, 48, 42) for i in range(3)]
    anim_frame = 0
    ambient = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                QuitGame()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return is_dual_mode, level_start + 1
                elif event.key == pygame.K_UP or event.key == pygame.K_DOWN or event.key == pygame.K_w or event.key == pygame.K_s:
                    is_dual_mode = not is_dual_mode
                elif event.key in (pygame.K_1, pygame.K_KP1):
                    level_start = 0
                elif event.key in (pygame.K_2, pygame.K_KP2):
                    level_start = 1
                elif event.key in (pygame.K_3, pygame.K_KP3):
                    level_start = 2
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if player_rect.inflate(20, 12).collidepoint(event.pos):
                    is_dual_mode = False
                elif players_rect.inflate(20, 12).collidepoint(event.pos):
                    is_dual_mode = True
                else:
                    for index, button in enumerate(level_buttons):
                        if button.collidepoint(event.pos):
                            level_start = index
            elif event.type == pygame.JOYBUTTONDOWN and event.button in (0, 2, 6, 7):
                # 手柄确认时直接进入单人模式。
                return False, level_start + 1
        # 像素风动态网格背景，保持原素材与配色不变。
        ambient.fill((0, 0, 0, 0))
        offset = (anim_frame * 0.35) % 36
        for gx in range(-36, cfg.SCREENSIZE[0] + 36, 36):
            pygame.draw.line(ambient, (72, 214, 209, 18), (gx + offset, 52), (gx + offset, 580), 1)
        for gy in range(52, 581, 36):
            pygame.draw.line(ambient, (72, 214, 209, 14), (0, gy), (cfg.SCREENSIZE[0], gy), 1)
        scan_y = 60 + (anim_frame * 1.6) % 500
        pygame.draw.line(ambient, (242, 193, 78, 24), (35, scan_y), (cfg.SCREENSIZE[0] - 35, scan_y), 2)
        anim_frame += 1
        screen.blit(background_img, (0, 0))
        screen.blit(ambient, (0, 0))
        screen.blit(logo_img, logo_rect)
        screen.blit(best_render, best_rect)
        screen.blit(help_render, help_rect)
        game_tip_flash_count += 1
        if game_tip_flash_count > game_tip_flash_time:
            game_tip_show_flag = not game_tip_show_flag
            game_tip_flash_count = 0
        if game_tip_show_flag:
            screen.blit(game_tip, game_tip_rect)
        level_label = small_font.render('START LEVEL', True, (158, 218, 214))
        screen.blit(level_label, level_label.get_rect(center=(cfg.SCREENSIZE[0] // 2, 452)))
        for index, button in enumerate(level_buttons):
            selected = index == level_start
            pygame.draw.rect(screen, (18, 166, 160) if selected else (16, 43, 55), button, border_radius=7)
            pygame.draw.rect(screen, (242, 193, 78) if selected else (58, 102, 116), button, width=2, border_radius=7)
            number = small_font.render(str(index + 1), True, (255, 255, 255) if selected else (158, 180, 190))
            screen.blit(number, number.get_rect(center=button.center))
        if not is_dual_mode:
            tank_rect.right, tank_rect.top = player_rect.left-10, player_rect.top
            screen.blit(tank_cursor, tank_rect)
            screen.blit(player_render_red, player_rect)
            screen.blit(players_render_white, players_rect)
        else:
            tank_rect.right, tank_rect.top = players_rect.left-10, players_rect.top
            screen.blit(tank_cursor, tank_rect)
            screen.blit(player_render_white, player_rect)
            screen.blit(players_render_red, players_rect)
        pygame.display.update()
        clock.tick(cfg.FPS)
