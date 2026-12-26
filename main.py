
import pygame
import sys
import random
import json
import os
import math

try:
    import android
    from android.storage import app_storage_path
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False

# Flappy Bird – Scenic Edition
# No external image files are required. Background, clouds, mountains,
# pipes, ground, and bird animation are drawn with Pygame.

pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 1280, 720
# 60 FPS cap; if an older device struggles, set this to 30.
FPS = 60
# Android opens the game as a landscape app; pygame renders at this fixed
# resolution and the system scales it to the device screen.
if IS_ANDROID:
    SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
else:
    SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flappy Bird - Scenic Edition")
CLOCK = pygame.time.Clock()
if IS_ANDROID:
    SAVE_FILE = os.path.join(app_storage_path(), "save.json")
else:
    SAVE_FILE = "save.json"

# ---------------- COLORS ----------------
WHITE = (255, 255, 255)
BLACK = (24, 35, 52)
SKY_TOP = (54, 166, 245)
SKY_BOTTOM = (190, 235, 255)
GREEN = (56, 190, 61)
DARK_GREEN = (24, 120, 43)
YELLOW = (255, 215, 55)
RED = (246, 79, 78)
BLUE = (69, 145, 255)
BTN = (218, 65, 60)
GOLD = (255, 202, 55)

# ---------------- GAME CONSTANTS ----------------
GRAVITY = 0.48
JUMP = -8.6
PIPE_GAP = 205
PIPE_SPEED = 4.2
PIPE_WIDTH = 86
GROUND_HEIGHT = 58

font_title = pygame.font.SysFont("verdana", 64, bold=True)
font_big = pygame.font.SysFont("verdana", 48, bold=True)
font = pygame.font.SysFont("verdana", 25, bold=True)
font_small = pygame.font.SysFont("verdana", 18, bold=True)

BIRD_COLORS = [YELLOW, RED, BLUE]
BIRD_NAMES = ["Sunny", "Ruby", "Sky"]

# ---------------- SAVE SYSTEM ----------------
def save_game(score, bird_idx, best_score=None):
    """Save progress safely; score and selected bird persist between sessions."""
    if best_score is None:
        best_score = score
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    best_score = max(best_score, int(json.load(f).get("best", 0)))
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                pass
    data = {"score": int(score), "bird": int(bird_idx), "best": int(best_score)}
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass

def load_game():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "score": max(0, int(data.get("score", 0))),
                "bird": max(0, min(2, int(data.get("bird", 0)))),
                "best": max(0, int(data.get("best", 0))),
            }
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
    return {"score": 0, "bird": 0, "best": 0}

# ---------------- GRAPHICS HELPERS ----------------
def make_gradient_sky():
    # Build the gradient once; blitting a cached surface is much cheaper per frame.
    surface = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / max(1, HEIGHT - 1)
        color = tuple(int(SKY_TOP[i] * (1 - t) + SKY_BOTTOM[i] * t) for i in range(3))
        pygame.draw.line(surface, color, (0, y), (WIDTH, y))
    return surface

SKY_SURFACE = make_gradient_sky()
GAME_OVER_SHADE = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
GAME_OVER_SHADE.fill((12, 33, 56, 135))

def draw_gradient_sky():
    SCREEN.blit(SKY_SURFACE, (0, 0))

def draw_cloud(x, y, scale=1.0):
    cloud_color = (255, 255, 255)
    shade = (226, 244, 255)
    parts = [
        (x, y + 15 * scale, 48 * scale, 25 * scale),
        (x + 18 * scale, y, 38 * scale, 38 * scale),
        (x + 43 * scale, y + 7 * scale, 42 * scale, 32 * scale),
        (x + 66 * scale, y + 15 * scale, 35 * scale, 23 * scale),
    ]
    for cx, cy, w, h in parts:
        pygame.draw.ellipse(SCREEN, shade, (int(cx), int(cy + 5 * scale), int(w), int(h)))
        pygame.draw.ellipse(SCREEN, cloud_color, (int(cx), int(cy), int(w), int(h)))

