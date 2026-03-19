"""Firework: rays from center, move out with wobble, trail particles that fade."""

import math

import pygame

PLAYER_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]


class FireworkParticle:
    """Single ray or trail dot. direction in degrees; moves outward, wobbles. Trail: just fades."""

    def __init__(self, x, y, direction, color, is_trail=False):
        self.x = x
        self.y = y
        self.direction = direction
        self.color = color
        self.is_trail = is_trail
        self.alpha = 255
        self.grace = 0

    def update(self, dt):
        if self.is_trail:
            self.alpha -= 255 * dt * 4
            return self.alpha <= 0
        # move(1) in direction. In Scratch, "direction" is angle; move goes that way.
        # 90 is up. Our y increases down, so we use: dx = sin(rad), dy = -cos(rad) for "up"=smaller y.
        rad = math.radians(90 - self.direction)
        self.x += math.cos(rad) * 1.5
        self.y -= math.sin(rad) * 1.5
        self.grace += 1
        if self.grace > 20:
            self.direction += 2 if self.direction > 0 else -2
        # Done when outside center 63 in old -> our: outside 32..96
        return abs(self.x - 64) > 32 or abs(self.y - 64) > 32


class Firework:
    """Spawns 18 rays at cx,cy with player color. Each ray moves out, spawns trail every 10 steps."""

    def __init__(self, cx, cy, player_index):
        self.particles = []
        self.trails = []
        color = PLAYER_COLORS[player_index % 4]
        for d in range(-180, 180, 20):
            self.particles.append(FireworkParticle(cx, cy, float(d), color, is_trail=False))
        self.count = 0

    def update(self, dt):
        for p in self.particles[:]:
            if p.update(dt):
                self.particles.remove(p)
            else:
                self.count += 1
                if self.count % 10 == 0:
                    self.trails.append(FireworkParticle(p.x, p.y, 0, p.color, is_trail=True))
        for t in self.trails[:]:
            if t.update(dt):
                self.trails.remove(t)
        return len(self.particles) == 0 and len(self.trails) == 0

    def draw(self, surf):
        for p in self.particles:
            r = (int(p.x) - 2, int(p.y) - 2, 4, 4)
            pygame.draw.rect(surf, p.color, r)
        for t in self.trails:
            s = pygame.Surface((2, 2))
            s.fill(t.color)
            s.set_alpha(int(max(0, t.alpha)))
            surf.blit(s, (int(t.x) - 1, int(t.y) - 1))

    def is_done(self):
        return len(self.particles) == 0 and len(self.trails) == 0
