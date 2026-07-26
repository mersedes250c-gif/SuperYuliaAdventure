import array
import math
import os
import random
import wave

import pygame


# ============================================================
# НАСТРОЙКИ
# ============================================================

WIDTH = 1000
HEIGHT = 650
FPS = 60
GRAVITY = 0.75

SKY = (112, 198, 255)
WHITE = (255, 255, 255)
BLACK = (25, 25, 35)
GREEN = (65, 190, 85)
DARK_GREEN = (35, 130, 55)
BROWN = (155, 92, 50)
DARK_BROWN = (105, 58, 32)
GOLD = (255, 205, 40)
RED = (235, 65, 55)
BLUE = (45, 95, 220)

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Super Yulia Adventure")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("arial", 24, bold=True)
font_medium = pygame.font.SysFont("arial", 38, bold=True)
font_big = pygame.font.SysFont("arial", 68, bold=True)


# ============================================================
# ЗВУКИ БЕЗ СКАЧИВАНИЯ ФАЙЛОВ
# ============================================================

SOUND_DIR = "generated_sounds"
os.makedirs(SOUND_DIR, exist_ok=True)


def create_tone(filename, notes, volume=0.25):
    """Создаёт WAV-файл из списка (частота, длительность)."""
    path = os.path.join(SOUND_DIR, filename)
    if os.path.exists(path):
        return path

    sample_rate = 44100
    data = array.array("h")
    max_amplitude = int(32767 * volume)

    for frequency, duration in notes:
        total_samples = int(sample_rate * duration)
        for i in range(total_samples):
            if frequency == 0:
                sample = 0
            else:
                envelope = min(1.0, i / 300) * min(1.0, (total_samples - i) / 500)
                sample = int(
                    max_amplitude
                    * envelope
                    * math.sin(2 * math.pi * frequency * i / sample_rate)
                )
            data.append(sample)
            data.append(sample)

    with wave.open(path, "w") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(data.tobytes())

    return path


jump_path = create_tone(
    "jump.wav",
    [(440, 0.05), (540, 0.05), (680, 0.07)],
    0.28,
)
coin_path = create_tone(
    "coin.wav",
    [(880, 0.05), (1175, 0.08)],
    0.25,
)
hit_path = create_tone(
    "hit.wav",
    [(180, 0.08), (120, 0.12)],
    0.30,
)
win_path = create_tone(
    "win.wav",
    [(523, 0.12), (659, 0.12), (784, 0.12), (1047, 0.30)],
    0.30,
)
music_path = create_tone(
    "music.wav",
    [
        (523, 0.12), (659, 0.12), (784, 0.12), (659, 0.12),
        (587, 0.12), (698, 0.12), (880, 0.12), (698, 0.12),
        (659, 0.12), (784, 0.12), (988, 0.12), (784, 0.12),
        (392, 0.12), (494, 0.12), (587, 0.12), (494, 0.12),
    ],
    0.09,
)

jump_sound = pygame.mixer.Sound(jump_path)
coin_sound = pygame.mixer.Sound(coin_path)
hit_sound = pygame.mixer.Sound(hit_path)
win_sound = pygame.mixer.Sound(win_path)

