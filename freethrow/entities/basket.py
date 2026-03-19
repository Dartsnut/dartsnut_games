"""Basket entity: position, size, vibration, drawing."""

import math
import pygame

CENTER_X = 64
START_Y = 100
PLAY_Y = 25
X_MARGIN = 24  # keep basket center inside [X_MARGIN, 128-X_MARGIN]
DRIFT_VX = 22  # pixels per second along x when round >= 7
Y_DRIFT_V0 = 48
Y_DRIFT_DECAY = 0.94
Y_DRIFT_PUSH_DONE = 2.0
Y_DRIFT_RETURN_V = 14
Y_DRIFT_STOP = 0.5
Y_MARGIN = 24


class Basket:
    """Basket state and drawing. y in [PLAY_Y, START_Y]; size in [50, 100]; costume_index 0-3."""

    def __init__(self):
        self.x = CENTER_X
        self.y = START_Y
        self.size = 100
        self.costume_index = 0
        self.vibrating = False
        self.vibrate_t = 0
        self.vibrate_amp = 4
        self.ghost_alpha = 0  # 0=opaque, 100=invisible
        self.shown = True

    def update(self, dt, round=0):
        if self.vibrating:
            # Vibration: 20 -> 18 -> ... -> 0; each step: amp, -2*amp, amp
            self.vibrate_t += dt * 60  # ~1 unit per frame at 60fps
            if self.vibrate_t >= 3:
                self.vibrate_t = 0
                self.vibrate_amp = max(0, self.vibrate_amp - 2)
                if self.vibrate_amp <= 0:
                    self.vibrating = False

        # Round >= 7: drift along x, bounce on edges
        if round >= 7:
            if not getattr(self, "_drift_vx", None):
                self._drift_vx = float(DRIFT_VX)
            M = X_MARGIN
            self.x += self._drift_vx * dt
            if self.x <= M:
                self.x = M
                self._drift_vx = abs(self._drift_vx)
            if self.x >= 128 - M:
                self.x = 128 - M
                self._drift_vx = -abs(self._drift_vx)

        # Y-drift after gorilla hit: push in approach direction, decay, overshoot and settle
        vy = getattr(self, "_y_drift_vy", None)
        phase = getattr(self, "_y_drift_phase", "done")
        if vy is not None and phase != "done":
            self.y += vy * dt
            self._y_drift_vy = vy * Y_DRIFT_DECAY
            self.y = max(PLAY_Y, min(128 - Y_MARGIN, self.y))
            if phase == "push" and abs(self._y_drift_vy) < Y_DRIFT_PUSH_DONE:
                self._y_drift_vy = -math.copysign(Y_DRIFT_RETURN_V, self._y_drift_vy)
                self._y_drift_phase = "return"
            elif phase == "return" and abs(self._y_drift_vy) < Y_DRIFT_STOP:
                self._y_drift_vy = 0
                self._y_drift_phase = "done"

    def get_vibration_offset(self):
        """Current x offset from vibration (-vibrate_amp to +vibrate_amp)."""
        if not self.vibrating:
            return 0
        # 0-1: +amp, 1-2: -2*amp, 2-3: +amp
        t = self.vibrate_t % 3
        if t < 1:
            return int(self.vibrate_amp * (t / 1))
        if t < 2:
            return int(self.vibrate_amp - 2 * self.vibrate_amp * ((t - 1) / 1))
        return int(-self.vibrate_amp + 2 * self.vibrate_amp * ((t - 2) / 1))

    def trigger_hit(self, direction):
        self.vibrating = True
        self.vibrate_t = 0
        self.vibrate_amp = 4
        # Y-drift in gorilla's approach direction; overshoot and settle
        approach_dy = -math.sin(math.radians(90 - direction))
        self._y_drift_vy = approach_dy * Y_DRIFT_V0
        self._y_drift_phase = "push"

    def draw(self, surf, basket_img, ghost_alpha=0):
        if not self.shown or basket_img is None:
            return
        img = basket_img
        if ghost_alpha > 0:
            img = img.copy()
            img.set_alpha(max(0, 255 - int(ghost_alpha * 2.55)))
        w, h = img.get_width(), img.get_height()
        scale = self.size / 100.0
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        img = pygame.transform.scale(img, (nw, nh))
        dx = self.x + self.get_vibration_offset() - nw // 2
        dy = self.y - nh // 2
        surf.blit(img, (dx, dy))
