import math
import random
import sys
import pygame

# Display & Time
SCREEN_W, SCREEN_H = 1024, 768
CANVAS_H = 240
CYCLE_DURATION_MS = 40000

#Colors
OCEAN_NIGHT = pygame.Color(12, 36, 99)
OCEAN_DAY = pygame.Color(40, 110, 190)
SAND_LIGHT = (215, 175, 110)
SAND_DARK = (185, 145, 85)
ROCK_MAIN = (95, 95, 115)
ROCK_HIGHLIGHT = (125, 125, 150)
ROCK_OUTLINE = (50, 50, 65)
SEAWEED_MAIN = (28, 145, 65)
SEAWEED_LIGHT = (45, 195, 110)
SEAWEED_DARK = (18, 95, 55)

SEA_CREATURE_PALETTES = {
    "goldfish": {
        "body": (245, 155, 35),
        "shade": (200, 90, 15),
        "outline": (110, 45, 5),
        "accent": (255, 100, 30),
    },
    "blue_tang": {
        "body": (25, 95, 235),
        "shade": (10, 45, 160),
        "outline": (5, 15, 75),
        "accent": (245, 210, 20),
    },
    "jellyfish": {
        "body": (240, 150, 225),
        "shade": (195, 90, 175),
        "outline": (100, 35, 90),
        "accent": (255, 210, 245),
    },
    "crab": {
        "body": (215, 50, 50),
        "shade": (170, 30, 30),
        "outline": (110, 15, 15),
    },
}

SPAWN_POOL = (
    ("goldfish",) * 6
    + ("blue_tang",) * 6
    + ("jellyfish",) * 5
    + ("crab",) * 3
)

SEAWEED_CLUSTERS = (
    (18, 48, 4), (24, 32, 3), (68, 56, 4), (74, 38, 3),
    (79, 24, 3), (138, 44, 4), (144, 62, 4), (195, 34, 3),
    (201, 50, 4), (255, 60, 4), (261, 42, 3), (295, 46, 4),
    (340, 52, 4), (346, 36, 3), (395, 48, 4), (401, 30, 3),
)


def draw_rect(surface, color, rect):
    x, y, w, h = rect
    pygame.draw.rect(surface, color, (int(x), int(y), int(w), int(h)))

def calculate_canvas_width(window_size):
    w, h = window_size
    return int(CANVAS_H * (w / h))

def get_water_color(elapsed_ms):
    cycle_progress = (elapsed_ms / (CYCLE_DURATION_MS * 2)) * math.pi * 2
    day_factor = (math.sin(cycle_progress - math.pi / 2) + 1.0) / 2.0
    return OCEAN_NIGHT.lerp(OCEAN_DAY, day_factor)

class Bubble:
    def __init__(self, max_w):
        self.x = random.randint(0, max_w)
        self.y = random.randint(0, CANVAS_H)
        self.speed = random.uniform(0.3, 0.8)

    def update(self, max_w):
        self.y -= self.speed
        if self.y < -5:
            self.y = CANVAS_H + random.randint(5, 20)
            self.x = random.randint(0, max_w)

    def draw(self, surface):
        wobble = random.choice((-0.5, 0.5)) if random.random() > 0.9 else 0
        draw_rect(surface, (200, 230, 255), (self.x + wobble, self.y, 2, 2))


class TrailParticle:
    def __init__(self, x, y, scared=False, kind="water", move_dir=1):
        self.kind = kind
        self.scared = scared
        self.x = x + random.uniform(-1, 1)
        self.y = y + random.uniform(-1, 1)

        if kind == "sand":
            self.vx = -move_dir * random.uniform(0.15, 0.45)
            self.vy = random.uniform(-0.6, -0.25)
            self.max_life = random.randint(25, 42) if scared else random.randint(18, 30)
        else:
            self.vx = 0
            self.vy = random.uniform(-0.15, 0.05)
            self.max_life = random.randint(35, 60) if scared else random.randint(25, 45)

        self.life = self.max_life

    def update(self):
        self.x += self.vx
        self.y += self.vy

        if self.kind == "sand":
            self.vy += 0.035
            floor_y = CANVAS_H - 12
            if self.y > floor_y:
                self.y = floor_y
                self.vy = 0
                self.vx *= 0.6

        self.life -= 1

    def draw(self, surface, bg_color):
        if self.life <= 0:
            return

        life_ratio = self.life / self.max_life

        if self.kind == "sand":
            size = 2 if (self.scared and life_ratio > 0.6) else 1
            draw_rect(surface, SAND_DARK, (self.x, self.y, size, size))
        else:
            tint = pygame.Color(235, 250, 255) if self.scared else pygame.Color(175, 225, 255)
            size = 2 if (self.scared and life_ratio > 0.5) else 1
            blended_color = bg_color.lerp(tint, life_ratio * 0.75)
            draw_rect(surface, blended_color, (self.x, self.y, size, size))
