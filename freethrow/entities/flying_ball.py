"""FlyingBall: spawns along left or bottom edge, direction 45° up-right, removed when off top or right."""

import math
import random

import pygame


class FlyingBall:
    """Spawn at random along left edge (x=0) or bottom edge (y=128); direction 45° up-right."""

    _SPEED = 80.0

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        # Random along left edge (x=0) or bottom edge (y=128)
        if self.rng.choice([True, False]):
            self.x = 0.0
            self.y = float(self.rng.randint(0, 128))
        else:
            self.x = float(self.rng.randint(0, 128))
            self.y = 128.0
        # direction 45: up-right (dx>0, dy<0)
        rad = math.radians(90 - 45)
        self.dx = math.cos(rad) * self._SPEED
        self.dy = -math.sin(rad) * self._SPEED

    def update(self, dt):
        self.x += self.dx * dt
        self.y += self.dy * dt
        return self.x > 152 or self.y < -24

    def draw(self, surf, ball_img):
        if ball_img is None:
            return
        r = ball_img.get_rect(center=(int(self.x), int(self.y)))
        surf.blit(ball_img, r)
