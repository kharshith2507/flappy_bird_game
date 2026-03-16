import sys
import random
import os
import asyncio
import math

import pygame

pygame.init()

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

WIDTH        = 400
HEIGHT       = 600
GROUND_H     = 100

GRAVITY       = 0.35
JUMP_STRENGTH = -7
MAX_FALL      = 10

GROUND_SPEED  = 3
PIPE_GAP      = 170
PIPE_SPEED    = 3
BIRD_X        = 80

DAY_LENGTH    = 2000

SCORE_MILESTONE = 5
SPEED_STEP      = 0.4
MAX_SPEED       = 7.0

SHAKE_FRAMES    = 18
SHAKE_MAGNITUDE = 7

SQUASH_FRAMES   = 6
LAND_SQUASH_F   = 8

# ─────────────────────────────────────────────
# SCREEN
# ─────────────────────────────────────────────

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flappy Bird")
clock  = pygame.time.Clock()

# ─────────────────────────────────────────────
# LOAD HELPERS
# ─────────────────────────────────────────────

def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except FileNotFoundError:
        print(f"WARNING: Missing sound: {path}")
        return None

# ─────────────────────────────────────────────
# PROCEDURAL BACKGROUND
# ─────────────────────────────────────────────

def make_background():
    """Sky gradient with clouds drawn in code."""
    surf = pygame.Surface((WIDTH, HEIGHT))
    # Sky gradient — light blue top to warm horizon
    for y in range(HEIGHT - GROUND_H):
        t = y / (HEIGHT - GROUND_H)
        r = int(112 + (180 - 112) * t)
        g = int(197 + (220 - 197) * t)
        b = int(255 + (200 - 255) * t)
        pygame.draw.line(surf, (r, g, b), (0, y), (WIDTH, y))
    # Distant hills
    hill_color = (120, 190, 120)
    hill_pts = [(0, HEIGHT - GROUND_H),
                (0, HEIGHT - GROUND_H - 40),
                (60, HEIGHT - GROUND_H - 80),
                (130, HEIGHT - GROUND_H - 50),
                (200, HEIGHT - GROUND_H - 90),
                (280, HEIGHT - GROUND_H - 55),
                (340, HEIGHT - GROUND_H - 85),
                (400, HEIGHT - GROUND_H - 45),
                (WIDTH, HEIGHT - GROUND_H - 60),
                (WIDTH, HEIGHT - GROUND_H)]
    pygame.draw.polygon(surf, hill_color, hill_pts)
    # Clouds
    cloud_data = [(60,80,50),(160,50,40),(280,90,45),(340,60,35),(80,140,30)]
    for (cx, cy, r) in cloud_data:
        for dx, dy, cr in [(-r//2,0,r),(0,-r//3,int(r*0.8)),(r//2,0,r),(0,r//4,int(r*0.7))]:
            pygame.draw.circle(surf, (245, 248, 255), (cx+dx, cy+dy), cr)
    return surf

bg = make_background()

# ─────────────────────────────────────────────
# PROCEDURAL GROUND
# ─────────────────────────────────────────────

def make_ground():
    """Tiled ground strip with grass top and dirt body."""
    surf = pygame.Surface((WIDTH * 2, GROUND_H))
    # Dirt base
    surf.fill((180, 130, 70))
    # Darker dirt streaks
    for x in range(0, WIDTH * 2, 20):
        pygame.draw.line(surf, (155, 105, 50), (x, 10), (x + 10, GROUND_H), 2)
    # Grass strip on top
    pygame.draw.rect(surf, (80, 170, 60), (0, 0, WIDTH * 2, 14))
    pygame.draw.rect(surf, (60, 145, 45), (0, 12, WIDTH * 2, 4))
    # Grass tufts
    for x in range(4, WIDTH * 2, 12):
        h = random.randint(3, 8)
        pygame.draw.line(surf, (50, 160, 40), (x, 14), (x - 2, 14 - h), 1)
        pygame.draw.line(surf, (70, 180, 50), (x + 2, 14), (x + 4, 14 - h + 1), 1)
    return surf

ground_img = make_ground()

# ─────────────────────────────────────────────
# PROCEDURAL PIPE
# ─────────────────────────────────────────────

PIPE_W = 70
PIPE_H = 400
CAP_H  = 26   # height of the pipe cap

def make_pipe():
    """Rich green pipe with layered shading and a gold cap."""
    surf = pygame.Surface((PIPE_W, PIPE_H), pygame.SRCALPHA)

    # ── Body: deep emerald green with cylindrical shading ──
    # Base body
    pygame.draw.rect(surf, (34, 139, 60),  (6, 0, PIPE_W - 12, PIPE_H))
    # Far-left edge shadow (gives round tube illusion)
    pygame.draw.rect(surf, (18,  85, 35),  (6,  0, 5,  PIPE_H))
    # Bright highlight strip (light catching left curve)
    pygame.draw.rect(surf, (80, 200, 100), (12, 0, 8,  PIPE_H))
    pygame.draw.rect(surf, (55, 170,  75), (20, 0, 6,  PIPE_H))
    # Mid tone
    pygame.draw.rect(surf, (34, 139, 60),  (26, 0, PIPE_W - 42, PIPE_H))
    # Right shadow (dark edge of cylinder)
    pygame.draw.rect(surf, (20, 100, 42),  (PIPE_W - 20, 0, 6,  PIPE_H))
    pygame.draw.rect(surf, (12,  60, 28),  (PIPE_W - 14, 0, 8,  PIPE_H))

    # ── Gold cap ──
    GOLD_FACE   = (212, 175,  55)   # rich gold
    GOLD_LIGHT  = (255, 223, 100)   # highlight
    GOLD_SHADOW = (140, 100,  20)   # dark underside
    GOLD_EDGE   = (100,  70,  10)   # outline

    cy = PIPE_H - CAP_H   # top of cap

    # Cap base fill
    pygame.draw.rect(surf, GOLD_FACE,   (0,      cy,          PIPE_W,     CAP_H))
    # Top edge bright line (light hitting the top rim)
    pygame.draw.rect(surf, GOLD_LIGHT,  (0,      cy,          PIPE_W,     4))
    # Left highlight strip
    pygame.draw.rect(surf, GOLD_LIGHT,  (2,      cy + 4,      10,         CAP_H - 6))
    # Right shadow strip
    pygame.draw.rect(surf, GOLD_SHADOW, (PIPE_W - 14, cy + 4, 12,         CAP_H - 6))
    # Bottom edge dark line
    pygame.draw.rect(surf, GOLD_SHADOW, (0,      PIPE_H - 4,  PIPE_W,     4))
    # Outer outline
    pygame.draw.rect(surf, GOLD_EDGE,   (0,      cy,          PIPE_W,     CAP_H), 1)
    # Separation line between body and cap
    pygame.draw.line(surf, GOLD_EDGE,   (0, cy), (PIPE_W, cy), 2)

    return surf

_pipe_bottom = make_pipe()
_pipe_top    = pygame.transform.flip(_pipe_bottom, False, True)

day_night_overlay = pygame.Surface((WIDTH, HEIGHT))
day_night_overlay.fill((0, 0, 40))

# ─────────────────────────────────────────────
# SOUNDS
# ─────────────────────────────────────────────

flap_sound  = load_sound("assets/sounds/flap.wav")
hit_sound   = load_sound("assets/sounds/hit.wav")
point_sound = load_sound("assets/sounds/point.wav")

try:
    pygame.mixer.music.load("assets/music/music.mp3")
    pygame.mixer.music.play(-1)
except Exception:
    print("WARNING: Background music not found, continuing without it.")

# ─────────────────────────────────────────────
# FONTS
# ─────────────────────────────────────────────

font       = pygame.font.SysFont(None, 40)
small_font = pygame.font.SysFont(None, 28)

# ─────────────────────────────────────────────
# HIGHSCORE
# ─────────────────────────────────────────────

os.makedirs("data", exist_ok=True)
HIGHSCORE_FILE = "data/highscore.txt"

def load_highscore():
    try:
        with open(HIGHSCORE_FILE) as f:
            return int(f.read().strip())
    except Exception:
        return 0

def save_highscore(v):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(v))
    except Exception:
        pass

highscore = load_highscore()

# ─────────────────────────────────────────────
# PARTICLE SYSTEM
# ─────────────────────────────────────────────

class Particle:
    __slots__ = ("x","y","vx","vy","radius","color","alpha","life","max_life","gravity")

    def __init__(self, x, y, vx, vy, radius, color, life, gravity=0.15):
        self.x, self.y   = float(x), float(y)
        self.vx, self.vy = vx, vy
        self.radius      = radius
        self.color       = color
        self.life        = life
        self.max_life    = life
        self.alpha       = 255
        self.gravity     = gravity

    def update(self):
        self.vy  += self.gravity
        self.x   += self.vx
        self.y   += self.vy
        self.life -= 1
        self.alpha = int(255 * (self.life / self.max_life))
        return self.life > 0

    def draw(self, surf):
        if self.alpha <= 0 or self.radius < 1:
            return
        s = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, self.alpha), (self.radius, self.radius), self.radius)
        surf.blit(s, (int(self.x - self.radius), int(self.y - self.radius)))


