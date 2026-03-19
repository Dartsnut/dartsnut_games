"""Ball entity: moves toward dart target, scores, bounces, or exits."""

import math
import random

import pygame

import game_config

# 128x128: center x=64. Map old x in [-120,120] to our [4,124]; old y -120..148 to our 0..128.
def _old_to_screen_x(old_x):
    return 64 + int(old_x * 64 / 120)

def _old_to_screen_y(old_y):
    # old -120 (top) -> 0, old 148 (bottom) -> 128
    return int((old_y + 120) * 128 / 268)

def _screen_to_old_x(sx):
    return (sx - 64) * 120 / 64

def _screen_to_old_y(sy):
    return sy * 268 / 128 - 120


def _dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


START_Y = 70
DROP_TARGET_Y_OFFSET = 50
OFF_SCREEN_MARGIN = 20


class Ball:
    """
    Phases: to_target | to_target_gp | eval | score_exit | miss_shrink | bounce | exit | caught.
    Events: "score", "change_player", "done".
    """

    def __init__(self, dart_x, dart_y, basket, assets, round_num, rng=None):
        """
        dart_x, dart_y: target in screen 0-127 (we treat as 0-128).
        basket: Basket ref for position/size. If |dart_x-64| < 20*basket.size/100 then start x=dart_x else 4 or 124.
        """
        self.rng = rng or random.Random()
        self.basket = basket
        self.assets = assets
        self.round_num = round_num

        # Clamp dart to 0-127 -> use as-is for target
        self.tx = max(4, min(124, dart_x))
        self.ty = max(10, min(118, dart_y))

        # Start: left or right edge based on dart aim; fly toward (tx, ty)
        self.x = 4 if dart_x < 64 else 124
        self.y = START_Y
        self.start_x, self.start_y = self.x, self.y
        self.size = 24

        self.phase = "to_target"
        self.gp_shortcut = False
        if round_num >= 10 and self.rng.randint(0, 99) < 35:
            self.gp_shortcut = True
            self.phase = "to_target_gp"

        speed = game_config.BALL_SPEED * 60  # pixels per second (approx)
        self.speed = speed * 1.0  # doubled from 0.5

        self.direction = math.degrees(math.atan2(self.ty - self.y, self.tx - self.x))
        self.bounce_count = 0
        self.exit_timer = 0
        self.events = []

    def _move_toward(self, dx, dy, step):
        ax = dx - self.x
        ay = dy - self.y
        d = math.hypot(ax, ay)
        if d <= step:
            self.x, self.y = dx, dy
            return True
        self.x += ax * step / d
        self.y += ay * step / d
        return False

    def _is_off_screen(self):
        M = OFF_SCREEN_MARGIN
        return (
            self.x < -M
            or self.x > 128 + M
            or self.y < -M
            or self.y > 128 + M
        )

    def set_caught(self):
        self.phase = "caught"
        self.caught_timer = 0.25

    def update(self, dt, basket_x, basket_y, basket_size):
        self.events = []
        step = self.speed * dt

        if self.phase == "caught":
            self.caught_timer -= dt
            if self.caught_timer <= 0:
                self.phase = "done"
                self.events.append(("change_player", "caught"))
            return

        if self.phase == "to_target" or self.phase == "to_target_gp":
            # Move toward (tx, ty). For gp_shortcut, grandparents intercept along path; on arrive unc caught -> eval.
            arrived = self._move_toward(self.tx, self.ty, step)
            if arrived:
                self.phase = "eval"
            return

        if self.phase == "eval":
            d = _dist(self.x, self.y, basket_x, basket_y)
            thr20 = 30 * basket_size / 100
            thr70 = 85 * basket_size / 100
            if d <= thr20:
                self.phase = "score_exit"
                self.events.append("score")
            elif d > thr70:
                self.phase = "miss_shrink"
                margin = 8
                if self.y > basket_y + margin:
                    self._last_miss_hint = "Long"
                elif self.y < basket_y - margin:
                    self._last_miss_hint = "Short"
                elif self.x > basket_x + margin:
                    self._last_miss_hint = "Right"
                elif self.x < basket_x - margin:
                    self._last_miss_hint = "Left"
                else:
                    self._last_miss_hint = "Miss"
            else:
                self.phase = "bounce"
                # Bounce away from basket
                ax = self.x - basket_x
                ay = self.y - basket_y
                if math.hypot(ax, ay) >= 1e-6:
                    self.direction = 90 - math.degrees(math.atan2(-ay, ax))
            return

        if self.phase == "score_exit":
            # Drop into the net
            arrived = self._move_toward(basket_x, basket_y + DROP_TARGET_Y_OFFSET, step)
            if arrived:
                self.phase = "done"
                self.events.append(("change_player", "score"))
            return

        if self.phase == "miss_shrink":
            # Total miss: move in direction, shrink, until off screen
            rad = math.radians(90 - self.direction)
            self.x += math.cos(rad) * 3 * 64 / 120
            self.y -= math.sin(rad) * 3 * 64 / 120
            self.size = max(4, self.size - 1)
            if self._is_off_screen():
                self.phase = "exit"
                self._exit_reason = "miss"
                self.exit_timer = 1.0
            return

        if self.phase == "bounce":
            # Miss on basket: move away from basket until off screen
            rad = math.radians(90 - self.direction)
            self.x += math.cos(rad) * 3 * 64 / 120
            self.y -= math.sin(rad) * 3 * 64 / 120
            if self._is_off_screen():
                self.phase = "exit"
                self._exit_reason = "bounce"
                self.exit_timer = 1.0
            return

        if self.phase == "exit":
            self.exit_timer -= dt
            if self.exit_timer <= 0:
                self.phase = "done"
                reason = getattr(self, "_exit_reason", "miss")
                hint = getattr(self, "_last_miss_hint", "Miss") if reason == "miss" else "Rim"
                self.events.append(("change_player", reason, hint))

    def draw(self, surf, ball_img, basket_size=100):
        if ball_img is None:
            return
        if self.phase == "caught":
            return
        w, h = ball_img.get_width(), ball_img.get_height()
        scale = basket_size / 100.0
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        img = pygame.transform.scale(ball_img, (nw, nh))
        surf.blit(img, (self.x - nw // 2, self.y - nh // 2))

    def is_done(self):
        return self.phase == "done"

    def pop_events(self):
        e, self.events = self.events, []
        return e
