# jadsantaularia@gmail.com
# Space Shooter - All-in-one Python 3 game
# Fully self-contained, playable immediately with placeholders.

import pygame, sys, random, math, json, time, os

pygame.init()

# -------------------------
# Window & Clock
# -------------------------
WIDTH, HEIGHT = 960, 720
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shooter - Jad Santaularia")
CLOCK = pygame.time.Clock()
FPS = 60

# -------------------------
# Colors & Fonts
# -------------------------
WHITE = (255,255,255)
RED = (220,60,60)
GREEN = (80,220,120)
YELLOW = (255,215,60)
BLUE = (80,140,220)
BG = (6,8,20)
ORANGE = (255,140,60)
PURPLE = (180,80,255)

FONT = pygame.font.SysFont("Arial", 20)
BIG_FONT = pygame.font.SysFont("Arial", 40)
TITLE_FONT = pygame.font.SysFont("Arial", 56)

PLAYER_NAME = "jadsantaularia@gmail.com"

# -------------------------
# Game State
# -------------------------
player = {"x": WIDTH//2-32, "y": HEIGHT-120, "w":64, "h":64, "speed":6, "lives":3, "max_lives":3}
bullets = []          # player bullets [x,y,vx,vy,damage]
enemies = []          # enemy dicts
enemy_bullets = []
boss = None
boss_bullets = []
coins = []
powerups = []
particles = []

score = 0
coins_collected = 0
level = 1
frames_since_shot = 0
fire_rate = 8
bullet_damage = 1
double_shot = False
shield = False
shield_timer = 0

in_shop = False
in_menu = True
menu_state = "main"
playing_mode = None
game_over = False
achievement_notifications = []

# -------------------------
# Settings & Save
# -------------------------
SAVE_DIR = "."
HIGH_SCORE_FILE = os.path.join(SAVE_DIR, "highscores.json")
ACHIEVEMENTS_FILE = os.path.join(SAVE_DIR, "achievements.json")
SETTINGS_FILE = os.path.join(SAVE_DIR, "settings.json")

settings = {"difficulty":"Normal", "volume":0.6}

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path,"r") as f:
                return json.load(f)
        except: return default
    return default

highscores = load_json(HIGH_SCORE_FILE, [])
achievements = load_json(ACHIEVEMENTS_FILE, {"unlocked":[], "seen":[]})

def save_json(path,obj):
    try:
        with open(path,"w") as f:
            json.dump(obj,f)
    except: pass

# -------------------------
# Assets - placeholders
# -------------------------
def create_placeholder(w,h,color,border=True):
    surf = pygame.Surface((w,h), pygame.SRCALPHA)
    if border:
        pygame.draw.rect(surf,color,(0,0,w,h),border_radius=6)
    else:
        surf.fill(color)
    return surf

PLAYER_IMG = create_placeholder(64,64,BLUE)
BULLET_IMG = create_placeholder(10,22,YELLOW)
ENEMY_IMG = create_placeholder(52,52,RED)
ENEMY_FAST_IMG = create_placeholder(40,40,ORANGE)
BOSS_IMG = create_placeholder(200,140,PURPLE)
COIN_IMG = create_placeholder(20,20,YELLOW)
POWERUP_IMG = create_placeholder(26,26,GREEN)

PARALLAX_LAYERS = [
    [ [random.randint(0,WIDTH), random.randint(0,HEIGHT)] for _ in range(80) ],
    [ [random.randint(0,WIDTH), random.randint(0,HEIGHT)] for _ in range(50) ],
    [ [random.randint(0,WIDTH), random.randint(0,HEIGHT)] for _ in range(30) ]
]

# -------------------------
# Particle system
# -------------------------
MAX_PARTICLES = 300
MAX_PARTICLES_PER_EXPLOSION = 40

