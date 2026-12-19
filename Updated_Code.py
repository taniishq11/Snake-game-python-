import math
import random
from array import array
from functools import lru_cache

import pygame


# Window and game settings
pygame.mixer.pre_init(22050, -16, 1, 512, allowedchanges=0)
pygame.init()

window_width = 800
window_height = 600

window = pygame.display.set_mode(
    (window_width, window_height)
)

pygame.display.set_caption("Ocean Snake")

clock = pygame.time.Clock()

SIZE = 16

BOARD = pygame.Rect(16, 72, 768, 512)

STEP_MS = round(1000 * SIZE / 150)


# Ocean Theme Colors
DEEP = "#031B34"
BLUE = "#064663"
MINT = "#64FFDA"
CYAN = "#00E5FF"

ORANGE = "#FF6D00"
GOLD = "#FFD54F"
CORAL = "#FF5252"

ICE = "#E0F7FA"
MUTED = "#A2CCDC"


# Monospace Fonts
font_name = "consolas,dejavusansmono,liberationmono,couriernew,monospace"

title = pygame.font.SysFont(font_name, 62, bold=True)
large = pygame.font.SysFont(font_name, 32, bold=True)
medium = pygame.font.SysFont(font_name, 20, bold=True)
small = pygame.font.SysFont(font_name, 17)


# Display text with shadow
def text(message, font, color, x, y):

    label = font.render(message, True, color)

    rect = label.get_rect(center=(x, y))

    window.blit(
        font.render(message, True, "#011225"),
        rect.move(0, 2)
    )

    window.blit(label, rect)


# Generate eating and movement sounds
def make_sounds():

    if not pygame.mixer.get_init():
        return None, None

    rate = pygame.mixer.get_init()[0]

    bell = array("h")
    air = array("h")

    previous = 0

    for i in range(2 * rate):

        t = i / rate

        # Eating sound - Ting
        if t < 0.4:

            wave = (
                math.sin(math.tau * 1046 * t)
                + 0.35 * math.sin(math.tau * 1580 * t)
            )

            bell.append(
                int(
                    12000 * wave
                    * min(1, 300 * t)
                    * math.exp(-14 * t)
                )
            )

        # Snake movement sound - Hiss
        noise = random.uniform(-1, 1)

        breath = (
            0.25
            + 0.75 * math.sin(math.pi * t / 2) ** 2
        )

        air.append(
            int(1250 * breath * (noise - previous))
        )

        previous = noise

    return (
        pygame.mixer.Sound(buffer=bell),
        pygame.mixer.Sound(buffer=air)
    )


ting, hiss = make_sounds()


