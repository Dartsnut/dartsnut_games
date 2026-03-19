"""GrandParents: glide to endPos then off screen. costume 'grandma' | 'grandpa'."""

import game_config


class GrandParents:
    """Phase: to_target | to_exit | done. costume: 'grandma' (from left) or 'grandpa' (from right)."""

    def __init__(self, end_x, end_y, from_left, assets, speed_mult=1.0):
        # from_left: True = grandma (from left), False = grandpa (from right)
        self.assets = assets
        self.costume = "grandma" if from_left else "grandpa"
        self.tx = end_x
        self.ty = end_y
        # Start: grandma at left (x~4), grandpa at right (x~124)
        if from_left:
            self.x, self.y = 4.0, 64.0
        else:
            self.x, self.y = 124.0, 64.0
        self.phase = "to_target"
        self.speed = game_config.BALL_SPEED * 60 * 0.5 * speed_mult

    def set_caught(self):
        self.phase = "to_exit"
        self.ex_x = 4 if self.costume == "grandma" else 124
        self.ex_y = 4

    def _move_toward(self, dx, dy, step):
        ax = dx - self.x
        ay = dy - self.y
        d = (ax * ax + ay * ay) ** 0.5
        if d <= step:
            self.x, self.y = dx, dy
            return True
        self.x += ax * step / d
        self.y += ay * step / d
        return False

    def update(self, dt):
        step = self.speed * dt
        if self.phase == "to_target":
            if self._move_toward(self.tx, self.ty, step):
                self.phase = "to_exit"
                if self.costume == "grandma":
                    self.ex_x, self.ex_y = 4, 4
                else:
                    self.ex_x, self.ex_y = 124, 4
        elif self.phase == "to_exit":
            if self._move_toward(self.ex_x, self.ex_y, step):
                self.phase = "done"

    def draw(self, surf):
        img = self.assets.get("grandma" if self.costume == "grandma" else "grandpa")
        if img is None:
            return
        r = img.get_rect(center=(int(self.x), int(self.y)))
        surf.blit(img, r)

    def is_done(self):
        return self.phase == "done"
