import random, sys, os, math, pygame
from pygame.locals import *
from PIL import Image

pygame.init()

FPS = 30
WINWIDTH = 1920
WINHEIGHT = 1080

screen = pygame.display.set_mode((WINWIDTH, WINHEIGHT))
pygame.display.set_caption("Healthy Choices")
clock = pygame.time.Clock()

BASE_DIR = r"C:\Users\mille\Desktop\python\StarterFiles\images"

def load_img(filename, size=None, remove_checker=False, white_flood=False, auto_crop=False):
    path = os.path.join(BASE_DIR, filename)
    pil_img = Image.open(path).convert("RGBA")

    if white_flood:
        w, h = pil_img.size
        pixels = pil_img.load()
        visited = set()
        stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in visited or not (0 <= cx < w and 0 <= cy < h):
                continue
            visited.add((cx, cy))
            r, g, b, a = pixels[cx, cy]
            if r > 240 and g > 240 and b > 240:
                pixels[cx, cy] = (r, g, b, 0)
                stack.extend([(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)])
    elif remove_checker:
        pixels = pil_img.load()
        for y in range(pil_img.height):
            for x in range(pil_img.width):
                r, g, b, a = pixels[x, y]
                if abs(r - g) < 12 and abs(g - b) < 12 and r > 170:
                    pixels[x, y] = (r, g, b, 0)

    if auto_crop:
        bbox = pil_img.getbbox()
        if bbox:
            pil_img = pil_img.crop(bbox)

    if size:
        pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)

    return pygame.image.frombytes(pil_img.tobytes(), pil_img.size, "RGBA").convert_alpha()

click = False
score = 0
weight_level = 0
MAX_WEIGHT = 4

# Scaled Physics & Ground for 1920x1080
GROUND_LEVEL = 1000
playerX = WINWIDTH // 2
playerY = GROUND_LEVEL - 210
playerXSpeed = 0
playerYSpeed = 0
isJumping = False
GRAVITY = 2.4

# Natural 1:2 proportions scaled for 1080p
BASE_PLAYER_WIDTH = 105
BASE_PLAYER_HEIGHT = 210

# Scaled Fonts for 1080p
font = pygame.font.Font('freesansbold.ttf', 42)
heading2 = pygame.font.Font('freesansbold.ttf', 72)
game_over_font = pygame.font.Font('freesansbold.ttf', 120)

# Scaled Sprite Sizes for 1080p
FOOD_SIZE = (90, 90)
GOAT_SIZE = (145, 135)

healthyfood_List = [
    load_img("apple.png", FOOD_SIZE, remove_checker=True),
    load_img("banana.png", FOOD_SIZE, remove_checker=True),
    load_img("grape.png", FOOD_SIZE, remove_checker=True),
    load_img("orange.png", FOOD_SIZE, remove_checker=True),
]

unhealthyfood_List = [
    load_img("burger.png", FOOD_SIZE, remove_checker=True),
    load_img("fries.png", FOOD_SIZE, remove_checker=True),
    load_img("soda.png", FOOD_SIZE, remove_checker=True),
    load_img("candy.png", FOOD_SIZE, remove_checker=True),
]

imgGoat = load_img("goat.png", GOAT_SIZE, white_flood=True, auto_crop=True)
imgPlayer_original = load_img("player.png", white_flood=True, auto_crop=True)
background = load_img("background.png", (WINWIDTH, WINHEIGHT))

