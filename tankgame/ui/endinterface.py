'''
Function:
    游戏结束界面
Author:
    Charles
微信公众号:
    Charles的皮卡丘
'''
import pygame
from ..core import QuitGame


'''游戏结束界面'''
def GameEndIterface(screen, cfg, resource_loader, is_win=True, score=0, best_score=0, kills=0, is_new_record=False):
    background_img = resource_loader.images['others']['background']
    color_white = (255, 255, 255)
    color_red = (255, 0, 0)
    font = resource_loader.fonts['end']
    # 游戏失败图
    gameover_img = resource_loader.images['others']['gameover']
    gameover_img = pygame.transform.scale(gameover_img, (150, 75))
    gameover_img_rect = gameover_img.get_rect()
    gameover_img_rect.midtop = cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] / 8
    gameover_flash_time = 25
    gameover_flash_count = 0
    gameover_show_flag = True
    # 游戏胜利与否的提示
    if is_win:
        font_render = font.render('Congratulations, You win!', True, color_white)
    else:
        font_render = font.render('Sorry, You fail!', True, color_white)
    font_rect = font_render.get_rect()
    font_rect.centerx, font_rect.centery = cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] / 3
    # 本局得分、最高分、击毁数与新纪录提示
    score_font = resource_loader.fonts.get('score', resource_loader.fonts['gaming'])
    score_render = score_font.render(f'Score: {score}    Best: {best_score}', True, color_white)
    score_rect = score_render.get_rect(center=(cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] * 0.42))
    record_text = f'NEW RECORD!    Kills: {kills}' if is_new_record else f'Kills: {kills}'
    record_render = resource_loader.fonts['gaming'].render(record_text, True, (255, 215, 80))
    record_rect = record_render.get_rect(center=(cfg.SCREENSIZE[0] / 2, cfg.SCREENSIZE[1] * 0.48))
    # 用于选择退出或重新开始
    tank_cursor = resource_loader.images['player']['player1'][0].convert_alpha().subsurface((0, 144), (48, 48))
    tank_rect = tank_cursor.get_rect()
    restart_render_white = font.render('RESTART', True, color_white)
    restart_render_red = font.render('RESTART', True, color_red)
    restart_rect = restart_render_white.get_rect()
    restart_rect.left, restart_rect.top = cfg.SCREENSIZE[0] / 2.4, cfg.SCREENSIZE[1] * 0.58
    quit_render_white = font.render('QUIT', True, color_white)
    quit_render_red = font.render('QUIT', True, color_red)
    quit_rect = quit_render_white.get_rect()
    quit_rect.left, quit_rect.top = cfg.SCREENSIZE[0] / 2.4, cfg.SCREENSIZE[1] * 0.74
    is_quit_game = False
    # 主循环
    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                QuitGame()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return is_quit_game
                elif event.key == pygame.K_UP or event.key == pygame.K_DOWN or event.key == pygame.K_w or event.key == pygame.K_s:
                    is_quit_game = not is_quit_game
            elif event.type == pygame.JOYBUTTONDOWN and event.button in (0, 2, 6, 7):
                return is_quit_game
        screen.blit(background_img, (0, 0))
        gameover_flash_count += 1
        if gameover_flash_count > gameover_flash_time:
            gameover_show_flag = not gameover_show_flag
            gameover_flash_count = 0
        if gameover_show_flag:
            screen.blit(gameover_img, gameover_img_rect)
        screen.blit(font_render, font_rect)
        screen.blit(score_render, score_rect)
        screen.blit(record_render, record_rect)
        if not is_quit_game:
            tank_rect.right, tank_rect.top = restart_rect.left-10, restart_rect.top
            screen.blit(tank_cursor, tank_rect)
            screen.blit(restart_render_red, restart_rect)
            screen.blit(quit_render_white, quit_rect)
        else:
            tank_rect.right, tank_rect.top = quit_rect.left-10, quit_rect.top
            screen.blit(tank_cursor, tank_rect)
            screen.blit(restart_render_white, restart_rect)
            screen.blit(quit_render_red, quit_rect)
        pygame.display.update()
        clock.tick(cfg.FPS)