pygame.mixer.music.load(music_path)
pygame.mixer.music.set_volume(0.35)
pygame.mixer.music.play(-1)


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def draw_text(text, font, color, x, y, center=False):
    image = font.render(text, True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(image, rect)


def draw_cloud(x, y, scale=1.0):
    color = (245, 250, 255)
    pygame.draw.circle(screen, color, (int(x), int(y)), int(28 * scale))
    pygame.draw.circle(screen, color, (int(x + 32 * scale), int(y - 12 * scale)), int(34 * scale))
    pygame.draw.circle(screen, color, (int(x + 68 * scale), int(y)), int(28 * scale))
    pygame.draw.rect(
        screen,
        color,
        (int(x), int(y), int(68 * scale), int(30 * scale)),
        border_radius=int(15 * scale),
    )


def draw_background(camera_x):
    screen.fill(SKY)

    # Солнце
    pygame.draw.circle(screen, (255, 235, 110), (850, 105), 55)
    pygame.draw.circle(screen, (255, 245, 170), (850, 105), 40)

    # Облака с параллаксом
    draw_cloud(130 - camera_x * 0.08, 110, 1.1)
    draw_cloud(470 - camera_x * 0.10, 165, 0.8)
    draw_cloud(850 - camera_x * 0.06, 90, 0.9)
    draw_cloud(1250 - camera_x * 0.08, 135, 1.0)
    draw_cloud(1750 - camera_x * 0.06, 100, 1.2)

    # Дальние холмы
    for hill_x, hill_y, size in [
        (100, 510, 180),
        (420, 520, 240),
        (800, 515, 170),
        (1250, 525, 230),
        (1750, 520, 200),
        (2250, 525, 240),
        (2800, 520, 210),
    ]:
        x = hill_x - camera_x * 0.18
        pygame.draw.circle(screen, (115, 205, 120), (int(x), hill_y), size)
        pygame.draw.circle(screen, (145, 225, 145), (int(x - 35), hill_y - 35), int(size * 0.55))


# ============================================================
# ИГРОВЫЕ ОБЪЕКТЫ
# ============================================================

class Platform:
    def __init__(self, x, y, width, height=45):
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, camera_x):
        draw_rect = self.rect.move(-camera_x, 0)
        pygame.draw.rect(screen, BROWN, draw_rect)
        pygame.draw.rect(screen, DARK_BROWN, draw_rect, 4)
        grass_rect = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, 13)
        pygame.draw.rect(screen, GREEN, grass_rect)
        pygame.draw.rect(screen, DARK_GREEN, (draw_rect.x, draw_rect.y + 10, draw_rect.width, 5))

        # Декоративные кирпичики
        for x in range(draw_rect.x + 10, draw_rect.right, 38):
            pygame.draw.line(
                screen,
                (125, 70, 40),
                (x, draw_rect.y + 22),
                (x + 17, draw_rect.y + 22),
                2,
            )