# Ocean gradient background
def ocean_background():

    sea = pygame.Surface(window.get_size())

    for y in range(window_height):

        color = pygame.Color(BLUE).lerp(
            DEEP, y / window_height
        )

        pygame.draw.line(
            sea, color,
            (0, y), (window_width, y)
        )

    # Underwater lighting
    light = pygame.Surface(
        sea.get_size(), pygame.SRCALPHA
    )

    for x, width in [
        (150, 55),
        (230, 18),
        (580, 95),
        (700, 28),
        (760, 120)
    ]:

        pygame.draw.polygon(
            light,
            (97, 226, 255, 10),
            [
                (x, 0),
                (x + width, 0),
                (x - 165, 600),
                (x - 350, 600)
            ]
        )

    # Decorative bubbles
    rng = random.Random(25)

    for _ in range(58):

        x = rng.choice([
            rng.randrange(15, 165),
            rng.randrange(635, 785)
        ])

        y = rng.randrange(600)

        r = rng.choice([2, 3, 5, 9, 14])

        pygame.draw.circle(
            light,
            (100, 225, 255, 55),
            (x, y),
            r,
            1
        )

        pygame.draw.circle(
            light,
            (190, 255, 255, 95),
            (x - r // 3, y - r // 2),
            1
        )

    sea.blit(light, (0, 0))

    return sea


# Creating glossy orange food
def make_orb(size):

    color = ORANGE
    highlight = GOLD
    shadow = "#A53708"

    tile = pygame.Surface(
        (64, 64), pygame.SRCALPHA
    )

    radius = 32

    pygame.draw.rect(
        tile,
        shadow,
        (0, 0, 64, 64),
        border_radius=radius
    )

    # Gradient shading
    for i in range(18):

        shade = pygame.Color(shadow).lerp(
            color, (i + 1) / 18
        )

        rect = (
            i // 3,
            i // 5,
            64 - i,
            64 - i
        )

        pygame.draw.rect(
            tile,
            shade,
            rect,
            border_radius=radius
        )

    # Glossy highlights
    pygame.draw.ellipse(
        tile, highlight, (11, 8, 30, 12)
    )

    pygame.draw.ellipse(
        tile, ICE, (15, 9, 13, 7)
    )

    return pygame.transform.smoothscale(
        tile, (size, size)
    )


# Drawing food shadow
def draw_piece(image, x, y):

    size = image.get_width()

    pygame.draw.ellipse(
        window,
        "#021B31",
        (x + 1, y + 4, size, size - 1)
    )

    window.blit(image, (x, y))


# Food glow effect
glow = pygame.Surface(
    (80, 80), pygame.SRCALPHA
)

for r in range(39, 0, -1):

    alpha = int(105 * (1 - r / 40) ** 3)

    pygame.draw.circle(
        glow,
        (255, 125, 0, alpha),
        (40, 40),
        r
    )


def draw_food(x, y, image):

    center = image.get_rect(
        topleft=(x, y)
    ).center

    window.blit(
        glow,
        glow.get_rect(center=center)
    )

    draw_piece(image, x, y)


# Creating game background
sea = ocean_background()

board = sea.copy()


# Glowing game boundary
pygame.draw.rect(
    board,
    "#07566F",
    BOARD.inflate(12, 12),
    5,
    border_radius=7
)

pygame.draw.rect(
    board,
    CYAN,
    BOARD.inflate(6, 6),
    2,
    border_radius=4
)


# Gradient inside the playing area
for y in range(BOARD.height):

    shade = pygame.Color("#063652").lerp(
        DEEP, y / BOARD.height
    )

    pygame.draw.line(
        board,
        shade,
        (BOARD.left, BOARD.top + y),
        (BOARD.right - 1, BOARD.top + y)
    )


orb = make_orb(SIZE)

logo_orb = make_orb(25)


# ==========================================
# FIRE DRAGON HEAD
# ==========================================

def dragon_head(surface, center, forward, radius):

    side = pygame.Vector2(
        -forward.y, forward.x
    )

    # Calculate coordinates according to direction
    def point(x, y):

        return center + radius * (
            x * forward + y * side
        )

    def shape(color, coords):

        pygame.draw.polygon(
            surface,
            color,
            [point(x, y) for x, y in coords]
        )

    # Draw both sides of dragon head
    for sign in (-1, 1):

        def half(color, coords):

            shape(
                color,
                [(x, y * sign) for x, y in coords]
            )

        # Red outer head
        half("#FF5526", [
            (-1.55, 1),
            (-0.36, 0.96),
            (0.6, 0.61),
            (1, 0.37),
            (0.95, -0.05),
            (-1.06, -0.05),
            (-0.79, 0.48)
        ])

        # Black inner head
        half("#200B17", [
            (-1.26, 0.92),
            (-0.27, 0.86),
            (0.49, 0.54),
            (0.9, 0.32),
            (0.87, -0.04),
            (-0.84, -0.04),
            (-0.54, 0.52)
        ])

        # Golden horns
        half("#FFCA61", [
            (-1.55, 1),
            (-0.86, 0.93),
            (-1.01, 0.77)
        ])

        # Dark red cheek plates
        half("#A81419", [
            (-1.05, 0.78),
            (0.39, 0.31),
            (-0.61, 0.15)
        ])

        # Red eye outline
        half("#FF390B", [
            (-0.66, 0.67),
            (-0.04, 0.69),
            (0.54, 0.22),
            (-0.28, 0.26)
        ])

        # Glowing golden eyes
        half("#FFF486", [
            (-0.37, 0.60),
            (0.05, 0.58),
            (0.41, 0.29),
            (-0.1, 0.34)
        ])

        # Nostrils
        pygame.draw.circle(
            surface,
            "#FF7231",
            point(0.67, 0.19 * sign),
            max(1, int(radius / 11))
        )

    # Fire marking on forehead
    shape("#ED270B", [
        (-1.15, 0),
        (-0.45, 0.21),
        (0.27, 0),
        (-0.45, -0.21)
    ])

    shape("#FFBA25", [
        (-1.1, 0),
        (-0.57, 0.10),
        (-0.17, 0),
        (-0.57, -0.10)
    ])


# ==========================================
# CONTINUOUS FIRE DRAGON BODY
# ==========================================

@lru_cache(maxsize=2)
def dragon_image(centers, heading, radius):

    # Improve rendering quality
    scale = 3 if len(centers) < 90 else 2

    steps = 10 if len(centers) < 90 else 4

    xs, ys = zip(*centers)

    pad = 2 * radius

    left = min(xs) - pad
    top = min(ys) - pad

    width = max(xs) - left + pad
    height = max(ys) - top + pad

    canvas = pygame.Surface(
        (width * scale, height * scale),
        pygame.SRCALPHA
    )

    points = [
        pygame.Vector2(x - left, y - top) * scale
        for x, y in centers
    ]

    r = radius * scale

    # Creating smooth curves between positions
    path = []

    for i, p in enumerate(points):

        start = (
            (points[i - 1] + p) / 2
            if i else p
        )

        end = (
            (p + points[i + 1]) / 2
            if i + 1 < len(points) else p
        )

        for j in range(steps):

            t = j / steps

            path.append(
                start.lerp(p, t).lerp(
                    p.lerp(end, t), t
                )
            )

    path.append(points[-1])

    forward = pygame.Vector2(heading).normalize()

    # Initial dragon head glow
    if len(points) == 1:

        for factor, alpha in [
            (1.75, 12),
            (1.45, 24),
            (1.15, 45)
        ]:

            pygame.draw.circle(
                canvas,
                (255, 40, 0, alpha),
                points[-1],
                round(r * factor)
            )

    else:

        samples = []

        distance = 0

        tongues = []

        # Creating the internal fire pattern
        for i, p in enumerate(path):

            if i:
                distance += (
                    p.distance_to(path[i - 1]) / r
                )

            tangent = (
                path[min(i + 1, len(path) - 1)]
                - path[max(0, i - 1)]
            )

            normal = pygame.Vector2(
                -tangent.y,
                tangent.x
            ).normalize()

            # Gradually narrowing the tail
            width_at_p = r * min(
                1, 0.13 + distance / 3.5
            )

            # Fire wave pattern
            flame = (
                math.sin(1.9 * distance)
                + 0.45 * math.sin(4.3 * distance)
            )

            core = (
                p + normal
                * width_at_p
                * 0.18
                * flame
            )

            heat = (
                0.83
                + 0.18 * math.sin(2.8 * distance)
                + 0.12 * math.cos(6.7 * distance)
            )

            samples.append(
                (p, width_at_p, core, heat)
            )

            # Creating flame tips
            phase = distance / 2.75

            t = phase % 1

            side = 1 if int(phase) % 2 else -1

            if not tongues or t < tongues[-1][-1][0]:
                tongues.append([])

            tip = (
                core
                + normal
                * side
                * width_at_p
                * (1 - t)
                * (0.65 + 0.16 * math.sin(t * 7))
            )

            tongues[-1].append(
                (t, tip, normal * width_at_p * t)
            )

        # Drawing outer glow and black-red skin
        body_colors = [
            (1.55, (255, 42, 8, 14)),
            (1.24, (255, 48, 4, 38)),
            (1, "#EB341E"),
            (0.89, "#600D18"),
            (0.75, "#180B16")
        ]

        for factor, color in body_colors:

            for p, size, core, heat in samples:

                pygame.draw.circle(
                    canvas,
                    color,
                    p,
                    max(1, round(size * factor))
                )

        # Continuous fire inside the snake
        fire_path = [
            core for _, _, core, _ in samples
        ]

        fire_colors = [
            (0.46, "#620C16"),
            (0.33, "#C2120B"),
            (0.23, "#FF4408"),
            (0.14, "#FF9E11"),
            (0.065, "#FFE27B")
        ]

        for factor, color in fire_colors:

            # Drawing flame branches
            for tongue in tongues:

                if len(tongue) >= 3:

                    left_edge = [
                        p - span * factor
                        for _, p, span in tongue
                    ]

                    right_edge = [
                        p + span * factor
                        for _, p, span in reversed(tongue)
                    ]

                    pygame.draw.polygon(
                        canvas,
                        color,
                        left_edge + right_edge
                    )

            # Connecting the fire core
            if len(centers) < 90:

                pygame.draw.lines(
                    canvas,
                    color,
                    False,
                    fire_path,
                    max(1, round(r * factor * 0.5))
                )

                for p, size, core, heat in samples:

                    pygame.draw.circle(
                        canvas,
                        color,
                        core,
                        max(
                            1,
                            round(size * factor * heat)
                        )
                    )

            else:

                pygame.draw.lines(
                    canvas,
                    color,
                    False,
                    fire_path[:9],
                    max(1, round(r * factor * 0.7))
                )

                pygame.draw.lines(
                    canvas,
                    color,
                    False,
                    fire_path[8:],
                    max(1, round(r * factor * 1.55))
                )

    # Drawing the dragon head
    dragon_head(
        canvas,
        points[-1],
        forward,
        r * 1.12
    )

    # Smooth final rendering
    image = pygame.transform.smoothscale(
        canvas,
        (width, height)
    )

    return image, (left, top)


# Displaying the complete dragon
def draw_dragon(centers, heading, radius):

    image, position = dragon_image(
        centers, heading, radius
    )

    window.blit(image, position)


# ==========================================
# GAME LOGO
# ==========================================

def logo(y):

    text(
        "OCEAN",
        title, ICE, 288, y
    )

    text(
        "SNAKE",
        title, MINT, 512, y
    )

    # Curved dragon illustration
    curve = tuple(
        (
            205 + 10 * i,
            y + 86 + round(
                19 * math.sin(i * math.pi / 15)
            )
        )
        for i in range(35)
    )

    draw_dragon(curve, (1, 0), 16)

    draw_food(
        588, y + 87, logo_orb
    )


# ==========================================
# INSTRUCTIONS SCREEN
# ==========================================

def instructions():

    window.blit(sea, (0, 0))

    logo(79)

    text(
        "HOW TO PLAY",
        medium, MINT, 400, 254
    )

    pygame.draw.line(
        window, "#318299",
        (175, 254), (305, 254)
    )

    pygame.draw.line(
        window, "#318299",
        (495, 254), (625, 254)
    )

    text(
        "WASD or arrow keys to move",
        medium, ICE, 400, 299
    )

    text(
        "Space to pause or resume",
        medium, ICE, 400, 332
    )

    text(
        "Eat an orange orb to grow and earn 1 point.",
        small, MUTED, 400, 385
    )

    text(
        "Avoid the walls and your own tail.",
        small, MUTED, 400, 413
    )

    # Start button shadow
    pygame.draw.rect(
        window,
        "#008F89",
        (219, 467, 362, 54),
        border_radius=12
    )

    # Start button
    pygame.draw.rect(
        window,
        MINT,
        (219, 462, 362, 54),
        border_radius=12
    )

    prompt = medium.render(
        "PRESS ANY KEY TO START",
        True,
        DEEP
    )

    window.blit(
        prompt,
        prompt.get_rect(center=(400, 489))
    )

    text(
        "Esc to exit",
        small, MUTED, 400, 553
    )


# ==========================================
# WELCOME SCREEN
# ==========================================

def welcome(elapsed):

    window.blit(sea, (0, 0))

    text(
        "WELCOME TO",
        medium, ICE, 400, 153
    )

    logo(226)

    # Loading bar background
    pygame.draw.rect(
        window,
        BLUE,
        (264, 430, 272, 6),
        border_radius=3
    )

    # Loading bar progress
    pygame.draw.rect(
        window,
        MINT,
        (264, 430, int(272 * elapsed / 2000), 6),
        border_radius=3
    )


# ==========================================
# FOOD GENERATION
# ==========================================

def place_food():

    # Avoid walls and the snake's body
    occupied = set(snake_body)

    free = [
        (x, y)

        for x in range(
            BOARD.left + 32,
            BOARD.right - 32,
            SIZE
        )

        for y in range(
            BOARD.top + 32,
            BOARD.bottom - 32,
            SIZE
        )

        if (x, y) not in occupied
    ]

    return random.choice(free) if free else None


# ==========================================
# MAIN GAME SCREEN
# ==========================================

def draw_game():

    window.blit(board, (0, 0))

    # Display score
    text(
        f"SCORE  {score:03}",
        medium, ICE, 93, 33
    )

    # Pause message
    if paused:

        text(
            "PAUSED",
            large, GOLD, 400, 33
        )

        text(
            "Space to resume",
            small, ICE, 690, 33
        )

    else:

        if direction == (0, 0):
            hint = "WASD or arrows to move"
        else:
            hint = "OCEAN SNAKE"

        text(
            hint,
            medium, MINT, 400, 33
        )

        text(
            "Space to pause",
            small, ICE, 690, 33
        )

    window.set_clip(BOARD)

    # Drawing food
    draw_food(*food, orb)

    # Get center coordinates of snake positions
    centers = tuple(
        (x + SIZE // 2, y + SIZE // 2)
        for x, y in snake_body
    )

    # Rotate dragon head according to movement
    if len(centers) > 1:

        heading = (
            centers[-1][0] - centers[-2][0],
            centers[-1][1] - centers[-2][1]
        )

    else:

        heading = (
            direction
            if direction != (0, 0)
            else (1, 0)
        )

    # Drawing the continuous fire dragon
    draw_dragon(
        centers,
        heading,
        SIZE // 2
    )

    window.set_clip(None)


# Keyboard Controls
directions = {

    pygame.K_LEFT: (-SIZE, 0),
    pygame.K_a: (-SIZE, 0),

    pygame.K_RIGHT: (SIZE, 0),
    pygame.K_d: (SIZE, 0),

    pygame.K_UP: (0, -SIZE),
    pygame.K_w: (0, -SIZE),

    pygame.K_DOWN: (0, SIZE),
    pygame.K_s: (0, SIZE)

}


# Initial game variables
running = True

screen = "instructions"

paused = False
hissing = False

score = 0

snake_body = [BOARD.center]

direction = (0, 0)

food = place_food()


# ==========================================
# MAIN GAME LOOP
# ==========================================

while running:

    now = pygame.time.get_ticks()

    for event in pygame.event.get():

        # Close game window
        if event.type == pygame.QUIT:

            running = False

        elif event.type == pygame.KEYDOWN:

            # Exit game
            if event.key == pygame.K_ESCAPE:

                running = False

            # Start welcome screen
            elif screen == "instructions":

                screen = "welcome"

                welcome_start = now

            # Gameplay controls
            elif screen == "playing":

                # Pause and resume
                if event.key == pygame.K_SPACE:

                    paused = not paused

                    next_move = now + STEP_MS

                # Snake movement
                elif not paused and event.key in directions:

                    if direction == (0, 0):

                        next_move = now

                    direction = directions[event.key]

    if not running:
        break


    # Display welcome screen for 2 seconds
    if (
        screen == "welcome"
        and now - welcome_start >= 2000
    ):

        screen = "playing"

        next_move = now


    # Updating snake movement
    if (
        screen == "playing"
        and not paused
        and direction != (0, 0)
        and now >= next_move
    ):

        next_move += STEP_MS

        if next_move <= now:
            next_move = now + STEP_MS

        x1, y1 = snake_body[-1]

        dx, dy = direction

        new_head = (
            x1 + dx,
            y1 + dy
        )

        # Wall and self collision
        if (
            not BOARD.collidepoint(new_head)
            or new_head in snake_body[1:]
        ):

            screen = "lost"

        else:

            snake_body.append(new_head)

            # Eating food
            if new_head == food:

                score += 1

                # Play eating sound
                if ting:
                    ting.play()

                food = place_food()

                if food is None:
                    screen = "won"

            else:

                del snake_body[0]


    # Snake movement sound
    moving = (
        screen == "playing"
        and not paused
        and direction != (0, 0)
    )

    if hiss and moving != hissing:

        if moving:

            hiss.play(loops=-1)

        else:

            hiss.stop()

        hissing = moving


    # Display different game screens
    if screen == "instructions":

        instructions()

    elif screen == "welcome":

        welcome(now - welcome_start)

    elif screen == "playing":

        draw_game()

    else:

        # Game Over Screen
        window.blit(sea, (0, 0))

        if screen == "lost":

            text(
                "You lost!",
                title, CORAL, 400, 230
            )

        else:

            text(
                "You won!",
                title, MINT, 400, 230
            )

        text(
            f"Final score: {score}",
            large, ICE, 400, 322
        )

        text(
            "Press Esc to exit",
            medium, MUTED, 400, 400
        )


    # Update display
    pygame.display.flip()

    clock.tick(60)


pygame.quit()