def spawn_particles(x,y,color=YELLOW,count=12,spread=3):
    allowable = min(count, MAX_PARTICLES_PER_EXPLOSION, max(0, MAX_PARTICLES-len(particles)))
    for _ in range(allowable):
        particles.append({
            "x":x+random.uniform(-6,6),
            "y":y+random.uniform(-6,6),
            "vx":random.uniform(-spread,spread),
            "vy":random.uniform(-spread,spread),
            "life":random.randint(18,40),
            "color":color,
            "size":random.randint(1,3)
        })

def spawn_explosion(x,y,magnitude=1):
    count = int(8*magnitude)
    spawn_particles(x,y,color=(255,180,20),count=count,spread=4)

# -------------------------
# Sounds placeholders
# -------------------------
def play_sound_safe(snd=None):
    # stub: no real sound, safe call
    pass

SND_SHOOT = None
SND_HIT = None
SND_EXPLODE = None
SND_POWER = None
SND_BOSS = None
# -------------------------
# Player movement
# -------------------------
def handle_player(keys):
    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        player["x"] -= player["speed"]
    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        player["x"] += player["speed"]
    if keys[pygame.K_UP] or keys[pygame.K_w]:
        player["y"] -= player["speed"]
    if keys[pygame.K_DOWN] or keys[pygame.K_s]:
        player["y"] += player["speed"]

    # Boundaries
    player["x"] = max(0, min(WIDTH-player["w"], player["x"]))
    player["y"] = max(0, min(HEIGHT-player["h"], player["y"]))