class TextParticle:
    __slots__ = ("x","y","vy","life","max_life","text","font")

    def __init__(self, x, y, text, fnt):
        self.x, self.y = float(x), float(y)
        self.vy        = -1.8
        self.life      = 50
        self.max_life  = 50
        self.text      = text
        self.font      = fnt

    def update(self):
        self.y   += self.vy
        self.vy  *= 0.96
        self.life -= 1
        return self.life > 0

    def draw(self, surf):
        alpha = int(255 * (self.life / self.max_life))
        s = self.font.render(self.text, True, (255, 240, 80))
        s.set_alpha(alpha)
        surf.blit(s, (int(self.x - s.get_width() // 2), int(self.y)))


particles      = []
text_particles = []

def spawn_flap_particles(x, y):
    for _ in range(5):
        angle = random.uniform(150, 210)
        speed = random.uniform(1.5, 3.5)
        vx = math.cos(math.radians(angle)) * speed
        vy = math.sin(math.radians(angle)) * speed
        color = random.choice([(255,220,80),(255,255,180),(255,200,50)])
        particles.append(Particle(x, y, vx, vy, random.randint(3,6), color, random.randint(12,22), gravity=0.05))

def spawn_score_particles(x, y):
    for _ in range(14):
        angle = random.uniform(0, 360)
        speed = random.uniform(2, 5)
        vx = math.cos(math.radians(angle)) * speed
        vy = math.sin(math.radians(angle)) * speed
        color = random.choice([(255,215,0),(255,255,100),(255,180,0),(200,255,100)])
        particles.append(Particle(x, y, vx, vy, random.randint(4,8), color, random.randint(25,45)))
    text_particles.append(TextParticle(x, y - 20, "+1", small_font))

def spawn_death_particles(x, y):
    for _ in range(30):
        angle = random.uniform(0, 360)
        speed = random.uniform(2, 8)
        vx = math.cos(math.radians(angle)) * speed
        vy = math.sin(math.radians(angle)) * speed
        color = random.choice([(255,80,0),(255,160,0),(255,60,60),(255,220,50)])
        r = random.randint(4, 10)
        particles.append(Particle(x + 25, y + 17, vx, vy, r, color, random.randint(30,60), gravity=0.25))

def spawn_trail_particle(x, y, vel):
    if vel < -2:
        life = min(12, int(abs(vel) * 1.5))
        particles.append(Particle(x + 25, y + 17,
                                   random.uniform(-0.5,0.5),
                                   random.uniform(-0.2,0.2),
                                   4, (180, 230, 255), life, gravity=0.0))

def update_particles():
    global particles, text_particles
    particles      = [p for p in particles      if p.update()]
    text_particles = [p for p in text_particles if p.update()]

def draw_particles(surf):
    for p in particles:
        p.draw(surf)
    for p in text_particles:
        p.draw(surf)

# ─────────────────────────────────────────────
# PIPE FLASH
# ─────────────────────────────────────────────

pipe_flash = {}

def flash_pipe(idx, frames=8):
    pipe_flash[idx] = frames

def update_pipe_flashes():
    for k in list(pipe_flash):
        pipe_flash[k] -= 1
        if pipe_flash[k] <= 0:
            del pipe_flash[k]

# ─────────────────────────────────────────────
# SCORE POP
# ─────────────────────────────────────────────

score_pop_timer = 0
SCORE_POP_FRAMES = 18

def trigger_score_pop():
    global score_pop_timer
    score_pop_timer = SCORE_POP_FRAMES

def update_score_pop():
    global score_pop_timer
    if score_pop_timer > 0:
        score_pop_timer -= 1

def draw_score():
    t    = score_pop_timer / SCORE_POP_FRAMES
    size = int(40 + 28 * math.sin(t * math.pi))
    fnt  = pygame.font.SysFont(None, max(40, size))
    text = fnt.render(str(score), True, (255, 255, 255))
    screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 40))

# ─────────────────────────────────────────────
# SQUASH / STRETCH
# ─────────────────────────────────────────────

squash_timer = 0

def trigger_flap_squash():
    global squash_timer
    squash_timer = SQUASH_FRAMES

def trigger_land_squash():
    global squash_timer
    squash_timer = -LAND_SQUASH_F

def update_squash():
    global squash_timer
    if squash_timer > 0:
        squash_timer -= 1
    elif squash_timer < 0:
        squash_timer += 1

def get_bird_scale():
    if squash_timer > 0:
        t  = squash_timer / SQUASH_FRAMES
        return 1.0 + 0.25 * t, 1.0 - 0.20 * t
    elif squash_timer < 0:
        t  = abs(squash_timer) / LAND_SQUASH_F
        return 1.0 - 0.18 * t, 1.0 + 0.22 * t
    return 1.0, 1.0

# ─────────────────────────────────────────────
# BLINK SYSTEM
# ─────────────────────────────────────────────

blink_timer   = 0
is_blinking   = False

def update_blink():
    global blink_timer, is_blinking
    blink_timer += 1
    if blink_timer == 180:
        is_blinking = True
    if blink_timer >= 186:
        is_blinking = False
        blink_timer = 0

# ─────────────────────────────────────────────
# PROCEDURAL CAT DRAW
# ─────────────────────────────────────────────

# Cat colours
CAT_BODY    = (230, 200, 160)   # warm tan
CAT_STRIPE  = (190, 155, 110)   # darker stripe
CAT_BELLY   = (255, 240, 210)   # pale belly
CAT_EAR_IN  = (255, 180, 180)   # pink inner ear
CAT_NOSE    = (255, 140, 160)   # pink nose
CAT_TAIL    = (210, 175, 130)   # slightly darker tail
CAT_OUTLINE = (160, 120,  80)   # dark outline

_CAT_W, _CAT_H = 80, 80
_cat_surf = pygame.Surface((_CAT_W, _CAT_H), pygame.SRCALPHA)

def _draw_ellipse_alpha(surf, color, rect):
    """Draw an SRCALPHA ellipse onto surf."""
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.ellipse(s, color, (0, 0, rect[2], rect[3]))
    surf.blit(s, (rect[0], rect[1]))

def draw_bird(x, y, rot, wing_phase, vel):
    """Draw a cartoon flying cat — replaces the bird."""
    sx, sy = get_bird_scale()

    _cat_surf.fill((0, 0, 0, 0))

    cx, cy = _CAT_W // 2 + 2, _CAT_H // 2 + 2

    bw = int(30 * sx)
    bh = int(22 * sy)

    # ── Tail (drawn first so body covers base) ──
    # Tail curves up/down with wing_phase for a swishing effect
    tail_sway = int(math.sin(wing_phase * 0.6) * 7)
    tail_pts = [
        (cx - bw // 2 + 2,  cy + 2),
        (cx - bw // 2 - 8,  cy + 4 + tail_sway),
        (cx - bw // 2 - 14, cy - 2 + tail_sway),
        (cx - bw // 2 - 10, cy - 7 + tail_sway),
        (cx - bw // 2 - 4,  cy - 4 + tail_sway),
        (cx - bw // 2,      cy + 1),
    ]
    pygame.draw.polygon(_cat_surf, CAT_TAIL, tail_pts)
    pygame.draw.polygon(_cat_surf, CAT_OUTLINE, tail_pts, 1)

    # ── Body ──
    body_rect = (cx - bw // 2, cy - bh // 2, bw, bh)
    pygame.draw.ellipse(_cat_surf, CAT_BODY, body_rect)
    pygame.draw.ellipse(_cat_surf, CAT_OUTLINE, body_rect, 1)

    # Belly patch
    belly_rect = (cx - bw // 4, cy - bh // 6, bw // 2, int(bh * 0.7))
    _draw_ellipse_alpha(_cat_surf, (*CAT_BELLY, 200), belly_rect)

    # Tabby stripes on body (3 curved lines)
    for i, ox2 in enumerate([-6, 0, 6]):
        stripe_x = cx + ox2
        pygame.draw.arc(_cat_surf, CAT_STRIPE,
                        (stripe_x - 3, cy - bh // 2 + 2, 6, bh - 4),
                        math.pi * 0.1, math.pi * 0.9, 2)

    # ── Head ──
    hw = int(20 * sx)
    hh = int(18 * sy)
    hx = cx + bw // 2 - 4
    hy = cy - hh // 2 - 2
    head_rect = (hx - hw // 2, hy, hw, hh)
    pygame.draw.ellipse(_cat_surf, CAT_BODY, head_rect)
    pygame.draw.ellipse(_cat_surf, CAT_OUTLINE, head_rect, 1)

    # ── Ears (triangles on top of head) ──
    ear_l = [
        (hx - 6,      hy + 3),
        (hx - 11,     hy - 9),
        (hx - 1,      hy - 1),
    ]
    ear_r = [
        (hx + 4,      hy + 3),
        (hx + 9,      hy - 9),
        (hx - 1,      hy - 1),
    ]
    for ear in (ear_l, ear_r):
        pygame.draw.polygon(_cat_surf, CAT_BODY, ear)
        pygame.draw.polygon(_cat_surf, CAT_OUTLINE, ear, 1)
    # Inner ear pink
    ear_l_in = [(p[0]+2, p[1]+3) for p in ear_l]
    ear_r_in = [(p[0]-2, p[1]+3) for p in ear_r]
    for ear_in in (ear_l_in, ear_r_in):
        pygame.draw.polygon(_cat_surf, CAT_EAR_IN, ear_in)

    # ── Eyes ──
    ex  = hx + 4
    ey  = hy + hh // 2 - 1
    ex2 = hx - 4

    pupil_dy = int(max(-2, min(2, vel * 0.3)))

    for eye_x in (ex, ex2):
        # White
        pygame.draw.circle(_cat_surf, (255, 255, 255), (eye_x, ey), 4)
        if is_blinking:
            # Closed — curved line
            pygame.draw.arc(_cat_surf, CAT_OUTLINE,
                            (eye_x - 4, ey - 2, 8, 5),
                            0, math.pi, 2)
        else:
            # Vertical slit pupil (cat-like)
            pupil_rect = (eye_x - 1, ey - 3 + pupil_dy, 3, 6)
            pygame.draw.ellipse(_cat_surf, (30, 20, 40), pupil_rect)
            # Catchlight
            pygame.draw.circle(_cat_surf, (255, 255, 255),
                               (eye_x + 1, ey - 1 + pupil_dy), 1)
        pygame.draw.circle(_cat_surf, CAT_OUTLINE, (eye_x, ey), 4, 1)

    # ── Nose ──
    nose_pts = [
        (hx + 7,     ey + 3),
        (hx + 10,    ey + 5),
        (hx + 7,     ey + 7),
    ]
    pygame.draw.polygon(_cat_surf, CAT_NOSE, nose_pts)

    # ── Whiskers ──
    for wy_off in (-1, 2, 5):
        # Left whiskers
        pygame.draw.line(_cat_surf, CAT_OUTLINE,
                         (hx + 6,  ey + 3 + wy_off),
                         (hx - 5,  ey + 2 + wy_off), 1)
        # Right whiskers
        pygame.draw.line(_cat_surf, CAT_OUTLINE,
                         (hx + 8,  ey + 3 + wy_off),
                         (hx + 18, ey + 2 + wy_off), 1)

    # ── Paws (little legs tucked under, bob with wing_phase) ──
    paw_bob = int(math.sin(wing_phase) * 3)
    for px_off in (-6, 6):
        paw_rect = (cx + px_off - 5, cy + bh // 2 - 4 + paw_bob, 10, 7)
        pygame.draw.ellipse(_cat_surf, CAT_BODY, paw_rect)
        pygame.draw.ellipse(_cat_surf, CAT_OUTLINE, paw_rect, 1)

    # ── Cheek blush ──
    for bx_off in (2, -8):
        blush = pygame.Surface((9, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(blush, (255, 160, 160, 80), (0, 0, 9, 6))
        _cat_surf.blit(blush, (hx + bx_off, ey + 4))

    # ── Rotate and blit ──
    rotated = pygame.transform.rotate(_cat_surf, rot)
    draw_x = x + 25 - rotated.get_width()  // 2
    draw_y = y + 17 - rotated.get_height() // 2
    screen.blit(rotated, (draw_x, draw_y))

# ─────────────────────────────────────────────
# GAME STATE
# ─────────────────────────────────────────────

bird_y          = 300
velocity        = 0
rotation        = 0
bird_frame      = 0
animation_timer = 0
prev_velocity   = 0
wing_phase      = 0.0    # continuous wing angle for sine flap

ground_x        = 0
pipes           = []
pipe_timer      = 0
score           = 0
day_time        = 0

shake_timer     = 0
current_speed   = float(PIPE_SPEED)

# ─────────────────────────────────────────────
# GAME LOGIC
# ─────────────────────────────────────────────

def get_current_speed():
    extra = (score // SCORE_MILESTONE) * SPEED_STEP
    return min(PIPE_SPEED + extra, MAX_SPEED)

def reset_game():
    global bird_y, velocity, pipes, score, pipe_timer, ground_x
    global rotation, bird_frame, animation_timer, shake_timer
    global current_speed, squash_timer, prev_velocity
    global particles, text_particles, pipe_flash
    bird_y = 300; velocity = 0; rotation = 0
    bird_frame = 0; animation_timer = 0
    shake_timer = 0; squash_timer = 0; prev_velocity = 0
    wing_phase = 0.0
    current_speed = float(PIPE_SPEED)
    pipes.clear(); score = 0; pipe_timer = 0; ground_x = 0
    particles.clear(); text_particles.clear(); pipe_flash.clear()

def create_pipe():
    height = random.randint(120, 380)
    pipes.append({"x": WIDTH, "height": height, "passed": False})

def update_pipes():
    global score, current_speed
    current_speed = get_current_speed()
    for i, pipe in enumerate(pipes):
        pipe["x"] -= current_speed
        if not pipe["passed"] and pipe["x"] < BIRD_X:
            pipe["passed"] = True
            score += 1
            trigger_score_pop()
            flash_pipe(i)
            spawn_score_particles(pipe["x"] + 35, pipe["height"] + PIPE_GAP // 2)
            if point_sound: point_sound.play()
    if pipes and pipes[0]["x"] < -70:
        pipes.pop(0)

def update_ground():
    global ground_x
    ground_x -= current_speed
    if ground_x <= -WIDTH:
        ground_x = 0

def update_day_night():
    global day_time
    day_time = (day_time + 1) % DAY_LENGTH

def check_collision():
    bird_rect = pygame.Rect(BIRD_X + 5, bird_y + 5, 40, 25)
    for pipe in pipes:
        if bird_rect.colliderect(pygame.Rect(pipe["x"], pipe["height"] - 400, 70, 400)):
            return True
        if bird_rect.colliderect(pygame.Rect(pipe["x"], pipe["height"] + PIPE_GAP, 70, 400)):
            return True
    return bird_y <= 0 or bird_y >= HEIGHT - GROUND_H

def get_shake_offset():
    if shake_timer > 0:
        mag = int(SHAKE_MAGNITUDE * (shake_timer / SHAKE_FRAMES))
        return random.randint(-mag, mag), random.randint(-mag, mag)
    return 0, 0

# ─────────────────────────────────────────────
# DRAW HELPERS
# ─────────────────────────────────────────────

def draw_pipes(ox=0, oy=0):
    for i, pipe in enumerate(pipes):
        flash = pipe_flash.get(i, 0)
        top_s = _pipe_top
        bot_s = _pipe_bottom
        if flash > 0:
            alpha = int(180 * (flash / 8))
            top_s = _pipe_top.copy()
            bot_s = _pipe_bottom.copy()
            tint  = pygame.Surface(top_s.get_size(), pygame.SRCALPHA)
            tint.fill((255, 255, 200, alpha))
            top_s.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            bot_s.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        screen.blit(top_s, (pipe["x"]+ox, pipe["height"]-PIPE_H+oy))
        screen.blit(bot_s, (pipe["x"]+ox, pipe["height"]+PIPE_GAP+oy))

def draw_ground(ox=0, oy=0):
    gx = int(ground_x) % WIDTH
    screen.blit(ground_img, (gx + ox - WIDTH, HEIGHT - GROUND_H + oy))
    screen.blit(ground_img, (gx + ox,         HEIGHT - GROUND_H + oy))

def draw_speed_indicator():
    lbl = small_font.render(f"Lvl {score // SCORE_MILESTONE + 1}", True, (255,230,100))
    screen.blit(lbl, (10, 10))

def draw_day_night(ox=0, oy=0):
    darkness = int((day_time / DAY_LENGTH) * 180)
    if darkness > 90:
        darkness = 180 - darkness
    day_night_overlay.set_alpha(darkness)
    screen.blit(day_night_overlay, (ox, oy))

# ─────────────────────────────────────────────
# ANIMATED SCREENS
# ─────────────────────────────────────────────

async def start_screen():
    title = font.render("FLAPPY BIRD", True, (255, 255, 255))
    t = 0
    waiting = True
    while waiting:
        t += 1
        screen.blit(bg, (0, 0))
        draw_ground()
        bob = math.sin(t * 0.06) * 5
        screen.blit(title, (WIDTH//2 - title.get_width()//2, int(190 + bob)))
        alpha = int(160 + 95 * math.sin(t * 0.08))
        msg = small_font.render("SPACE or TAP to play", True, (255,255,255))
        msg.set_alpha(alpha)
        screen.blit(msg, (WIDTH//2 - msg.get_width()//2, 270))
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); return False
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                if event.type == pygame.KEYDOWN and event.key != pygame.K_SPACE:
                    continue
                waiting = False
        await asyncio.sleep(0)
    return True


async def pause_menu():
    txt = font.render("PAUSED",      True, (255,255,255))
    msg = small_font.render("P to Resume", True, (200,200,200))
    waiting = True
    while waiting:
        screen.blit(bg, (0,0))
        draw_ground()
        screen.blit(txt, (WIDTH//2 - txt.get_width()//2, 250))
        screen.blit(msg, (WIDTH//2 - msg.get_width()//2, 300))
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                waiting = False
        await asyncio.sleep(0)
    return True


async def game_over_screen():
    global highscore
    new_best = score > highscore
    if new_best:
        highscore = score
        save_highscore(highscore)

    panel_w, panel_h = 280, 220
    panel_x = WIDTH // 2 - panel_w // 2
    panel_y_target = HEIGHT // 2 - panel_h // 2
    panel_y = float(-panel_h)

    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 170))

    over_s = font.render("GAME OVER",          True, (255, 60,  60))
    sc_s   = font.render(f"Score: {score}",    True, (255,255,255))
    hs_s   = font.render(f"Best:  {highscore}",True, (255,230,100))
    msg_s  = small_font.render("SPACE or TAP", True, (180,180,180))

    t = 0
    waiting = True
    while waiting:
        t += 1
        panel_y += (panel_y_target - panel_y) * 0.18

        screen.blit(bg, (0,0))
        draw_ground()
        draw_particles(screen)
        screen.blit(panel, (panel_x, int(panel_y)))

        py = int(panel_y)
        screen.blit(over_s, (WIDTH//2 - over_s.get_width()//2, py+20))

        if new_best:
            shimmer = int(127 + 128 * math.sin(t * 0.15))
            nb = font.render("NEW BEST!", True, (255, shimmer, 0))
            screen.blit(nb, (WIDTH//2 - nb.get_width()//2, py+70))
            screen.blit(sc_s, (WIDTH//2 - sc_s.get_width()//2, py+115))
            screen.blit(hs_s, (WIDTH//2 - hs_s.get_width()//2, py+150))
        else:
            screen.blit(sc_s, (WIDTH//2 - sc_s.get_width()//2, py+80))
            screen.blit(hs_s, (WIDTH//2 - hs_s.get_width()//2, py+120))

        screen.blit(msg_s, (WIDTH//2 - msg_s.get_width()//2, py+180))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); return False
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                if event.type == pygame.KEYDOWN and event.key != pygame.K_SPACE:
                    continue
                if t > 20:
                    reset_game(); waiting = False
        await asyncio.sleep(0)
    return True

# ─────────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────────

async def main():
    global bird_y, velocity, rotation, bird_frame, animation_timer
    global pipe_timer, shake_timer, prev_velocity, wing_phase

    ok = await start_screen()
    if not ok:
        return

    running = True
    while running:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False; break
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        velocity = JUMP_STRENGTH
                        trigger_flap_squash()
                        spawn_flap_particles(BIRD_X+25, bird_y+17)
                        if flap_sound: flap_sound.play()
                    elif event.key == pygame.K_p:
                        ok = await pause_menu()
                        if not ok: running = False
                else:
                    velocity = JUMP_STRENGTH
                    trigger_flap_squash()
                    spawn_flap_particles(BIRD_X+25, bird_y+17)
                    if flap_sound: flap_sound.play()

        if not running:
            break

        # Physics
        prev_velocity = velocity
        velocity += GRAVITY
        if velocity > MAX_FALL:
            velocity = MAX_FALL
        bird_y += velocity

        # Landing squash detection
        if prev_velocity > 3 and velocity >= MAX_FALL:
            trigger_land_squash()

        # Rotation
        rotation = max(-90, min(25, -velocity * 3))

        # Wing animation — faster flap when rising
        wing_speed = 0.22 if velocity < 0 else 0.10
        wing_phase += wing_speed

        update_blink()

        spawn_trail_particle(BIRD_X, bird_y, velocity)

        pipe_timer += 1
        if pipe_timer > 90:
            create_pipe(); pipe_timer = 0

        update_pipes()
        update_ground()
        update_day_night()
        update_particles()
        update_squash()
        update_score_pop()
        update_pipe_flashes()

        if check_collision():
            if hit_sound: hit_sound.play()
            spawn_death_particles(BIRD_X, bird_y)
            shake_timer = SHAKE_FRAMES
            screen.fill((200, 30, 0))
            pygame.display.update()
            await asyncio.sleep(0.15)
            ok = await game_over_screen()
            if not ok: running = False
            continue

        if shake_timer > 0:
            shake_timer -= 1
        ox, oy = get_shake_offset()

        screen.blit(bg, (ox, oy))
        draw_day_night(ox, oy)
        draw_pipes(ox, oy)
        draw_particles(screen)
        draw_bird(BIRD_X+ox, bird_y+oy, rotation, wing_phase, velocity)
        draw_ground(ox, oy)
        draw_score()
        draw_speed_indicator()

        pygame.display.update()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
