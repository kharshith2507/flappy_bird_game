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

def load_image(path, size):
    try:
        img = pygame.image.load(path)
        return pygame.transform.scale(img, size)
    except FileNotFoundError:
        print(f"ERROR: Missing asset: {path}")
        sys.exit(1)

def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except FileNotFoundError:
        print(f"WARNING: Missing sound: {path}")
        return None

# ─────────────────────────────────────────────
# ASSETS
# ─────────────────────────────────────────────

bg         = load_image("assets/images/background.png", (WIDTH, HEIGHT))
ground_img = load_image("assets/images/ground.png", (WIDTH, GROUND_H))
pipe_img   = load_image("assets/images/pipe.png", (70, 400))

bird_frames = [
    load_image("assets/images/bird1.png", (50, 35)),
    load_image("assets/images/bird2.png", (50, 35)),
    load_image("assets/images/bird3.png", (50, 35)),
]

pipe_img_top = pygame.transform.flip(pipe_img, False, True)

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

def draw_bird(base_surf, x, y, rotation):
    sx, sy  = get_bird_scale()
    w, h    = base_surf.get_size()
    new_w   = max(1, int(w * sx))
    new_h   = max(1, int(h * sy))
    scaled  = pygame.transform.scale(base_surf, (new_w, new_h))
    rotated = pygame.transform.rotate(scaled, rotation)
    rx = x + w // 2 - rotated.get_width()  // 2
    ry = y + h // 2 - rotated.get_height() // 2
    screen.blit(rotated, (rx, ry))

# ─────────────────────────────────────────────
# GAME STATE
# ─────────────────────────────────────────────

bird_y          = 300
velocity        = 0
rotation        = 0
bird_frame      = 0
animation_timer = 0
prev_velocity   = 0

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
        if flash > 0:
            alpha = int(180 * (flash / 8))
            top_s = pipe_img_top.copy()
            bot_s = pipe_img.copy()
            tint  = pygame.Surface(top_s.get_size(), pygame.SRCALPHA)
            tint.fill((255, 255, 200, alpha))
            top_s.blit(tint, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
            bot_s.blit(tint, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
            screen.blit(top_s, (pipe["x"]+ox, pipe["height"]-400+oy))
            screen.blit(bot_s, (pipe["x"]+ox, pipe["height"]+PIPE_GAP+oy))
        else:
            screen.blit(pipe_img_top, (pipe["x"]+ox, pipe["height"]-400+oy))
            screen.blit(pipe_img,     (pipe["x"]+ox, pipe["height"]+PIPE_GAP+oy))

def draw_ground(ox=0, oy=0):
    screen.blit(ground_img, (ground_x+ox,       HEIGHT-GROUND_H+oy))
    screen.blit(ground_img, (ground_x+WIDTH+ox, HEIGHT-GROUND_H+oy))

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
    global pipe_timer, shake_timer, prev_velocity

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

        # Wing speed: faster when rising
        frame_speed = 4 if velocity < 0 else 7
        animation_timer += 1
        if animation_timer > frame_speed:
            bird_frame = (bird_frame + 1) % 3
            animation_timer = 0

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
        draw_bird(bird_frames[bird_frame], BIRD_X+ox, bird_y+oy, rotation)
        draw_ground(ox, oy)
        draw_score()
        draw_speed_indicator()

        pygame.display.update()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