def draw_mountain_layer(offset, base_y, color, peak_height, spacing=260):
    # Repeating triangular mountain silhouettes make a parallax-style landscape.
    start = -spacing - int(offset % spacing)
    x = start
    while x < WIDTH + spacing:
        peak_x = x + spacing * 0.48
        peak_y = base_y - random_height(peak_x, peak_height)
        points = [(x, base_y), (peak_x, peak_y), (x + spacing, base_y)]
        pygame.draw.polygon(SCREEN, color, points)
        # Simple sunlit snow/rock face on taller distant peaks
        if peak_height >= 180:
            snow = (226, 245, 255)
            pygame.draw.polygon(
                SCREEN, snow,
                [(peak_x, peak_y), (peak_x - spacing * 0.12, peak_y + peak_height * 0.30),
                 (peak_x - spacing * 0.015, peak_y + peak_height * 0.24),
                 (peak_x + spacing * 0.07, peak_y + peak_height * 0.32)]
            )
        x += spacing

def random_height(x, max_height):
    # Deterministic variation based on position so the skyline doesn't flicker.
    return max_height * (0.55 + 0.45 * abs(math.sin(x * 0.013 + 1.2)))

def draw_background(tick, include_ground=True):
    draw_gradient_sky()

    # Warm glowing sun
    sun_x, sun_y = WIDTH - 150, 112
    for radius, alpha_color in [(68, (255, 229, 126)), (56, (255, 237, 154)), (43, (255, 248, 190))]:
        pygame.draw.circle(SCREEN, alpha_color, (sun_x, sun_y), radius)
    pygame.draw.circle(SCREEN, (255, 255, 216), (sun_x - 8, sun_y - 8), 29)

    # Moving clouds
    for i in range(5):
        x = ((i * 310 - tick * (0.35 + i * 0.025)) % (WIDTH + 220)) - 110
        y = 72 + (i % 3) * 74
        draw_cloud(x, y, 0.78 + (i % 2) * 0.18)

    # Layered distant-to-near mountains
    draw_mountain_layer(tick * 0.15, 490, (144, 199, 226), 235, 280)
    draw_mountain_layer(tick * 0.30, 535, (83, 157, 197), 190, 260)
    draw_mountain_layer(tick * 0.48, 570, (57, 147, 105), 120, 240)

    # Rolling green hills
    pygame.draw.ellipse(SCREEN, (102, 190, 91), (-140, 510, 720, 220))
    pygame.draw.ellipse(SCREEN, (77, 173, 78), (330, 525, 650, 210))
    pygame.draw.ellipse(SCREEN, (54, 153, 66), (760, 515, 720, 230))

    if include_ground:
        draw_ground(tick)

def draw_ground(tick):
    y = HEIGHT - GROUND_HEIGHT
    pygame.draw.rect(SCREEN, (91, 57, 35), (0, y, WIDTH, GROUND_HEIGHT))
    pygame.draw.rect(SCREEN, (50, 169, 57), (0, y, WIDTH, 13))
    pygame.draw.rect(SCREEN, (125, 205, 74), (0, y, WIDTH, 5))
    # Scrolling soil texture
    offset = int(tick * 2.3) % 42
    for x in range(-42, WIDTH + 42, 42):
        xx = x - offset
        pygame.draw.polygon(SCREEN, (117, 76, 45), [(xx, y + 18), (xx + 18, y + 13), (xx + 34, y + 28), (xx + 12, y + 37)])
        pygame.draw.line(SCREEN, (150, 101, 61), (xx + 3, y + 43), (xx + 25, y + 43), 2)
    # Grass blades
    for x in range(-10, WIDTH + 20, 19):
        xx = x - (int(tick * 2.3) % 19)
        pygame.draw.line(SCREEN, (36, 132, 47), (xx, y + 5), (xx - 4, y - 2), 2)
        pygame.draw.line(SCREEN, (44, 145, 49), (xx + 4, y + 6), (xx + 8, y - 1), 2)