def draw_text(text, font_obj, color, surface, x, y, center_x=False):
    textobj = font_obj.render(text, True, color)
    textrect = textobj.get_rect()
    if center_x:
        textrect.midtop = (WINWIDTH // 2, y)
    else:
        textrect.topleft = (x, y)
    surface.blit(textobj, textrect)

def isCollision(objX, objY, pX, pY, p_width, p_height, extra_radius=0):
    player_center_x = pX + (p_width / 2)
    player_center_y = pY + (p_height / 2)
    distance = math.sqrt((objX - player_center_x) ** 2 + (objY - player_center_y) ** 2)
    return distance < (65 + extra_radius + (weight_level * 12))

def show_transition_screen(title, subtitle):
    screen.fill((20, 140, 80))
    draw_text(title, heading2, (255, 255, 255), screen, 0, 360, center_x=True)
    draw_text(subtitle, font, (255, 255, 255), screen, 0, 480, center_x=True)
    draw_text("Press SPACE to jump over charging goats!", font, (255, 255, 100), screen, 0, 560, center_x=True)
    pygame.display.update()
    pygame.time.delay(2500)

def instructions_screen():
    global click
    while True:
        screen.fill((0, 190, 255))
        draw_text("Instructions", heading2, (255, 255, 255), screen, 0, 80, center_x=True)
        draw_text("Round 1: Press A / D to move left/right & SPACE to jump.", font, (255, 255, 255), screen, 0, 250, center_x=True)
        draw_text("Round 2: Endless Runner! Jump over charging goats.", font, (255, 255, 255), screen, 0, 330, center_x=True)
        draw_text("Healthy Food: +10 Score & -1 Weight Level.", font, (255, 255, 255), screen, 0, 440, center_x=True)
        draw_text("Unhealthy Food: +1 Weight Level & jump fatigue!", font, (255, 255, 255), screen, 0, 520, center_x=True)
        draw_text("Weight Level 4 or hitting a goat = Game Over.", font, (255, 255, 100), screen, 0, 600, center_x=True)

        mx, my = pygame.mouse.get_pos()
        button_back = pygame.Rect((WINWIDTH // 2) - 180, 780, 360, 90)
        pygame.draw.rect(screen, (0, 128, 0), button_back, border_radius=12)
        draw_text("Back", font, (255, 255, 255), screen, 0, 802, center_x=True)

        if button_back.collidepoint((mx, my)) and click:
            click = False
            return

        click = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click = True

        pygame.display.update()
        clock.tick(FPS)

def round2_runner():
    global playerX, playerY, playerYSpeed, isJumping, score, weight_level

    show_transition_screen("ROUND 2: RUNNER!", "Dodge goats & grab healthy food!")

    timer = 1800
    playerX = 180
    isJumping = False
    playerYSpeed = 0

    items = []
    last_spawn_time = pygame.time.get_ticks()

    while True:
        screen.blit(background, (0, 0))
        pygame.draw.line(screen, (255, 255, 255), (0, GROUND_LEVEL), (WINWIDTH, GROUND_LEVEL), 4)

        jump_force = min(-18, -38 + (weight_level * 4.5))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if event.key == pygame.K_SPACE and not isJumping:
                    playerYSpeed = jump_force
                    isJumping = True

        current_width = BASE_PLAYER_WIDTH + (weight_level * 38)
        current_height = BASE_PLAYER_HEIGHT + (weight_level * 12)

        if isJumping:
            playerY += playerYSpeed
            playerYSpeed += GRAVITY
            ground_y = GROUND_LEVEL - current_height
            if playerY >= ground_y:
                playerY = ground_y
                playerYSpeed = 0
                isJumping = False
        else:
            playerY = GROUND_LEVEL - current_height

        scaled_player = pygame.transform.scale(imgPlayer_original, (current_width, current_height))
        screen.blit(scaled_player, (playerX, playerY))

        now = pygame.time.get_ticks()
        if now - last_spawn_time >= 1200:
            last_spawn_time = now
            item_type = random.choices(["goat", "healthy", "unhealthy"], weights=[45, 35, 20])[0]
            img_idx = random.randint(0, 3)

            if item_type == "goat":
                spawn_y = GROUND_LEVEL - GOAT_SIZE[1]
                scroll_speed = 22
            elif item_type == "healthy":
                spawn_y = GROUND_LEVEL - 290
                scroll_speed = 18
            else:
                spawn_y = GROUND_LEVEL - 240
                scroll_speed = 18

            items.append([WINWIDTH, spawn_y, scroll_speed, item_type, img_idx])

        active_items = []
        hit_goat = False

        for item in items:
            item[0] -= item[2]
            item_type = item[3]

            if item_type == "goat":
                if isCollision(item[0] + GOAT_SIZE[0] // 2, item[1] + GOAT_SIZE[1] // 2, playerX, playerY, current_width, current_height, extra_radius=5):
                    hit_goat = True
                    break
                if item[0] + GOAT_SIZE[0] > 0:
                    active_items.append(item)
                    screen.blit(imgGoat, (item[0], item[1]))
            else:
                if isCollision(item[0] + FOOD_SIZE[0] // 2, item[1] + FOOD_SIZE[1] // 2, playerX, playerY, current_width, current_height):
                    if item_type == "healthy":
                        score += 10
                        weight_level = max(0, weight_level - 1)
                    else:
                        weight_level = min(MAX_WEIGHT, weight_level + 1)
                    continue
                if item[0] + FOOD_SIZE[0] > 0:
                    active_items.append(item)
                    img = healthyfood_List[item[4]] if item_type == "healthy" else unhealthyfood_List[item[4]]
                    screen.blit(img, (item[0], item[1]))

        items = active_items

        timer -= 1
        if hit_goat or weight_level >= MAX_WEIGHT:
            draw_text("Game Over", game_over_font, (255, 0, 0), screen, 0, 360, center_x=True)
            reason = "You hit a goat!" if hit_goat else "Too heavy to jump!"
            draw_text(reason, font, (255, 255, 100), screen, 0, 500, center_x=True)
            draw_text("Final Score: " + str(score), font, (255, 255, 255), screen, 0, 565, center_x=True)
            pygame.display.update()
            pygame.time.delay(2500)
            return

        if timer <= 0:
            draw_text("You Win!", game_over_font, (50, 255, 50), screen, 0, 380, center_x=True)
            draw_text("Final Score: " + str(score), font, (255, 255, 255), screen, 0, 530, center_x=True)
            pygame.display.update()
            pygame.time.delay(3000)
            return

        draw_text("Round 2", font, (255, 255, 100), screen, 0, 30, center_x=True)
        draw_text("Score: " + str(score), font, (255, 255, 255), screen, 40, 30)
        draw_text("Weight Level: " + str(weight_level), font, (255, 50, 50) if weight_level > 2 else (255, 255, 255), screen, 40, 85)
        draw_text("Timer: " + str(int(timer / 30)), font, (255, 255, 255), screen, WINWIDTH - 260, 30)

        pygame.display.update()
        clock.tick(FPS)

def gameLoop():
    global playerX, playerY, playerXSpeed, playerYSpeed, isJumping, score, weight_level

    score = 0
    weight_level = 0
    timer = 1800
    playerX = WINWIDTH // 2
    playerY = GROUND_LEVEL - BASE_PLAYER_HEIGHT
    isJumping = False
    playerYSpeed = 0
    moving_left = False
    moving_right = False

    healthyFoodX = [random.randint(0, WINWIDTH - FOOD_SIZE[0]) for _ in range(4)]
    healthyFoodY = [random.randint(-350, -100) for _ in range(4)]
    healthyFoodY_speed = [random.randint(6, 13) for _ in range(4)]

    unhealthyFoodX = [random.randint(0, WINWIDTH - FOOD_SIZE[0]) for _ in range(4)]
    unhealthyFoodY = [random.randint(-350, -100) for _ in range(4)]
    unhealthyFoodY_speed = [random.randint(6, 13) for _ in range(4)]

    while True:
        screen.blit(background, (0, 0))
        max_speed = max(12, 28 - (weight_level * 4))
        jump_force = min(-14, -36 + (weight_level * 5.5))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if event.key == pygame.K_a:
                    moving_left = True
                if event.key == pygame.K_d:
                    moving_right = True
                if event.key == pygame.K_SPACE and not isJumping:
                    playerYSpeed = jump_force
                    isJumping = True
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_a:
                    moving_left = False
                if event.key == pygame.K_d:
                    moving_right = False

        playerXSpeed = -max_speed if moving_left else (max_speed if moving_right else 0)
        current_width = BASE_PLAYER_WIDTH + (weight_level * 38)
        current_height = BASE_PLAYER_HEIGHT + (weight_level * 12)

        playerX = max(0, min(WINWIDTH - current_width, playerX + playerXSpeed))

        if isJumping:
            playerY += playerYSpeed
            playerYSpeed += GRAVITY
            ground_y = GROUND_LEVEL - current_height
            if playerY >= ground_y:
                playerY = ground_y
                playerYSpeed = 0
                isJumping = False
        else:
            playerY = GROUND_LEVEL - current_height

        scaled_player = pygame.transform.scale(imgPlayer_original, (current_width, current_height))
        screen.blit(scaled_player, (playerX, playerY))

        for i in range(4):
            healthyFoodY[i] += healthyFoodY_speed[i]
            if healthyFoodY[i] > WINHEIGHT:
                healthyFoodX[i] = random.randint(0, WINWIDTH - FOOD_SIZE[0])
                healthyFoodY[i] = random.randint(-350, -80)
            if isCollision(healthyFoodX[i] + FOOD_SIZE[0] // 2, healthyFoodY[i] + FOOD_SIZE[1] // 2, playerX, playerY, current_width, current_height):
                score += 10
                weight_level = max(0, weight_level - 1)
                healthyFoodX[i] = random.randint(0, WINWIDTH - FOOD_SIZE[0])
                healthyFoodY[i] = random.randint(-350, -80)
            screen.blit(healthyfood_List[i], (healthyFoodX[i], healthyFoodY[i]))

        for j in range(4):
            unhealthyFoodY[j] += unhealthyFoodY_speed[j]
            if unhealthyFoodY[j] > WINHEIGHT:
                unhealthyFoodX[j] = random.randint(0, WINWIDTH - FOOD_SIZE[0])
                unhealthyFoodY[j] = random.randint(-350, -80)
            if isCollision(unhealthyFoodX[j] + FOOD_SIZE[0] // 2, unhealthyFoodY[j] + FOOD_SIZE[1] // 2, playerX, playerY, current_width, current_height):
                weight_level = min(MAX_WEIGHT, weight_level + 1)
                unhealthyFoodX[j] = random.randint(0, WINWIDTH - FOOD_SIZE[0])
                unhealthyFoodY[j] = random.randint(-350, -80)
            screen.blit(unhealthyfood_List[j], (unhealthyFoodX[j], unhealthyFoodY[j]))

        timer -= 1
        if weight_level >= MAX_WEIGHT:
            draw_text("Game Over", game_over_font, (255, 0, 0), screen, 0, 380, center_x=True)
            draw_text("Final Score: " + str(score), font, (255, 255, 255), screen, 0, 530, center_x=True)
            pygame.display.update()
            pygame.time.delay(2500)
            return

        if timer <= 0:
            round2_runner()
            return

        draw_text("Round 1", font, (255, 255, 100), screen, 0, 30, center_x=True)
        draw_text("Score: " + str(score), font, (255, 255, 255), screen, 40, 30)
        draw_text("Weight Level: " + str(weight_level), font, (255, 50, 50) if weight_level > 2 else (255, 255, 255), screen, 40, 85)
        draw_text("Timer: " + str(int(timer / 30)), font, (255, 255, 255), screen, WINWIDTH - 260, 30)

        pygame.display.update()
        clock.tick(FPS)

while True:
    screen.blit(background, (0, 0))
    draw_text("Welcome to Healthy Choices", heading2, (255, 255, 255), screen, 0, 200, center_x=True)

    mx, my = pygame.mouse.get_pos()
    button_1 = pygame.Rect((WINWIDTH // 2) - 200, 460, 400, 100)
    button_2 = pygame.Rect((WINWIDTH // 2) - 200, 620, 400, 100)

    pygame.draw.rect(screen, (50, 50, 50), button_1, border_radius=12)
    pygame.draw.rect(screen, (50, 50, 50), button_2, border_radius=12)

    if button_1.collidepoint((mx, my)) and click:
        click = False
        gameLoop()
    if button_2.collidepoint((mx, my)) and click:
        click = False
        instructions_screen()

    draw_text("Start Game", font, (255, 255, 255), screen, 0, 488, center_x=True)
    draw_text("Instructions", font, (255, 255, 255), screen, 0, 648, center_x=True)

    click = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            click = True

    pygame.display.update()
    clock.tick(FPS)