class SeaCreature:
    HITBOXES = {
        "crab": (16, 12),
        "jellyfish": (12, 16),
    }

    def __init__(self, max_w, species=None):
        self.species = species or random.choice(SPAWN_POOL)
        spawn_offset = 20 if self.species == "crab" else 30

        self.x = random.choice((-spawn_offset, max_w + spawn_offset))
        self.y = (
            CANVAS_H - 18
            if self.species == "crab"
            else random.randint(30, CANVAS_H - 60)
        )
        self.direction = 1 if self.x < 0 else -1

        self.base_speed = (
            random.uniform(0.2, 0.4)
            if self.species == "crab"
            else random.uniform(0.4, 0.9)
        )
        self.speed = self.base_speed
        self.scared = False
        self.scare_timer = 0
        self.dead = False
        self.anim_frame = random.uniform(0, 10)
        self.w, self.h = self.HITBOXES.get(self.species, (18, 14))

    def update(self, trails, max_w):
        self.anim_frame += 0.05

        if self.scared:
            self.speed = self.base_speed * 4.0
            self.scare_timer -= 1
            if self.scare_timer <= 0:
                self.scared = False
                self.speed = self.base_speed

        if self.species == "crab":
            self._update_crab(trails)
        elif self.species == "jellyfish":
            self._update_jellyfish(trails)
        else:
            self._update_fish(trails)

        if (self.direction == 1 and self.x > max_w + 40) or (
            self.direction == -1 and self.x < -40
        ):
            self.dead = True

    def _update_crab(self, trails):
        self.x += self.speed * self.direction
        self.y = (CANVAS_H - 18) + (int(self.anim_frame) % 2)
        if random.random() < (0.45 if self.scared else 0.1):
            foot_x = self.x + (2 if self.direction == 1 else 14)
            trails.append(
                TrailParticle(foot_x, CANVAS_H - 12, self.scared, "sand", self.direction)
            )

    def _update_jellyfish(self, trails):
        self.x += self.speed * self.direction * 0.5
        vertical_bob = (int(self.anim_frame * 1.5) % 2 * 2 - 1) * 0.3
        self.y += vertical_bob
        if random.random() < (0.35 if self.scared else 0.08):
            trails.append(TrailParticle(self.x + 6, self.y + 10, self.scared, "water"))

    def _update_fish(self, trails):
        self.x += self.speed * self.direction
        if random.random() < (0.45 if self.scared else 0.12):
            tail_x = self.x - 2 if self.direction == 1 else self.x + 18
            trails.append(TrailParticle(tail_x, self.y + 7, self.scared, "water"))

    def check_click(self, canvas_x, canvas_y):
        in_x = self.x <= canvas_x <= self.x + self.w
        in_y = self.y <= canvas_y <= self.y + self.h
        if in_x and in_y and not self.scared:
            self.scared = True
            self.scare_timer = 90
            self.direction = random.choice((-1, 1))

    def draw(self, surface):
        frame = int(self.anim_frame) % 2
        facing_left = self.direction == -1
        pal = SEA_CREATURE_PALETTES[self.species]

        if self.species in ("goldfish", "blue_tang"):
            self._draw_fish(surface, pal, frame, facing_left)
        elif self.species == "jellyfish":
            self._draw_jellyfish(surface, pal, frame)
        elif self.species == "crab":
            self._draw_crab(surface, pal)

    def _draw_fish(self, surface, pal, frame, facing_left):
        bx = self.x + (4 if facing_left else 2)
        by = self.y + 3
        body, shade, outline, accent = (
            pal["body"],
            pal["shade"],
            pal["outline"],
            pal["accent"],
        )

        # Body silhouette and shading
        draw_rect(surface, outline, (bx - 1, by, 14, 8))
        draw_rect(surface, outline, (bx, by - 1, 12, 10))
        draw_rect(surface, body, (bx, by, 12, 8))
        draw_rect(surface, shade, (bx + 1, by + 5, 10, 3))

        # Species-specific markings
        if self.species == "goldfish":
            draw_rect(surface, shade, (bx + 4, by + 2, 1, 2))
            draw_rect(surface, shade, (bx + 7, by + 3, 1, 2))
            dorsal_x = bx + (5 if facing_left else 4)
            draw_rect(surface, outline, (dorsal_x, by - 2, 4, 1))
            draw_rect(surface, accent, (dorsal_x + 1, by - 1, 2, 1))
        else:
            snout_x = bx - 2 if facing_left else bx + 12
            draw_rect(surface, outline, (snout_x, by + 2, 2, 4))
            draw_rect(surface, body, (snout_x + (1 if facing_left else 0), by + 3, 1, 2))
            stripe_x = bx + (4 if facing_left else 2)
            draw_rect(surface, (15, 20, 35), (stripe_x, by + 2, 6, 2))

        # Animated tail
        tail_x = bx + 12 if facing_left else bx - 4
        draw_rect(surface, outline, (tail_x, by + 1 + frame, 4, 6))
        draw_rect(surface, accent, (tail_x + (0 if facing_left else 1), by + 2 + frame, 3, 4))

        # Eye and side fin
        eye_x = bx + (1 if facing_left else 9)
        draw_rect(surface, (0, 0, 0), (eye_x, by + 2, 2, 2))

        fin_x = bx + (7 if facing_left else 3)
        fin_outline = shade if self.species == "goldfish" else outline
        fin_fill = body if self.species == "goldfish" else accent
        draw_rect(surface, fin_outline, (fin_x, by + 6, 2, 2))
        fin_inner_offset = 1 if (self.species != "goldfish" and facing_left) else 0
        draw_rect(surface, fin_fill, (fin_x + fin_inner_offset, by + 6, 1, 1))

    def _draw_jellyfish(self, surface, pal, frame):
        jx, jy = self.x, self.y
        body, shade, outline, accent = (
            pal["body"],
            pal["shade"],
            pal["outline"],
            pal["accent"],
        )

        # Jelyfish dome
        draw_rect(surface, outline, (jx + 1, jy, 10, 7))
        draw_rect(surface, outline, (jx, jy + 2, 12, 5))
        draw_rect(surface, body, (jx + 2, jy + 1, 8, 5))
        draw_rect(surface, body, (jx + 1, jy + 3, 10, 3))
        draw_rect(surface, shade, (jx + 2, jy + 4, 8, 2))
        draw_rect(surface, accent, (jx + 2, jy + 1, 4, 1))
        draw_rect(surface, accent, (jx + 1, jy + 2, 1, 2))

        # Jellyfish tentacles
        tentacles = (
            (jx + 2, 5 + frame),
            (jx + 5, 6 - frame),
            (jx + 8, 5 + frame),
        )
        for tentacle_x, length in tentacles:
            draw_rect(surface, outline, (tentacle_x - 1, jy + 6, 3, length))
            draw_rect(surface, body, (tentacle_x, jy + 6, 1, length - 1))

    def _draw_crab(self, surface, pal):
        cx, cy = self.x, self.y
        body, shade, outline = pal["body"], pal["shade"], pal["outline"]

        # Claws
        for offset in (0, 13):
            draw_rect(surface, outline, (cx + offset - 1, cy - 1, 5, 4))
            wrist_offset = 1 if offset == 0 else 0
            draw_rect(surface, outline, (cx + offset + wrist_offset, cy + 3, 2, 2))
            draw_rect(surface, body, (cx + offset, cy - 1, 1, 3))
            draw_rect(surface, body, (cx + offset + 2, cy - 1, 1, 3))
            draw_rect(surface, body, (cx + offset, cy + 1, 3, 2))

        # Shell and eyes
        draw_rect(surface, outline, (cx + 2, cy + 3, 12, 7))
        draw_rect(surface, body, (cx + 3, cy + 4, 10, 5))
        draw_rect(surface, shade, (cx + 3, cy + 7, 10, 2))
        draw_rect(surface, (0, 0, 0), (cx + 5, cy + 2, 1, 2))
        draw_rect(surface, (0, 0, 0), (cx + 10, cy + 2, 1, 2))

        # Legs
        for leg_x, shade_offset in ((cx + 1, 0), (cx + 13, 1)):
            draw_rect(surface, outline, (leg_x, cy + 6, 2, 4))
            draw_rect(surface, shade, (leg_x + shade_offset, cy + 6, 1, 3))


