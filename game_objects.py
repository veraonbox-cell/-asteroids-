"""
game_objects.py
Иерархия классов игровых объектов.
"""
import math
import random
import os
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_WHITE, COLOR_GRAY, COLOR_RED, COLOR_ORANGE,
    COLOR_YELLOW, COLOR_CYAN, COLOR_MAGENTA, COLOR_DEEP_SPACE,
    BACKGROUND_IMAGE, BACKGROUND_SCROLL_SPEED,
    STAR_COUNT, STAR_MIN_SIZE, STAR_MAX_SIZE,
    STAR_MIN_SPEED, STAR_MAX_SPEED,
    STAR_MIN_BRIGHTNESS, STAR_MAX_BRIGHTNESS,
    SHIP_IMAGE, SHIP_IMAGE_SIZE, SHIP_IMAGE_ROTATION,
    SHIP_ROTATION_SPEED, SHIP_ACCELERATION,
    SHIP_MAX_SPEED, SHIP_FRICTION, SHIP_TRIANGLE_SIZE,
    ROCKET_SPEED, ROCKET_LIFETIME, ROCKET_SIZE,
    ASTEROID_IMAGE, ASTEROID_MIN_SPEED, ASTEROID_MAX_SPEED,
    ASTEROID_MIN_ROTATION, ASTEROID_MAX_ROTATION,
    ASTEROID_MIN_SIZE, ASTEROID_MAX_SIZE, ASTEROID_VERTICES,
    EXPLOSION_FRAMES, EXPLOSION_FRAME_DURATION, EXPLOSION_MAX_RADIUS,
    INVINCIBILITY_TIME,
    SPLASH_WIDTH, SPLASH_HEIGHT,
)


# ===========================================================================
# Вспомогательные функции
# ===========================================================================
def toroidal_wrap(x, y):
    """Тороидальное замыкание координат."""
    return x % SCREEN_WIDTH, y % SCREEN_HEIGHT


def toroidal_distance(x1, y1, x2, y2):
    """Расстояние между точками с учётом тороидальной геометрии."""
    dx = min(abs(x2 - x1), SCREEN_WIDTH - abs(x2 - x1))
    dy = min(abs(y2 - y1), SCREEN_HEIGHT - abs(y2 - y1))
    return math.hypot(dx, dy)