class Coin:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 25, 32)
        self.collected = False
        self.phase = random.random() * math.pi * 2

    def update(self):
        self.phase += 0.12

    def draw(self, camera_x):
        if self.collected:
            return
        x = self.rect.centerx - camera_x
        y = self.rect.centery + math.sin(self.phase) * 5
        width = max(7, int(20 * abs(math.cos(self.phase))))
        pygame.draw.ellipse(screen, GOLD, (x - width // 2, y - 15, width, 30))
        pygame.draw.ellipse(screen, (255, 245, 130), (x - width // 4, y - 11, max(3, width // 3), 20))


class Enemy:
    def __init__(self, x, y, left_limit, right_limit):
        self.rect = pygame.Rect(x, y, 44, 42)
        self.speed = 2
        self.left_limit = left_limit
        self.right_limit = right_limit
        self.alive = True

    def update(self):
        if not self.alive:
            return
        self.rect.x += self.speed
        if self.rect.left <= self.left_limit or self.rect.right >= self.right_limit:
            self.speed *= -1

    def draw(self, camera_x):
        if not self.alive:
            return
        r = self.rect.move(-camera_x, 0)

        # Тело
        pygame.draw.ellipse(screen, (145, 75, 45), r)
        pygame.draw.ellipse(screen, (105, 55, 35), (r.x, r.y + 23, r.width, 20))

        # Глаза
        pygame.draw.ellipse(screen, WHITE, (r.x + 8, r.y + 10, 11, 15))
        pygame.draw.ellipse(screen, WHITE, (r.x + 25, r.y + 10, 11, 15))
        pygame.draw.circle(screen, BLACK, (r.x + 14, r.y + 18), 3)
        pygame.draw.circle(screen, BLACK, (r.x + 30, r.y + 18), 3)

        # Сердитые брови
        pygame.draw.line(screen, BLACK, (r.x + 8, r.y + 8), (r.x + 18, r.y + 12), 3)
        pygame.draw.line(screen, BLACK, (r.x + 36, r.y + 8), (r.x + 26, r.y + 12), 3)


class Flag:
    def __init__(self, x, ground_y):
        self.rect = pygame.Rect(x, ground_y - 190, 55, 190)

    def draw(self, camera_x):
        x = self.rect.x - camera_x
        pygame.draw.rect(screen, (225, 225, 235), (x + 30, self.rect.y, 7, self.rect.height))
        pygame.draw.circle(screen, GOLD, (x + 33, self.rect.y), 9)
        pygame.draw.polygon(
            screen,
            RED,
            [
                (x + 30, self.rect.y + 15),
                (x - 25, self.rect.y + 36),
                (x + 30, self.rect.y + 58),
            ],
        )
        pygame.draw.rect(screen, (110, 85, 55), (x + 10, self.rect.bottom - 10, 50, 10))


class Player:
    def __init__(self):
        self.start_x = 90
        self.start_y = 450
        self.rect = pygame.Rect(self.start_x, self.start_y, 42, 58)
        self.vel_x = 0
        self.vel_y = 0
        self.speed = 5.5
        self.jump_power = -14.5
        self.on_ground = False
        self.facing_right = True
        self.coins = 0
        self.lives = 3
        self.invincible_timer = 0

    def reset_position(self):
        self.rect.x = self.start_x
        self.rect.y = self.start_y
        self.vel_x = 0
        self.vel_y = 0

    def handle_input(self, keys):
        self.vel_x = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vel_x = -self.speed
            self.facing_right = False

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vel_x = self.speed
            self.facing_right = True

    def jump(self):
        if self.on_ground:
            self.vel_y = self.jump_power
            self.on_ground = False
            jump_sound.play()

    def take_damage(self):
        if self.invincible_timer > 0:
            return False
        self.lives -= 1
        self.invincible_timer = 120
        hit_sound.play()
        self.reset_position()
        return self.lives <= 0

    def update(self, platforms):
        self.rect.x += int(self.vel_x)

        # Ограничение слева
        if self.rect.left < 0:
            self.rect.left = 0

        # Горизонтальные столкновения
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_x > 0:
                    self.rect.right = platform.rect.left
                elif self.vel_x < 0:
                    self.rect.left = platform.rect.right

        self.vel_y += GRAVITY
        self.vel_y = min(self.vel_y, 18)
        self.rect.y += int(self.vel_y)
        self.on_ground = False

        # Вертикальные столкновения
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_y > 0:
                    self.rect.bottom = platform.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0:
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0

        if self.invincible_timer > 0:
            self.invincible_timer -= 1

    def draw(self, camera_x):
        if self.invincible_timer > 0 and (self.invincible_timer // 6) % 2 == 0:
            return

        r = self.rect.move(-camera_x, 0)

        # Ноги
        pygame.draw.rect(screen, (75, 45, 30), (r.x + 4, r.y + 45, 15, 13), border_radius=5)
        pygame.draw.rect(screen, (75, 45, 30), (r.x + 23, r.y + 45, 15, 13), border_radius=5)

        # Комбинезон
        pygame.draw.rect(screen, BLUE, (r.x + 7, r.y + 25, 28, 25), border_radius=7)
        pygame.draw.rect(screen, BLUE, (r.x + 3, r.y + 29, 9, 18), border_radius=4)
        pygame.draw.rect(screen, BLUE, (r.x + 30, r.y + 29, 9, 18), border_radius=4)

        # Голова
        pygame.draw.circle(screen, (255, 195, 145), (r.x + 21, r.y + 17), 17)

        # Волосы
        pygame.draw.arc(screen, (95, 50, 25), (r.x + 4, r.y + 2, 34, 32), math.pi, math.pi * 2, 7)

        # Кепка
        pygame.draw.ellipse(screen, RED, (r.x + 4, r.y - 2, 34, 16))
        if self.facing_right:
            pygame.draw.rect(screen, RED, (r.x + 22, r.y + 7, 18, 5), border_radius=3)
            pygame.draw.circle(screen, BLACK, (r.x + 28, r.y + 16), 3)
            pygame.draw.rect(screen, (85, 45, 25), (r.x + 30, r.y + 22, 9, 4), border_radius=2)
        else:
            pygame.draw.rect(screen, RED, (r.x + 2, r.y + 7, 18, 5), border_radius=3)
            pygame.draw.circle(screen, BLACK, (r.x + 14, r.y + 16), 3)
            pygame.draw.rect(screen, (85, 45, 25), (r.x + 3, r.y + 22, 9, 4), border_radius=2)

        # Пуговицы
        pygame.draw.circle(screen, GOLD, (r.x + 14, r.y + 32), 3)
        pygame.draw.circle(screen, GOLD, (r.x + 28, r.y + 32), 3)


# ============================================================
# УРОВЕНЬ
# ============================================================

def create_level():
    platforms = [
        Platform(0, 580, 650),
        Platform(730, 580, 420),
        Platform(1230, 580, 500),
        Platform(1810, 580, 540),
        Platform(2430, 580, 650),

        Platform(250, 470, 170, 30),
        Platform(520, 405, 140, 30),
        Platform(820, 470, 160, 30),
        Platform(1040, 390, 150, 30),
        Platform(1320, 455, 170, 30),
        Platform(1570, 370, 150, 30),
        Platform(1910, 465, 160, 30),
        Platform(2170, 390, 150, 30),
        Platform(2500, 450, 180, 30),
    ]

    coins = [
        Coin(300, 420), Coin(360, 420),
        Coin(560, 350), Coin(615, 350),
        Coin(850, 420), Coin(920, 420),
        Coin(1085, 340), Coin(1140, 340),
        Coin(1370, 405), Coin(1430, 405),
        Coin(1615, 320), Coin(1670, 320),
        Coin(1960, 415), Coin(2020, 415),
        Coin(2210, 340), Coin(2270, 340),
        Coin(2550, 400), Coin(2620, 400),
        Coin(2760, 520), Coin(2840, 520),
    ]

    enemies = [
        Enemy(470, 538, 430, 620),
        Enemy(850, 538, 750, 1110),
        Enemy(1350, 538, 1250, 1700),
        Enemy(1980, 538, 1830, 2320),
        Enemy(2600, 538, 2450, 2920),
    ]

    flag = Flag(2960, 580)
    return platforms, coins, enemies, flag


def reset_game():
    global player, platforms, coins, enemies, flag, camera_x, game_state
    player = Player()
    platforms, coins, enemies, flag = create_level()
    camera_x = 0
    game_state = "playing"


player, platforms, coins, enemies, flag = None, None, None, None, None
camera_x = 0
game_state = "playing"
reset_game()


# ============================================================
# ОСНОВНОЙ ЦИКЛ
# ============================================================

running = True

while running:
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                if game_state == "playing":
                    player.jump()

            if event.key == pygame.K_r:
                reset_game()
                pygame.mixer.music.play(-1)

            if event.key == pygame.K_ESCAPE:
                running = False

    keys = pygame.key.get_pressed()

    if game_state == "playing":
        player.handle_input(keys)
        player.update(platforms)

        for coin in coins:
            coin.update()
            if not coin.collected and player.rect.colliderect(coin.rect):
                coin.collected = True
                player.coins += 1
                coin_sound.play()

        for enemy in enemies:
            enemy.update()

            if enemy.alive and player.rect.colliderect(enemy.rect):
                falling_on_enemy = (
                    player.vel_y > 0
                    and player.rect.bottom - enemy.rect.top < 25
                    and player.rect.centery < enemy.rect.centery
                )

                if falling_on_enemy:
                    enemy.alive = False
                    player.vel_y = -10
                    coin_sound.play()
                else:
                    game_over = player.take_damage()
                    if game_over:
                        game_state = "game_over"
                        pygame.mixer.music.stop()

        if player.rect.top > HEIGHT + 100:
            game_over = player.take_damage()
            if game_over:
                game_state = "game_over"
                pygame.mixer.music.stop()

        if player.rect.colliderect(flag.rect):
            game_state = "win"
            pygame.mixer.music.stop()
            win_sound.play()

        target_camera = player.rect.centerx - WIDTH // 2
        target_camera = max(0, min(target_camera, 3080 - WIDTH))
        camera_x += (target_camera - camera_x) * 0.10

    draw_background(camera_x)

    for platform in platforms:
        platform.draw(camera_x)

    for coin in coins:
        coin.draw(camera_x)

    for enemy in enemies:
        enemy.draw(camera_x)

    flag.draw(camera_x)
    player.draw(camera_x)

    # Верхняя панель
    pygame.draw.rect(screen, (20, 25, 45), (0, 0, WIDTH, 62))
    pygame.draw.line(screen, GOLD, (0, 62), (WIDTH, 62), 3)

    draw_text(f"МОНЕТЫ: {player.coins}/{len(coins)}", font_small, GOLD, 25, 17)
    draw_text(f"ЖИЗНИ: {player.lives}", font_small, WHITE, 260, 17)
    draw_text("SUPER YULIA ADVENTURE", font_small, WHITE, 500, 17)
    draw_text("R — заново", font_small, (200, 210, 225), 825, 17)

    if game_state == "win":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 25, 40, 185))
        screen.blit(overlay, (0, 0))

        draw_text("УРОВЕНЬ ПРОЙДЕН!", font_big, GOLD, WIDTH // 2, 235, center=True)
        draw_text(
            f"Собрано монет: {player.coins} из {len(coins)}",
            font_medium,
            WHITE,
            WIDTH // 2,
            325,
            center=True,
        )
        draw_text("Нажми R, чтобы сыграть ещё раз", font_small, WHITE, WIDTH // 2, 390, center=True)

    elif game_state == "game_over":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((30, 10, 15, 200))
        screen.blit(overlay, (0, 0))

        draw_text("ИГРА ОКОНЧЕНА", font_big, RED, WIDTH // 2, 250, center=True)
        draw_text("Нажми R, чтобы начать заново", font_medium, WHITE, WIDTH // 2, 345, center=True)

    pygame.display.flip()

pygame.quit()
