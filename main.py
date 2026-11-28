"""
main.py
Главный модуль игры «Астероиды».
"""
import sys
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE,
    COLOR_BLACK, COLOR_WHITE, COLOR_RED, COLOR_GREEN,
    COLOR_YELLOW, COLOR_CYAN,
    INITIAL_LIVES, ASTEROID_SPAWN_INTERVAL, SHIP_FIRE_COOLDOWN,
)
from game_objects import (
    Ship, Asteroid, Rocket, Explosion,
    Starfield, Background, SplashScreen, toroidal_distance,
)


class Game:
    """Главный класс игры."""
    STATE_SPLASH = "splash"
    STATE_PLAYING = "playing"
    STATE_GAME_OVER = "game_over"

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.font_big = pygame.font.Font(None, 80)
        self.state = self.STATE_SPLASH
        self.running = True
        self.ship = None
        self.asteroids = []
        self.rockets = []
        self.explosions = []
        self.background = Background()
        self.starfield = Starfield()
        self.splash = SplashScreen()
        self.score = 0
        self.lives = INITIAL_LIVES
        self.asteroid_spawn_timer = 0
        self.last_fire_time = 0

    def reset_game(self):
        self.ship = Ship(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.asteroids.clear()
        self.rockets.clear()
        self.explosions.clear()
        self.asteroid_spawn_timer = 0

    def start_new_game(self):
        self.score = 0
        self.lives = INITIAL_LIVES
        self.reset_game()
        self.state = self.STATE_PLAYING

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == self.STATE_SPLASH:
                    if self.splash.contains(event.pos[0], event.pos[1]):
                        self.start_new_game()
                elif self.state == self.STATE_GAME_OVER:
                    self.state = self.STATE_SPLASH
            elif event.type == pygame.KEYDOWN:
                if self.state == self.STATE_PLAYING and event.key == pygame.K_SPACE:
                    self.fire_rocket()
                if event.key == pygame.K_ESCAPE:
                    self.running = False

    def handle_continuous_input(self):
        if self.state != self.STATE_PLAYING or not self.ship:
            return
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.ship.rotate(-1)
        if keys[pygame.K_RIGHT]:
            self.ship.rotate(1)
        if keys[pygame.K_UP]:
            self.ship.thrust()

    def fire_rocket(self):
        now = pygame.time.get_ticks()
        if now - self.last_fire_time < SHIP_FIRE_COOLDOWN:
            return
        self.last_fire_time = now
        nx, ny = self.ship.get_nose_position()
        rocket = Rocket(nx, ny, self.ship.angle)
        rocket.vx += self.ship.vx
        rocket.vy += self.ship.vy
        self.rockets.append(rocket)

    def kill_ship(self):
        self.explosions.append(Explosion(self.ship.x, self.ship.y))
        self.lives -= 1
        if self.lives <= 0:
            self.state = self.STATE_GAME_OVER
            self.ship = None
        else:
            self.ship = Ship(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

    def update(self):
        self.background.update()
        self.starfield.update()
        if self.state == self.STATE_SPLASH:
            self.splash.update()
        if self.state != self.STATE_PLAYING:
            return
        self.handle_continuous_input()
        if self.ship:
            self.ship.update()
        for a in self.asteroids:
            a.update()
        for r in self.rockets:
            r.update()
        for e in self.explosions:
            e.update()
        self.rockets = [r for r in self.rockets if r.alive]
        self.explosions = [e for e in self.explosions if e.alive]
        self.asteroid_spawn_timer += self.clock.get_time()
        if self.asteroid_spawn_timer >= ASTEROID_SPAWN_INTERVAL:
            self.asteroid_spawn_timer = 0
            self.asteroids.append(Asteroid())
        self.check_collisions()

    def check_collisions(self):
        if not self.ship:
            return
        for rocket in self.rockets[:]:
            for asteroid in self.asteroids[:]:
                if (toroidal_distance(rocket.x, rocket.y,
                                      asteroid.x, asteroid.y)
                        < rocket.radius + asteroid.radius):
                    rocket.alive = False
                    asteroid.alive = False
                    self.explosions.append(Explosion(asteroid.x, asteroid.y))
                    self.score += 1
                    break
        if self.ship and self.ship.invincible_timer <= 0:
            for asteroid in self.asteroids[:]:
                if (toroidal_distance(self.ship.x, self.ship.y,
                                      asteroid.x, asteroid.y)
                        < self.ship.radius + asteroid.radius):
                    asteroid.alive = False
                    self.kill_ship()
                    break
        self.rockets = [r for r in self.rockets if r.alive]
        self.asteroids = [a for a in self.asteroids if a.alive]

    def draw(self):
        # Фон
        self.background.draw(self.screen)
        # Звёзды поверх фона
        self.starfield.draw(self.screen)

        if self.state == self.STATE_SPLASH:
            self.splash.draw(self.screen)
        elif self.state == self.STATE_PLAYING:
            self.draw_game()
        elif self.state == self.STATE_GAME_OVER:
            self.draw_game()
            self.draw_game_over()

        self.draw_hud()
        pygame.display.flip()

    def draw_game(self):
        for a in self.asteroids:
            a.draw(self.screen)
        for r in self.rockets:
            r.draw(self.screen)
        for e in self.explosions:
            e.draw(self.screen)
        if self.ship:
            self.ship.draw(self.screen)

    def draw_hud(self):
        score_txt = self.font.render(f"SCORE: {self.score}", True, COLOR_WHITE)
        self.screen.blit(score_txt, (20, 15))
        lives_txt = self.font.render(f"LIVES: {self.lives}", True, COLOR_GREEN)
        self.screen.blit(lives_txt, (SCREEN_WIDTH - 150, 15))

    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        go = self.font_big.render("GAME OVER", True, COLOR_RED)
        rect = go.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        self.screen.blit(go, rect)

        hint = self.font.render("Click to return to menu", True, COLOR_WHITE)
        hint_rect = hint.get_rect(center=(SCREEN_WIDTH // 2,
                                          SCREEN_HEIGHT // 2 + 40))
        self.screen.blit(hint, hint_rect)

        final = self.font.render(f"Final Score: {self.score}",
                                 True, COLOR_YELLOW)
        final_rect = final.get_rect(center=(SCREEN_WIDTH // 2,
                                            SCREEN_HEIGHT // 2 + 80))
        self.screen.blit(final, final_rect)


if __name__ == "__main__":
    Game().run()