def draw_glow_text(surface, font, text, color, x, y,
                   glow_color=None, glow_layers=3, glow_offset=2):
    """Отрисовка текста с неоновым свечением."""
    if glow_color is None:
        glow_color = color
    for i in range(glow_layers, 0, -1):
        alpha = max(30, 180 // i)
        glow_surf = font.render(text, True, glow_color)
        glow_surf.set_alpha(alpha)
        for dx, dy in [(i * glow_offset, 0), (-i * glow_offset, 0),
                       (0, i * glow_offset), (0, -i * glow_offset)]:
            rect = glow_surf.get_rect(center=(x + dx, y + dy))
            surface.blit(glow_surf, rect)
    text_surf = font.render(text, True, color)
    rect = text_surf.get_rect(center=(x, y))
    surface.blit(text_surf, rect)


# ===========================================================================
# Фоновое изображение (cosmos.jpg)
# ===========================================================================
class Background:
    """
    Статичный или скроллящийся фон из cosmos.jpg.
    Два слоя для бесшовной прокрутки.
    """
    def __init__(self):
        self.image = None
        self.scroll_y = 0.0
        self.loaded = False
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            path = os.path.join(base_dir, BACKGROUND_IMAGE)
            if os.path.exists(path):
                self.image = pygame.image.load(path).convert()
                self.image = pygame.transform.scale(
                    self.image, (SCREEN_WIDTH, SCREEN_HEIGHT)
                )
                self.loaded = True
                print(f"✅ Фон загружен: {BACKGROUND_IMAGE}")
            else:
                print(f"⚠️  {BACKGROUND_IMAGE} не найден, используется цвет")
        except Exception as e:
            print(f"⚠️  Ошибка загрузки фона: {e}")

    def update(self):
        if self.loaded:
            self.scroll_y += BACKGROUND_SCROLL_SPEED
            if self.scroll_y >= SCREEN_HEIGHT:
                self.scroll_y = 0.0

    def draw(self, surface):
        if not self.loaded:
            surface.fill(COLOR_DEEP_SPACE)
            return
        y = int(self.scroll_y)
        surface.blit(self.image, (0, y - SCREEN_HEIGHT))
        surface.blit(self.image, (0, y))


# ===========================================================================
# Звёздное небо (поверх фона, сверху вниз)
# ===========================================================================
class Starfield:
    """Звёзды, дрейфующие сверху вниз с мерцанием."""
    def __init__(self):
        self.stars = []
        for _ in range(STAR_COUNT):
            self.stars.append(self._make_star(
                random.uniform(0, SCREEN_WIDTH),
                random.uniform(0, SCREEN_HEIGHT)
            ))

    def _make_star(self, x, y):
        return {
            'x': float(x),
            'y': float(y),
            'size': random.randint(STAR_MIN_SIZE, STAR_MAX_SIZE),
            'brightness': random.randint(STAR_MIN_BRIGHTNESS, STAR_MAX_BRIGHTNESS),
            'speed': random.uniform(STAR_MIN_SPEED, STAR_MAX_SPEED),
            'twinkle': random.uniform(0, 2 * math.pi),
        }

    def update(self):
        for star in self.stars:
            star['y'] += star['speed']
            star['twinkle'] += 0.05
            if star['y'] > SCREEN_HEIGHT + 5:
                star['y'] = -5
                star['x'] = random.uniform(0, SCREEN_WIDTH)
                star['brightness'] = random.randint(
                    STAR_MIN_BRIGHTNESS, STAR_MAX_BRIGHTNESS)

    def draw(self, surface):
        for star in self.stars:
            flicker = 0.85 + 0.15 * math.sin(star['twinkle'])
            b = int(star['brightness'] * flicker)
            color = (b, b, min(255, b + 20))
            pygame.draw.circle(surface, color,
                               (int(star['x']), int(star['y'])), star['size'])


# ===========================================================================
# Корабль
# ===========================================================================
class Ship:
    """Корабль игрока (из картинки или треугольник)."""
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 0.0
        self.radius = SHIP_IMAGE_SIZE // 2
        self.thrusting = False
        self.invincible_timer = INVINCIBILITY_TIME
        self.alive = True
        self.use_image = False
        self.ship_image = None
        self._rotated_cache = {}

        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            image_path = os.path.join(base_dir, SHIP_IMAGE)
            if os.path.exists(image_path):
                original = pygame.image.load(image_path).convert_alpha()
                if SHIP_IMAGE_ROTATION != 0:
                    original = pygame.transform.rotate(original, SHIP_IMAGE_ROTATION)
                self.ship_image = pygame.transform.smoothscale(
                    original, (SHIP_IMAGE_SIZE, SHIP_IMAGE_SIZE)
                )
                self.use_image = True
                print(f"✅ Корабль загружен из {SHIP_IMAGE}")
            else:
                print(f"⚠️  {SHIP_IMAGE} не найден, треугольник")
        except Exception as e:
            print(f"⚠️  Ошибка загрузки корабля: {e}")

    def rotate(self, direction):
        self.angle += SHIP_ROTATION_SPEED * direction

    def thrust(self):
        self.thrusting = True
        rad = math.radians(self.angle)
        self.vx += SHIP_ACCELERATION * math.sin(rad)
        self.vy -= SHIP_ACCELERATION * math.cos(rad)
        speed = math.hypot(self.vx, self.vy)
        if speed > SHIP_MAX_SPEED:
            scale = SHIP_MAX_SPEED / speed
            self.vx *= scale
            self.vy *= scale

    def apply_friction(self):
        self.vx *= SHIP_FRICTION
        self.vy *= SHIP_FRICTION
        if math.hypot(self.vx, self.vy) < 0.01:
            self.vx = self.vy = 0.0

    def get_nose_position(self):
        rad = math.radians(self.angle)
        return (self.x + self.radius * math.sin(rad),
                self.y - self.radius * math.cos(rad))

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.x, self.y = toroidal_wrap(self.x, self.y)
        self.apply_friction()
        self.thrusting = False
        if self.invincible_timer > 0:
            self.invincible_timer -= 1

    def _get_rotated_image(self):
        key = int(self.angle) % 360
        if key not in self._rotated_cache:
            self._rotated_cache[key] = pygame.transform.rotate(
                self.ship_image, -self.angle
            )
        return self._rotated_cache[key]

    def draw(self, surface):
        if self.invincible_timer > 0 and (self.invincible_timer // 5) % 2 == 0:
            return
        if self.use_image and self.ship_image:
            rotated = self._get_rotated_image()
            rect = rotated.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(rotated, rect)
        else:
            self._draw_triangle(surface)
        if self.thrusting:
            self._draw_thrust(surface)

    def _draw_triangle(self, surface):
        size = SHIP_TRIANGLE_SIZE
        points = [(0, -size), (-size * 0.7, size * 0.8), (size * 0.7, size * 0.8)]
        rad = math.radians(self.angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        rotated = []
        for px, py in points:
            rx = px * cos_a - py * sin_a
            ry = px * sin_a + py * cos_a
            rotated.append((self.x + rx, self.y + ry))
        pygame.draw.polygon(surface, COLOR_CYAN, rotated)
        pygame.draw.polygon(surface, COLOR_WHITE, rotated, 2)

    def _draw_thrust(self, surface):
        rad = math.radians(self.angle)
        offset = self.radius + 2
        fx = self.x - offset * math.sin(rad)
        fy = self.y + offset * math.cos(rad)
        flame_size = 18
        points = [
            (fx, fy),
            (fx + flame_size * math.sin(rad) - 6 * math.cos(rad),
             fy - flame_size * math.cos(rad) - 6 * math.sin(rad)),
            (fx + flame_size * math.sin(rad) + 6 * math.cos(rad),
             fy - flame_size * math.cos(rad) + 6 * math.sin(rad)),
        ]
        pygame.draw.polygon(surface, COLOR_ORANGE, points)
        inner = [
            (fx, fy),
            (fx + (flame_size * 0.6) * math.sin(rad) - 3 * math.cos(rad),
             fy - (flame_size * 0.6) * math.cos(rad) - 3 * math.sin(rad)),
            (fx + (flame_size * 0.6) * math.sin(rad) + 3 * math.cos(rad),
             fy - (flame_size * 0.6) * math.cos(rad) + 3 * math.sin(rad)),
        ]
        pygame.draw.polygon(surface, COLOR_YELLOW, inner)


# ===========================================================================
# Астероид (из картинки с fallback на многоугольник)
# ===========================================================================
class Asteroid:
    """Астероид — изображение или процедурный многоугольник."""
    def __init__(self, x=None, y=None):
        self.x = float(x if x is not None else random.randint(0, SCREEN_WIDTH))
        self.y = float(y if y is not None else random.randint(0, SCREEN_HEIGHT))
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 0.0
        self.angular_speed = random.uniform(ASTEROID_MIN_ROTATION,
                                            ASTEROID_MAX_ROTATION)
        self.radius = random.randint(ASTEROID_MIN_SIZE, ASTEROID_MAX_SIZE)
        self.alive = True
        self.use_image = False
        self.asteroid_image = None
        self._rotated_cache = {}

        speed = random.uniform(ASTEROID_MIN_SPEED, ASTEROID_MAX_SPEED)
        direction = random.uniform(0, 2 * math.pi)
        self.vx = speed * math.cos(direction)
        self.vy = speed * math.sin(direction)

        # Попытка загрузить изображение
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            path = os.path.join(base_dir, ASTEROID_IMAGE)
            if os.path.exists(path):
                original = pygame.image.load(path).convert_alpha()
                self.asteroid_image = pygame.transform.smoothscale(
                    original, (self.radius * 2, self.radius * 2)
                )
                self.use_image = True
        except Exception:
            pass

        # Fallback: процедурные вершины
        self.vertices = []
        for i in range(ASTEROID_VERTICES):
            a = 2 * math.pi * i / ASTEROID_VERTICES
            r = self.radius * random.uniform(0.75, 1.15)
            self.vertices.append((r * math.cos(a), r * math.sin(a)))

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.angle += self.angular_speed
        self.x, self.y = toroidal_wrap(self.x, self.y)

    def _get_rotated_image(self):
        key = int(self.angle) % 360
        if key not in self._rotated_cache:
            self._rotated_cache[key] = pygame.transform.rotate(
                self.asteroid_image, -self.angle
            )
        return self._rotated_cache[key]

    def draw(self, surface):
        if self.use_image and self.asteroid_image:
            rotated = self._get_rotated_image()
            rect = rotated.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(rotated, rect)
        else:
            rad = math.radians(self.angle)
            cos_a, sin_a = math.cos(rad), math.sin(rad)
            rotated = []
            for vx, vy in self.vertices:
                rx = vx * cos_a - vy * sin_a
                ry = vx * sin_a + vy * cos_a
                rotated.append((self.x + rx, self.y + ry))
            pygame.draw.polygon(surface, COLOR_GRAY, rotated)
            pygame.draw.polygon(surface, COLOR_WHITE, rotated, 2)


# ===========================================================================
# Ракета
# ===========================================================================
class Rocket:
    """Ракета с ограниченным временем жизни."""
    def __init__(self, x, y, angle):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.angle = angle
        self.radius = ROCKET_SIZE
        self.lifetime = ROCKET_LIFETIME
        self.alive = True
        rad = math.radians(angle)
        self.vx = ROCKET_SPEED * math.sin(rad)
        self.vy = -ROCKET_SPEED * math.cos(rad)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.x, self.y = toroidal_wrap(self.x, self.y)
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface):
        pygame.draw.circle(surface, COLOR_YELLOW,
                           (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, COLOR_WHITE,
                           (int(self.x), int(self.y)), max(1, self.radius - 1))


# ===========================================================================
# Взрыв
# ===========================================================================
class Explosion:
    """Анимация взрыва."""
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.frame = 0
        self.timer = 0
        self.alive = True

    def update(self):
        self.timer += 1
        if self.timer >= EXPLOSION_FRAME_DURATION:
            self.timer = 0
            self.frame += 1
            if self.frame >= EXPLOSION_FRAMES:
                self.alive = False

    def draw(self, surface):
        progress = self.frame / EXPLOSION_FRAMES
        radius = int(EXPLOSION_MAX_RADIUS * progress)
        color = (255, int(255 * (1 - progress)), 0)
        if radius > 0:
            pygame.draw.circle(surface, color,
                               (int(self.x), int(self.y)), radius)
            inner = max(1, radius // 2)
            pygame.draw.circle(surface, COLOR_YELLOW,
                               (int(self.x), int(self.y)), inner)


# ===========================================================================
# Неоновая заставка
# ===========================================================================
class SplashScreen:
    """Неоновая заставка без смайликов, лаконичная и привлекательная."""
    def __init__(self):
        self.width = SPLASH_WIDTH
        self.height = SPLASH_HEIGHT
        self.x = (SCREEN_WIDTH - self.width) // 2
        self.y = (SCREEN_HEIGHT - self.height) // 2
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.pulse = 0.0

    def update(self):
        self.pulse += 0.08

    def draw(self, surface):
        # Полупрозрачный тёмный фон
        splash_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        splash_surf.fill((8, 8, 25, 230))
        surface.blit(splash_surf, (self.x, self.y))

        # Внешняя неоновая рамка (magenta)
        outer_rect = self.rect.inflate(10, 10)
        pygame.draw.rect(surface, COLOR_MAGENTA, outer_rect, 2)
        # Внутренняя рамка (cyan)
        pygame.draw.rect(surface, COLOR_CYAN, self.rect, 2)

        # Угловые акценты
        corner_size = 12
        for cx, cy in [(self.x, self.y),
                       (self.x + self.width, self.y),
                       (self.x, self.y + self.height),
                       (self.x + self.width, self.y + self.height)]:
            pygame.draw.circle(surface, COLOR_MAGENTA, (cx, cy), 3)

        # Заголовок с неоновым свечением
        font_title = pygame.font.Font(None, 76)
        cx = self.x + self.width // 2
        draw_glow_text(surface, font_title, "ASTEROIDS",
                       COLOR_WHITE, cx, self.y + 70,
                       glow_color=COLOR_CYAN, glow_layers=4, glow_offset=3)

        # Подзаголовок
        font_sub = pygame.font.Font(None, 22)
        sub = font_sub.render("SPACE ARCADE", True, COLOR_MAGENTA)
        sub_rect = sub.get_rect(center=(cx, self.y + 105))
        surface.blit(sub, sub_rect)

        # Разделитель
        line_y = self.y + 125
        pygame.draw.line(surface, COLOR_CYAN,
                         (self.x + 40, line_y),
                         (self.x + self.width - 40, line_y), 1)

        # Кнопка START с пульсацией
        alpha = 180 + int(75 * math.sin(self.pulse))
        font_btn = pygame.font.Font(None, 32)
        btn_text = font_btn.render("[ CLICK TO START ]", True, COLOR_YELLOW)
        btn_text.set_alpha(alpha)
        btn_rect = btn_text.get_rect(center=(cx, self.y + 155))
        surface.blit(btn_text, btn_rect)

        # Блок управления
        font_info = pygame.font.Font(None, 22)
        font_key = pygame.font.Font(None, 22)

        controls_y = self.y + 190
        draw_glow_text(surface, font_info, "CONTROLS",
                       COLOR_CYAN, cx, controls_y,
                       glow_color=COLOR_CYAN, glow_layers=2, glow_offset=1)

        lines = [
            ("LEFT / RIGHT", "rotate"),
            ("UP", "thrust"),
            ("SPACE", "fire"),
        ]
        y_off = controls_y + 25
        for key, action in lines:
            k_surf = font_key.render(key, True, COLOR_MAGENTA)
            a_surf = font_info.render(action, True, COLOR_GRAY)
            k_rect = k_surf.get_rect(center=(cx - 60, y_off))
            a_rect = a_surf.get_rect(center=(cx + 60, y_off))
            surface.blit(k_surf, k_rect)
            surface.blit(a_surf, a_rect)
            y_off += 22

    def contains(self, x, y):
        return self.rect.collidepoint(x, y)