def draw_text_center(text, font_obj, color, center, shadow=True):
    if shadow:
        shadow_surf = font_obj.render(text, True, (20, 48, 74))
        SCREEN.blit(shadow_surf, (center[0] - shadow_surf.get_width() // 2 + 3,
                                  center[1] - shadow_surf.get_height() // 2 + 4))
    surf = font_obj.render(text, True, color)
    SCREEN.blit(surf, (center[0] - surf.get_width() // 2,
                       center[1] - surf.get_height() // 2))

def draw_button(rect, label, fill, text_color=WHITE):
    pygame.draw.rect(SCREEN, (25, 68, 95), rect.move(0, 5), border_radius=16)
    pygame.draw.rect(SCREEN, fill, rect, border_radius=16)
    pygame.draw.rect(SCREEN, tuple(min(255, c + 35) for c in fill), rect, 3, border_radius=16)
    pygame.draw.line(SCREEN, tuple(min(255, c + 55) for c in fill),
                     (rect.x + 18, rect.y + 7), (rect.right - 18, rect.y + 7), 3)
    label_surf = font.render(label, True, text_color)
    SCREEN.blit(label_surf, label_surf.get_rect(center=rect.center))

# ---------------- BIRD ----------------
class Bird:
    def __init__(self, color, x=210, y=None):
        self.x = x
        self.y = float(HEIGHT // 2 if y is None else y)
        self.vel = 0.0
        self.color = color
        self.w, self.h = 48, 36
        self.anim_tick = 0

    def jump(self):
        self.vel = JUMP

    def update(self):
        self.vel += GRAVITY
        self.y += self.vel
        self.anim_tick += 1

    def draw(self):
        # Wing flaps up and down, based on animation frame
        wing_offset = math.sin(self.anim_tick * 0.42) * 7
        x, y = int(self.x), int(self.y)
        # Soft shadow
        pygame.draw.ellipse(SCREEN, (47, 92, 83), (x + 5, y + 25, 38, 12))
        # Tail
        pygame.draw.polygon(SCREEN, tuple(max(0, c - 30) for c in self.color),
                            [(x + 4, y + 17), (x - 8, y + 10), (x - 4, y + 24)])
        # Body
        pygame.draw.ellipse(SCREEN, tuple(max(0, c - 30) for c in self.color),
                            (x, y + 2, self.w, self.h))
        pygame.draw.ellipse(SCREEN, self.color, (x + 2, y, self.w - 4, self.h - 5))
        # Belly highlight
        pygame.draw.ellipse(SCREEN, (255, 244, 190), (x + 17, y + 17, 22, 13))
        # Animated wing
        wing_y = int(y + 15 - wing_offset)
        pygame.draw.ellipse(SCREEN, tuple(max(0, c - 45) for c in self.color),
                            (x + 10, wing_y + 2, 23, 15))
        pygame.draw.ellipse(SCREEN, tuple(min(255, c + 15) for c in self.color),
                            (x + 11, wing_y, 21, 13))
        # Eye and beak
        pygame.draw.circle(SCREEN, WHITE, (x + 34, y + 11), 8)
        pygame.draw.circle(SCREEN, BLACK, (x + 37, y + 11), 3)
        pygame.draw.polygon(SCREEN, (255, 133, 43),
                            [(x + 43, y + 16), (x + 57, y + 20), (x + 43, y + 24)])
        pygame.draw.line(SCREEN, (218, 102, 28), (x + 45, y + 20), (x + 54, y + 20), 2)

    def rect(self):
        return pygame.Rect(int(self.x + 4), int(self.y + 4), self.w - 7, self.h - 8)

# ---------------- PIPE ----------------
class Pipe:
    def __init__(self, x):
        self.x = float(x)
        ceiling = 90
        floor = HEIGHT - GROUND_HEIGHT - 110
        self.top = random.randint(ceiling, floor - PIPE_GAP)
        self.bottom = self.top + PIPE_GAP
        self.passed = False

    def update(self):
        self.x -= PIPE_SPEED

    def draw_one(self, x, y, h, upside_down=False):
        rect = pygame.Rect(int(x), int(y), PIPE_WIDTH, int(h))
        pygame.draw.rect(SCREEN, (22, 111, 46), rect, border_radius=4)
        pygame.draw.rect(SCREEN, (58, 202, 65), (rect.x + 8, rect.y, 20, rect.height))
        pygame.draw.rect(SCREEN, (126, 232, 83), (rect.x + 30, rect.y, 8, rect.height))
        pygame.draw.rect(SCREEN, (21, 121, 42), (rect.right - 13, rect.y, 10, rect.height))
        pygame.draw.rect(SCREEN, (25, 128, 44), rect, 3, border_radius=4)
        cap_h = 25
        cap_y = rect.bottom - cap_h if upside_down else rect.y
        cap = pygame.Rect(rect.x - 7, cap_y, PIPE_WIDTH + 14, cap_h)
        pygame.draw.rect(SCREEN, (29, 139, 47), cap, border_radius=5)
        pygame.draw.rect(SCREEN, (78, 220, 72), (cap.x + 6, cap.y + 4, 20, cap.height - 8), border_radius=3)
        pygame.draw.rect(SCREEN, (17, 101, 36), cap, 3, border_radius=5)

    def draw(self):
        self.draw_one(self.x, 0, self.top, upside_down=True)
        self.draw_one(self.x, self.bottom, HEIGHT - GROUND_HEIGHT - self.bottom)

    def hit(self, bird):
        bird_rect = bird.rect()
        top_rect = pygame.Rect(int(self.x), 0, PIPE_WIDTH, self.top)
        bottom_rect = pygame.Rect(int(self.x), self.bottom, PIPE_WIDTH, HEIGHT - GROUND_HEIGHT - self.bottom)
        return bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect)

# ---------------- UI ----------------
def draw_back_button():
    rect = pygame.Rect(1080, 20, 170, 52)
    draw_button(rect, "BACK", BTN)
    return rect

def draw_hearts(lives):
    for i in range(3):
        color = RED if i < lives else (130, 143, 155)
        x = 34 + i * 43
        pygame.draw.circle(SCREEN, color, (x + 8, 37), 10)
        pygame.draw.circle(SCREEN, color, (x + 22, 37), 10)
        pygame.draw.polygon(SCREEN, color, [(x - 2, 40), (x + 32, 40), (x + 15, 60)])
        pygame.draw.circle(SCREEN, (255, 155, 151) if i < lives else (163, 170, 176), (x + 6, 33), 3)

# ---------------- MENU ----------------
def menu(best_score):
    buttons = [
        (pygame.Rect(WIDTH // 2 - 170, 265, 340, 58), "1. Start", (42, 177, 73), "start"),
        (pygame.Rect(WIDTH // 2 - 170, 337, 340, 58), "2. New Game", (43, 120, 224), "new"),
        (pygame.Rect(WIDTH // 2 - 170, 409, 340, 58), "3. Continue", (235, 145, 36), "continue"),
        (pygame.Rect(WIDTH // 2 - 170, 481, 340, 58), "4. Select Bird", (137, 76, 222), "bird"),
    ]
    tick = 0
    while True:
        CLOCK.tick(FPS)
        tick += 1
        draw_background(tick)
        # translucent title panel
        panel = pygame.Surface((570, 150), pygame.SRCALPHA)
        panel.fill((255, 255, 255, 90))
        SCREEN.blit(panel, (WIDTH // 2 - 285, 78))
        draw_text_center("FLAPPY BIRD", font_title, (255, 195, 37), (WIDTH // 2, 128))
        draw_text_center("SCENIC EDITION", font_small, (255, 255, 255), (WIDTH // 2, 190))
        draw_text_center(f"BEST SCORE: {best_score}", font_small, WHITE, (WIDTH // 2, 228), False)

        for rect, label, color, _ in buttons:
            draw_button(rect, label, color)

        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_1, pygame.K_RETURN, pygame.K_SPACE):
                    return "start"
                if e.key == pygame.K_2:
                    return "new"
                if e.key == pygame.K_3:
                    return "continue"
                if e.key == pygame.K_4:
                    return "bird"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for rect, _, _, choice in buttons:
                    if rect.collidepoint(e.pos):
                        return choice

# ---------------- BIRD SELECT ----------------
def bird_select(current_idx, tick_start=0):
    idx = current_idx
    tick = tick_start
    left = pygame.Rect(WIDTH // 2 - 190, 380, 70, 60)
    right = pygame.Rect(WIDTH // 2 + 120, 380, 70, 60)
    choose = pygame.Rect(WIDTH // 2 - 155, 490, 310, 58)
    while True:
        CLOCK.tick(FPS)
        tick += 1
        draw_background(tick)
        draw_text_center("SELECT BIRD", font_big, WHITE, (WIDTH // 2, 130))
        pygame.draw.rect(SCREEN, (255, 255, 255, 70), (WIDTH // 2 - 300, 190, 600, 260), border_radius=25)
        preview = Bird(BIRD_COLORS[idx], WIDTH // 2 - 24, 270)
        preview.anim_tick = tick
        preview.draw()
        draw_text_center(BIRD_NAMES[idx], font, WHITE, (WIDTH // 2, 340))
        draw_button(left, "<", (42, 120, 224))
        draw_button(right, ">", (42, 120, 224))
        draw_button(choose, "SELECT / ENTER", (42, 177, 73))
        draw_text_center("Use LEFT / RIGHT to preview", font_small, WHITE, (WIDTH // 2, 570), False)
        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_LEFT:
                    idx = (idx - 1) % len(BIRD_COLORS)
                elif e.key == pygame.K_RIGHT:
                    idx = (idx + 1) % len(BIRD_COLORS)
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return idx
                elif e.key == pygame.K_ESCAPE:
                    return current_idx
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if left.collidepoint(e.pos):
                    idx = (idx - 1) % len(BIRD_COLORS)
                elif right.collidepoint(e.pos):
                    idx = (idx + 1) % len(BIRD_COLORS)
                elif choose.collidepoint(e.pos):
                    return idx

# ---------------- GAME ----------------
def game(start_score, bird_idx, best_score):
    bird = Bird(BIRD_COLORS[bird_idx])
    pipes = [Pipe(WIDTH + 180)]
    score = max(0, start_score)
    lives = 3
    tick = 0
    back_rect = pygame.Rect(1080, 20, 170, 52)
    invulnerable = 0

    def reset_after_hit():
        nonlocal pipes, invulnerable
        bird.y = HEIGHT // 2
        bird.vel = 0
        pipes = [Pipe(WIDTH + 220)]
        invulnerable = 70

    while True:
        CLOCK.tick(FPS)
        tick += 1
        mouse = pygame.mouse.get_pos()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                save_game(score, bird_idx, max(best_score, score))
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_SPACE, pygame.K_UP):
                    bird.jump()
                elif e.key == pygame.K_ESCAPE:
                    save_game(score, bird_idx, max(best_score, score))
                    return score, max(best_score, score), "back"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if back_rect.collidepoint(mouse):
                    save_game(score, bird_idx, max(best_score, score))
                    return score, max(best_score, score), "back"
                else:
                    bird.jump()

        bird.update()
        if invulnerable > 0:
            invulnerable -= 1

        collided = False
        for p in pipes:
            p.update()
            if invulnerable == 0 and p.hit(bird):
                collided = True
                break
            if not p.passed and p.x + PIPE_WIDTH < bird.x:
                score += 1
                p.passed = True

        if collided:
            lives -= 1
            if lives <= 0:
                save_game(0, bird_idx, max(best_score, score))
                return score, max(best_score, score), "gameover"
            reset_after_hit()

        pipes = [p for p in pipes if p.x > -PIPE_WIDTH - 30]
        if pipes and pipes[-1].x < WIDTH - 390:
            pipes.append(Pipe(WIDTH + 80))

        floor_y = HEIGHT - GROUND_HEIGHT
        if invulnerable == 0 and (bird.y < 0 or bird.y + bird.h > floor_y):
            lives -= 1
            if lives <= 0:
                save_game(0, bird_idx, max(best_score, score))
                return score, max(best_score, score), "gameover"
            reset_after_hit()

        draw_background(tick)
        for p in pipes:
            p.draw()

        # Brief blink after losing a life
        if invulnerable == 0 or (invulnerable // 5) % 2 == 0:
            bird.draw()

        draw_hearts(lives)
        score_box = pygame.Rect(WIDTH // 2 - 70, 18, 140, 60)
        pygame.draw.rect(SCREEN, (255, 255, 255), score_box, border_radius=18)
        pygame.draw.rect(SCREEN, (47, 110, 149), score_box, 3, border_radius=18)
        draw_text_center(str(score), font_big, BLACK, score_box.center, False)
        draw_back_button()

        if tick < 150:
            draw_text_center("SPACE / UP / TAP TO FLAP", font_small, WHITE, (WIDTH // 2, HEIGHT - 95), False)

        pygame.display.flip()

# ---------------- GAME OVER ----------------
def game_over(score, best_score):
    tick = 0
    retry = pygame.Rect(WIDTH // 2 - 170, 390, 340, 60)
    back = pygame.Rect(WIDTH // 2 - 170, 465, 340, 60)
    while True:
        CLOCK.tick(FPS)
        tick += 1
        draw_background(tick)
        # Reuse a prebuilt dim overlay instead of allocating a new surface each frame.
        SCREEN.blit(GAME_OVER_SHADE, (0, 0))
        draw_text_center("GAME OVER", font_title, (255, 220, 80), (WIDTH // 2, 210))
        draw_text_center(f"SCORE: {score}", font_big, WHITE, (WIDTH // 2, 290))
        draw_text_center(f"BEST: {best_score}", font, WHITE, (WIDTH // 2, 340))
        draw_button(retry, "PLAY AGAIN", (42, 177, 73))
        draw_button(back, "MAIN MENU", BTN)
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "retry"
                if e.key == pygame.K_ESCAPE:
                    return "menu"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if retry.collidepoint(e.pos):
                    return "retry"
                if back.collidepoint(e.pos):
                    return "menu"


# ---------------- SPLASH SCREEN ----------------
def splash_screen():
    """Animated opening screen shown before the main menu."""
    tick = 0
    start_time = pygame.time.get_ticks()
    while True:
        CLOCK.tick(FPS)
        tick += 1
        elapsed = (pygame.time.get_ticks() - start_time) / 1000.0

        draw_background(tick * 0.65)

        # Soft translucent title panel
        panel = pygame.Surface((850, 280), pygame.SRCALPHA)
        panel.fill((10, 49, 83, 95))
        SCREEN.blit(panel, (WIDTH // 2 - 425, 115))
        pygame.draw.rect(SCREEN, (255, 255, 255), (WIDTH // 2 - 425, 115, 850, 280),
                         width=3, border_radius=32)

        # Decorative sparkles
        for i in range(18):
            sx = int((i * 97 + tick * (0.4 + (i % 3) * 0.2)) % WIDTH)
            sy = 80 + (i * 53) % 440
            r = 2 + (i % 3)
            pygame.draw.circle(SCREEN, (255, 255, 220), (sx, sy), r)

        # Animated bird badge
        badge_x, badge_y = WIDTH // 2 - 30, 180 + int(math.sin(tick * 0.07) * 8)
        pygame.draw.circle(SCREEN, (255, 255, 255), (badge_x, badge_y), 54)
        pygame.draw.circle(SCREEN, GOLD, (badge_x, badge_y), 48, 4)
        logo_bird = Bird(YELLOW, badge_x - 24, badge_y - 18)
        logo_bird.anim_tick = tick
        logo_bird.draw()

        # Large title with layered shadow
        draw_text_center("FLAPPY BIRD", font_title, (255, 205, 45),
                         (WIDTH // 2, 278))
        draw_text_center("SCENIC EDITION", font, WHITE,
                         (WIDTH // 2, 342))

        # Pulsing start hint
        if int(elapsed * 2) % 2 == 0:
            draw_text_center("PRESS ENTER OR TAP TO START", font_small, WHITE,
                             (WIDTH // 2, 455), False)

        # Developer credit anchored at the bottom
        pygame.draw.rect(SCREEN, (12, 45, 64), (0, HEIGHT - 48, WIDTH, 48))
        pygame.draw.line(SCREEN, (255, 205, 45), (0, HEIGHT - 48),
                         (WIDTH, HEIGHT - 48), 2)
        draw_text_center("DEVELOPED BY AYUSH PRATAP", font_small, WHITE,
                         (WIDTH // 2, HEIGHT - 24), False)

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    return
            if e.type == pygame.MOUSEBUTTONDOWN:
                return

# ---------------- MAIN ----------------
def main():
    splash_screen()
    data = load_game()
    bird_idx = data["bird"]
    saved_score = data["score"]
    best_score = data["best"]

    while True:
        choice = menu(best_score)
        if choice == "bird":
            bird_idx = bird_select(bird_idx)
            save_game(saved_score, bird_idx, best_score)
        elif choice == "new":
            saved_score = 0
            saved_score, best_score, result = game(0, bird_idx, best_score)
            if result == "gameover":
                action = game_over(saved_score, best_score)
                if action == "retry":
                    saved_score, best_score, result = game(0, bird_idx, best_score)
        elif choice == "continue":
            saved_score, best_score, result = game(saved_score, bird_idx, best_score)
            if result == "gameover":
                action = game_over(saved_score, best_score)
                if action == "retry":
                    saved_score, best_score, result = game(0, bird_idx, best_score)
        else:
            saved_score, best_score, result = game(0, bird_idx, best_score)
            if result == "gameover":
                action = game_over(saved_score, best_score)
                if action == "retry":
                    saved_score, best_score, result = game(0, bird_idx, best_score)

        save_game(saved_score, bird_idx, best_score)

if __name__ == "__main__":
    main()