# -------------------------
# Shooting
# -------------------------
def player_shoot():
    global frames_since_shot
    if frames_since_shot >= fire_rate:
        frames_since_shot = 0
        bullets.append({"x":player["x"]+player["w"]//2-5,"y":player["y"],"vx":0,"vy":-12,"damage":bullet_damage})
        if double_shot:
            bullets.append({"x":player["x"]+player["w"]//2-15,"y":player["y"],"vx":-2,"vy":-12,"damage":bullet_damage})
            bullets.append({"x":player["x"]+player["w"]//2+5,"y":player["y"],"vx":2,"vy":-12,"damage":bullet_damage})
        play_sound_safe(SND_SHOOT)

# -------------------------
# Enemy spawn
# -------------------------
ENEMY_SPAWN_RATE = 80

def spawn_enemy():
    kind = random.choice(["normal","fast"])
    x = random.randint(40, WIDTH-60)
    y = -60
    if kind=="normal":
        enemies.append({"x":x,"y":y,"w":52,"h":52,"vx":0,"vy":2,"hp":3,"kind":"normal"})
    else:
        enemies.append({"x":x,"y":y,"w":40,"h":40,"vx":random.choice([-1,1]),"vy":3,"hp":1,"kind":"fast"})

def spawn_coin(x,y):
    coins.append({"x":x,"y":y,"vy":2})

def spawn_powerup(x,y):
    kind = random.choice(["double","shield","fast_fire"])
    powerups.append({"x":x,"y":y,"vy":1.5,"kind":kind})

# -------------------------
# Enemy shooting
# -------------------------
def enemy_fire(e):
    enemy_bullets.append({"x":e["x"]+e["w"]//2-5,"y":e["y"]+e["h"],"vx":0,"vy":4,"damage":1})
    play_sound_safe(SND_SHOOT)

# -------------------------
# Update bullets
# -------------------------
def update_bullets():
    for b in bullets[:]:
        b["x"] += b["vx"]
        b["y"] += b["vy"]
        if b["y"] < -20 or b["x"] < -20 or b["x"] > WIDTH+20:
            bullets.remove(b)

    for b in enemy_bullets[:]:
        b["x"] += b["vx"]
        b["y"] += b["vy"]
        if b["y"] > HEIGHT+20 or b["x"] < -20 or b["x"] > WIDTH+20:
            enemy_bullets.remove(b)

# -------------------------
# Update enemies
# -------------------------
def update_enemies():
    global score
    for e in enemies[:]:
        e["x"] += e["vx"]
        e["y"] += e["vy"]

        # Enemy hits player
        rect_player = pygame.Rect(player["x"],player["y"],player["w"],player["h"])
        rect_enemy = pygame.Rect(e["x"],e["y"],e["w"],e["h"])
        if rect_player.colliderect(rect_enemy):
            if not shield:
                player["lives"] -= 1
            spawn_explosion(e["x"]+e["w"]//2,e["y"]+e["h"]//2)
            play_sound_safe(SND_HIT)
            enemies.remove(e)
            continue

        # Enemy dies by bullets
        for b in bullets[:]:
            rect_b = pygame.Rect(b["x"],b["y"],BULLET_IMG.get_width(),BULLET_IMG.get_height())
            if rect_b.colliderect(rect_enemy):
                e["hp"] -= b["damage"]
                if b in bullets:
                    bullets.remove(b)
                if e["hp"] <= 0:
                    score += 10
                    spawn_explosion(e["x"]+e["w"]//2,e["y"]+e["h"]//2)
                    if random.random() < 0.2: spawn_coin(e["x"]+e["w"]//2,e["y"]+e["h"]//2)
                    if random.random() < 0.05: spawn_powerup(e["x"]+e["w"]//2,e["y"]+e["h"]//2)
                    try: enemies.remove(e)
                    except: pass
                break

        # Enemy off screen
        if e["y"] > HEIGHT+20:
            try: enemies.remove(e)
            except: pass

# -------------------------
# Update coins & powerups
# -------------------------
def update_coins_powerups():
    global coins_collected, double_shot, shield, shield_timer, fire_rate

    for c in coins[:]:
        c["y"] += 2
        if pygame.Rect(player["x"],player["y"],player["w"],player["h"]).colliderect(pygame.Rect(c["x"],c["y"],20,20)):
            coins_collected += 1
            coins.remove(c)
            play_sound_safe(SND_POWER)
        elif c["y"] > HEIGHT:
            coins.remove(c)

    for p in powerups[:]:
        p["y"] += p["vy"]
        if pygame.Rect(player["x"],player["y"],player["w"],player["h"]).colliderect(pygame.Rect(p["x"],p["y"],20,20)):
            if p["kind"]=="double":
                double_shot = True
                p["expire"] = pygame.time.get_ticks()+9000
            elif p["kind"]=="shield":
                shield = True
                shield_timer = pygame.time.get_ticks()
            elif p["kind"]=="fast_fire":
                fire_rate = max(2,fire_rate-3)
            try: powerups.remove(p)
            except: pass
            play_sound_safe(SND_POWER)
        elif p["y"] > HEIGHT:
            try: powerups.remove(p)
            except: pass
# -------------------------
# Parallax Background
# -------------------------
background_layers = [
    {"y": 0, "speed": 0.5, "img": pygame.Surface((WIDTH, HEIGHT))},
    {"y": 0, "speed": 1, "img": pygame.Surface((WIDTH, HEIGHT))},
    {"y": 0, "speed": 1.5, "img": pygame.Surface((WIDTH, HEIGHT))}
]

# Fill layers with stars
for i, layer in enumerate(background_layers):
    layer["img"].fill((0,0,0))
    for _ in range(100*(i+1)):
        x = random.randint(0, WIDTH-1)
        y = random.randint(0, HEIGHT-1)
        pygame.draw.circle(layer["img"], (255,255,255), (x,y), i+1)

def update_background():
    for layer in background_layers:
        layer["y"] += layer["speed"]
        if layer["y"] > HEIGHT:
            layer["y"] = 0

def draw_background():
    for layer in background_layers:
        WIN.blit(layer["img"], (0, layer["y"]-HEIGHT))
        WIN.blit(layer["img"], (0, layer["y"]))

# -------------------------
# Particle effects
# -------------------------
particles = []

def spawn_explosion(x, y):
    for _ in range(15):
        particles.append({
            "x": x,
            "y": y,
            "vx": random.uniform(-2,2),
            "vy": random.uniform(-2,2),
            "life": random.randint(20,50),
            "color": (255,random.randint(100,255),0),
            "size": random.randint(2,4)
        })

def update_particles():
    for p in particles[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["life"] -= 1
        if p["life"] <= 0:
            particles.remove(p)

def draw_particles():
    for p in particles:
        pygame.draw.circle(WIN, p["color"], (int(p["x"]), int(p["y"])), p["size"])

# -------------------------
# Draw everything
# -------------------------
def draw_game():
    draw_background()
    
    # Draw coins
    for c in coins:
        pygame.draw.circle(WIN, (255,223,0), (int(c["x"]), int(c["y"])), 6)
    
    # Draw powerups
    for p in powerups:
        color = (0,255,255) if p["kind"]=="double" else (0,255,0) if p["kind"]=="shield" else (255,0,255)
        pygame.draw.rect(WIN, color, (p["x"], p["y"], 20,20))
    
    # Draw enemies
    for e in enemies:
        pygame.draw.rect(WIN, (255,0,0), (e["x"], e["y"], e["w"], e["h"]))
    
    # Draw bullets
    for b in bullets:
        pygame.draw.rect(WIN, (0,255,255), (b["x"], b["y"], 5,15))
    for b in enemy_bullets:
        pygame.draw.rect(WIN, (255,0,255), (b["x"], b["y"], 5,15))
    
    # Draw player
    pygame.draw.rect(WIN, (0,0,255), (player["x"], player["y"], player["w"], player["h"]))
    if shield:
        pygame.draw.circle(WIN, (0,255,255), (player["x"]+player["w"]//2, player["y"]+player["h"]//2), 30, 2)
    
    # Draw particles
    draw_particles()
    
    # Draw HUD
    font = pygame.font.SysFont("Arial", 20)
    score_text = font.render(f"Score: {score}", True, (255,255,255))
    lives_text = font.render(f"Lives: {player['lives']}", True, (255,255,255))
    coins_text = font.render(f"Coins: {coins_collected}", True, (255,255,0))
    WIN.blit(score_text, (10,10))
    WIN.blit(lives_text, (10,35))
    WIN.blit(coins_text, (10,60))

    pygame.display.update()

# -------------------------
# Game Over screen
# -------------------------
def game_over_screen():
    WIN.fill((0,0,0))
    font = pygame.font.SysFont("Arial", 50)
    over_text = font.render("GAME OVER", True, (255,0,0))
    info_text = pygame.font.SysFont("Arial", 25).render("Press ENTER to restart or ESC to quit", True, (255,255,255))
    WIN.blit(over_text, (WIDTH//2-over_text.get_width()//2, HEIGHT//2-50))
    WIN.blit(info_text, (WIDTH//2-info_text.get_width()//2, HEIGHT//2+20))
    pygame.display.update()
    
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type==pygame.KEYDOWN:
                if event.key==pygame.K_RETURN:
                    waiting = False
                    reset_game()
                elif event.key==pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

def reset_game():
    global player, bullets, enemy_bullets, enemies, coins, powerups, particles
    global score, coins_collected, double_shot, shield, shield_timer, fire_rate
    player = {"x":WIDTH//2-25,"y":HEIGHT-80,"w":50,"h":50,"speed":6,"lives":3}
    bullets=[]
    enemy_bullets=[]
    enemies=[]
    coins=[]
    powerups=[]
    particles=[]
    score=0
    coins_collected=0
    double_shot=False
    shield=False
    shield_timer=0
    fire_rate=10
# -------------------------
# Main Game Loop
# -------------------------
def main():
    global shoot_cooldown, shield, shield_timer, double_shot, fire_rate, score, coins_collected

    clock = pygame.time.Clock()
    running = True
    shoot_cooldown = 0

    enemy_spawn_timer = 0
    powerup_spawn_timer = 0
    coin_spawn_timer = 0

    while running:
        clock.tick(FPS)
        update_background()
        update_particles()

        # -------------------------
        # Event Handling
        # -------------------------
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                save_game()
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player["x"] -= player["speed"]
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player["x"] += player["speed"]
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            player["y"] -= player["speed"]
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            player["y"] += player["speed"]

        # Keep player on screen
        player["x"] = max(0, min(WIDTH-player["w"], player["x"]))
        player["y"] = max(0, min(HEIGHT-player["h"], player["y"]))

        # -------------------------
        # Shooting
        # -------------------------
        if shoot_cooldown > 0:
            shoot_cooldown -= 1
        if keys[pygame.K_SPACE] and shoot_cooldown == 0:
            bullets.append({"x": player["x"]+player["w"]//2-2, "y": player["y"], "vy": -10})
            if double_shot:
                bullets.append({"x": player["x"]+player["w"]//2-2, "y": player["y"], "vy": -10, "offset": -10})
                bullets.append({"x": player["x"]+player["w"]//2-2, "y": player["y"], "vy": -10, "offset": 10})
            shoot_cooldown = fire_rate

        # -------------------------
        # Bullet Updates
        # -------------------------
        for b in bullets[:]:
            b["y"] += b["vy"]
            if "offset" in b:
                b["x"] += b["offset"]
            if b["y"] < -10:
                bullets.remove(b)

        for b in enemy_bullets[:]:
            b["y"] += b["vy"]
            if b["y"] > HEIGHT+10:
                enemy_bullets.remove(b)

        # -------------------------
        # Enemy Spawning
        # -------------------------
        enemy_spawn_timer += 1
        if enemy_spawn_timer > 60:
            enemies.append({"x": random.randint(0, WIDTH-40), "y": -50, "w": 40, "h":40, "speed": random.randint(2,4)})
            enemy_spawn_timer = 0

        # Enemy Movement
        for e in enemies[:]:
            e["y"] += e["speed"]
            # Enemy shoots occasionally
            if random.random() < 0.01:
                enemy_bullets.append({"x": e["x"]+e["w"]//2, "y": e["y"]+e["h"], "vy": 6})
            if e["y"] > HEIGHT:
                enemies.remove(e)

        # -------------------------
        # Collision Checks
        # -------------------------
        for e in enemies[:]:
            enemy_rect = pygame.Rect(e["x"], e["y"], e["w"], e["h"])
            player_rect = pygame.Rect(player["x"], player["y"], player["w"], player["h"])
            if player_rect.colliderect(enemy_rect):
                if not shield:
                    player["lives"] -= 1
                    spawn_explosion(player["x"]+player["w"]//2, player["y"]+player["h"]//2)
                enemies.remove(e)
                if player["lives"] <= 0:
                    game_over_screen()

            for b in bullets[:]:
                bullet_rect = pygame.Rect(b["x"], b["y"], 5, 15)
                if bullet_rect.colliderect(enemy_rect):
                    bullets.remove(b)
                    if e in enemies:
                        enemies.remove(e)
                    spawn_explosion(e["x"]+e["w"]//2, e["y"]+e["h"]//2)
                    score += 10

        for b in enemy_bullets[:]:
            bullet_rect = pygame.Rect(b["x"], b["y"], 5, 15)
            player_rect = pygame.Rect(player["x"], player["y"], player["w"], player["h"])
            if bullet_rect.colliderect(player_rect):
                enemy_bullets.remove(b)
                if not shield:
                    player["lives"] -= 1
                    spawn_explosion(player["x"]+player["w"]//2, player["y"]+player["h"]//2)
                    if player["lives"] <= 0:
                        game_over_screen()

        # -------------------------
        # Powerup Expiry
        # -------------------------
        if double_shot:
            for p in powerups:
                if "expire" in p and pygame.time.get_ticks() > p["expire"]:
                    double_shot = False

        if shield:
            if pygame.time.get_ticks() - shield_timer > 5000:  # shield lasts 5 sec
                shield = False

        # -------------------------
        # Coin spawning
        # -------------------------
        coin_spawn_timer += 1
        if coin_spawn_timer > 120:
            coins.append({"x": random.randint(10, WIDTH-10), "y": -10, "vy": 3})
            coin_spawn_timer = 0

        for c in coins[:]:
            c["y"] += c["vy"]
            if c["y"] > HEIGHT:
                coins.remove(c)
            if pygame.Rect(player["x"], player["y"], player["w"], player["h"]).colliderect(
                pygame.Rect(c["x"]-3, c["y"]-3, 6, 6)
            ):
                coins_collected += 1
                coins.remove(c)

        # -------------------------
        # Powerup Spawning
        # -------------------------
        powerup_spawn_timer += 1
        if powerup_spawn_timer > 600:
            kind = random.choice(["double", "shield", "fast_fire"])
            powerups.append({"x": random.randint(20, WIDTH-40), "y": -20, "vy": 2, "kind": kind})
            powerup_spawn_timer = 0

        # -------------------------
        # Powerup Pickup Handling
        # -------------------------
        for p in powerups[:]:
            p["y"] += p["vy"]
            if pygame.Rect(player["x"], player["y"], player["w"], player["h"]).colliderect(
                pygame.Rect(p["x"], p["y"], 20, 20)
            ):
                if p["kind"] == "double":
                    double_shot = True
                    p["expire"] = pygame.time.get_ticks() + 9000
                elif p["kind"] == "shield":
                    shield = True
                    shield_timer = pygame.time.get_ticks()
                elif p["kind"] == "fast_fire":
                    fire_rate = max(2, fire_rate-3)
                powerups.remove(p)

        # -------------------------
        # Draw everything
        # -------------------------
        draw_game()
# -------------------------
# Save & Load Functions
# -------------------------
def save_game():
    save_data = {
        "score": score,
        "coins_collected": coins_collected,
        "player_x": player["x"],
        "player_y": player["y"],
        "player_lives": player["lives"],
        "fire_rate": fire_rate,
        "double_shot": double_shot,
        "shield": shield,
    }
    with open("savegame.json", "w") as f:
        json.dump(save_data, f)

def load_game():
    global score, coins_collected, fire_rate, double_shot, shield
    try:
        with open("savegame.json", "r") as f:
            save_data = json.load(f)
            score = save_data.get("score", 0)
            coins_collected = save_data.get("coins_collected", 0)
            player["x"] = save_data.get("player_x", WIDTH//2)
            player["y"] = save_data.get("player_y", HEIGHT-100)
            player["lives"] = save_data.get("player_lives", 3)
            fire_rate = save_data.get("fire_rate", 10)
            double_shot = save_data.get("double_shot", False)
            shield = save_data.get("shield", False)
    except FileNotFoundError:
        pass  # No save yet, start fresh

# -------------------------
# Game Over Screen
# -------------------------
def game_over_screen():
    global running
    font = pygame.font.SysFont("arial", 50)
    small_font = pygame.font.SysFont("arial", 30)
    WIN.fill((0,0,0))
    text = font.render("GAME OVER", True, (255,0,0))
    text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2-50))
    WIN.blit(text, text_rect)

    text2 = small_font.render(f"Score: {score}  Coins: {coins_collected}", True, (255,255,255))
    text2_rect = text2.get_rect(center=(WIDTH//2, HEIGHT//2+10))
    WIN.blit(text2, text2_rect)

    text3 = small_font.render("Press ENTER to restart or ESC to quit", True, (200,200,200))
    text3_rect = text3.get_rect(center=(WIDTH//2, HEIGHT//2+50))
    WIN.blit(text3, text3_rect)
    pygame.display.update()

    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game()
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    waiting = False
                    reset_game()
                    main()
                elif event.key == pygame.K_ESCAPE:
                    save_game()
                    pygame.quit()
                    sys.exit()

def reset_game():
    global player, bullets, enemies, enemy_bullets, powerups, coins
    player["x"] = WIDTH//2
    player["y"] = HEIGHT-100
    player["lives"] = 3
    bullets = []
    enemies = []
    enemy_bullets = []
    powerups = []
    coins = []

# -------------------------
# Main Entry Point
# -------------------------
if __name__ == "__main__":
    load_game()
    main()
