"""Gorilla: moves from edge toward basket, triggers basket_hit on touch, bounces off and spins while leaving."""

import math
import random

import pygame

import game_config

def _dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


class Gorilla:
    """Spawns at edge (x=±80 or y=±80 in old), moves toward basket, on touch: basket_hit then move away until offstage."""

    def __init__(self, basket_x, basket_y, rng=None):
        self.rng = rng or random.Random()
        self.phase = "approach"  # approach | hit | leave
        self.basket_x = basket_x
        self.basket_y = basket_y

        # Spawn at edge of 128x128: left/right (x=10 or 118, y random) or top/bottom (y=10 or 118, x random)
        if self.rng.choice([True, False]):
            self.x = float(self.rng.choice([10, 118]))
            self.y = float(self.rng.randint(20, 108))
        else:
            self.x = float(self.rng.randint(20, 108))
            self.y = float(self.rng.choice([10, 118]))

        ang = math.atan2(basket_y - self.y, basket_x - self.x)
        self.direction = math.degrees(ang)
        self.rotation = 0.0

    def update(self, dt, basket_x, basket_y, basket_size):
        hit_occurred = False
        rad = math.radians(90 - self.direction)

        if self.phase == "approach":
            self.x += math.cos(rad) * 1.2
            self.y -= math.sin(rad) * 1.2
            d = _dist(self.x, self.y, basket_x, basket_y)
            if d < 15 + basket_size * 0.3:
                self.phase = "hit"
                hit_occurred = True

        elif self.phase == "hit":
            # Reflect direction to bounce away, then leave
            if self.direction < 0:
                self.direction = -180 - self.direction
            else:
                self.direction = 180 - self.direction
            rad = math.radians(90 - self.direction)
            self.phase = "leave"
            self.rotation = 0.0
            # Nudge out of overlap
            self.x += math.cos(rad) * 3
            self.y -= math.sin(rad) * 3

        if self.phase == "leave":
            self.rotation += 200.0 * dt
            rad = math.radians(90 - self.direction)
            off = game_config.BALL_OFFSET * 64 / 120
            self.x += math.cos(rad) * 1.5
            self.y -= math.sin(rad) * 1.5
            if abs(self.x - 64) > off + 20 or abs(self.y - 64) > off + 20:
                self.phase = "done"

        return hit_occurred

    def draw(self, surf, gorilla_img):
        if gorilla_img is None:
            return
        rot = pygame.transform.rotate(gorilla_img, -self.rotation)
        r = rot.get_rect(center=(int(self.x), int(self.y)))
        surf.blit(rot, r)

    def is_done(self):
        return self.phase == "done"