def draw_environment(canvas, canvas_w, sway):
    # Seaweed
    for x, height, width in SEAWEED_CLUSTERS:
        if x >= canvas_w:
            continue
        tip_sway = sway if height > 40 else (sway // 2)
        top_y = CANVAS_H - 12 - height
        draw_rect(canvas, SEAWEED_DARK, (x + tip_sway, top_y, width, height))
        draw_rect(canvas, SEAWEED_MAIN, (x + tip_sway, top_y + 2, width - 1, height - 2))
        draw_rect(canvas, SEAWEED_LIGHT, (x + 1 + tip_sway, top_y + 4, 1, height - 8))

    #Sand
    draw_rect(canvas, SAND_LIGHT, (0, CANVAS_H - 12, canvas_w, 12))
    draw_rect(canvas, SAND_DARK, (0, CANVAS_H - 12, canvas_w, 2))

    for rough_sand in range(12, canvas_w, 35):
        draw_rect(canvas, SAND_DARK, (rough_sand, CANVAS_H - 7, 3, 1))
        draw_rect(canvas, SAND_DARK, (rough_sand + 18, CANVAS_H - 4, 2, 1))

    #Rocks
    rocks = (
        (28, CANVAS_H - 22, 24, 12),
        (canvas_w - 85, CANVAS_H - 20, 32, 10),
    )
    for rx, ry, rw, rh in rocks:
        draw_rect(canvas, ROCK_OUTLINE, (rx - 1, ry, rw + 2, rh))
        draw_rect(canvas, ROCK_OUTLINE, (rx, ry - 1, rw, rh + 2))
        draw_rect(canvas, ROCK_MAIN, (rx, ry, rw, rh))
        draw_rect(canvas, ROCK_HIGHLIGHT, (rx + 2, ry, rw - 6, 2))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Aquarium")
    canvas_w = calculate_canvas_width((SCREEN_W, SCREEN_H))
    canvas = pygame.Surface((canvas_w, CANVAS_H))
    clock = pygame.time.Clock()
    bubbles = [Bubble(canvas_w) for _ in range(18)]
    seacreatures = [SeaCreature(canvas_w) for _ in range(6)]
    trails = []
    elapsed_ms = 0
    sway_angle = 0.0
    fullscreen = False
    running = True

    while running:
        elapsed_ms += clock.tick(60)
        bg_color = get_water_color(elapsed_ms)
        sway_angle += 0.04
        sway = int(math.sin(sway_angle) * 2)

        #Inputs!!!
        for event in pygame.event.get():
            
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                fullscreen = not fullscreen

                if fullscreen:
                    desktop_size = pygame.display.get_desktop_sizes()[0]
                    screen = pygame.display.set_mode(desktop_size, pygame.FULLSCREEN)

                else:
                    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
                canvas_w = calculate_canvas_width(screen.get_size())
                canvas = pygame.Surface((canvas_w, CANVAS_H))

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_x, mouse_y = pygame.mouse.get_pos()
                win_w, win_h = screen.get_size()
                canvas_x = mouse_x * (canvas_w / win_w)
                canvas_y = mouse_y * (CANVAS_H / win_h)

                for creature in seacreatures:
                    creature.check_click(canvas_x, canvas_y)

        #Spawns Sea creatures
        max_sea_creatures = 13 if fullscreen else 10
        if len(seacreatures) < max_sea_creatures and random.random() < 0.015:
            seacreatures.append(SeaCreature(canvas_w))
        for bubble in bubbles:
            bubble.update(canvas_w)
        for creature in seacreatures:
            creature.update(trails, canvas_w)
        for trail in trails:
            trail.update()
        seacreatures = [c for c in seacreatures if not c.dead]
        trails = [t for t in trails if t.life > 0]
        canvas.fill(bg_color)
        draw_environment(canvas, canvas_w, sway)

        for bubble in bubbles:
            bubble.draw(canvas)
        for trail in trails:
            trail.draw(canvas, bg_color)
        for creature in seacreatures:
            creature.draw(canvas)

        pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()