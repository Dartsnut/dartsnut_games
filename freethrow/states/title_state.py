"""Title state: logo, player count 1-4, flying balls, start on btn_a."""

import math

import pygame

from state_constants import PLAY

from .base_state import BaseState

# 2x2 grid at bottom, above "Press A to start" (y=108). Layout: [1] [2] / [3] [4]
ZONE_1P = (4, 78, 58, 14)  # top-left
ZONE_2P = (66, 78, 58, 14)  # top-right
ZONE_3P = (4, 92, 58, 14)  # bottom-left
ZONE_4P = (66, 92, 58, 14)  # bottom-right


class TitleState(BaseState):
    """Title screen with player count selection and flying balls."""

    def __init__(self):
        super().__init__()
        self.data["flying_balls"] = []
        self.data["flying_spawn_timer"] = 0.0
        self.data["hint_timer"] = 0.0

    def on_enter(self):
        self.data["flying_balls"] = []
        self.data["flying_spawn_timer"] = 0.0
        self.data["hint_timer"] = 0.0

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
        arrow_keys=None,
    ):
        if dt is None:
            dt = 1.0 / 60.0
        if state_manager is None:
            return

        # Collect arrow directions from keyboard (arrow_keys) and d-pad (button_events)
        arrows = set(arrow_keys or [])
        for k, v in (
            ("btn_up", "up"),
            ("btn_down", "down"),
            ("btn_left", "left"),
            ("btn_right", "right"),
            ("up", "up"),
            ("down", "down"),
            ("left", "left"),
            ("right", "right"),
        ):
            if button_events.get(k):
                arrows.add(v)

        # 2x2 grid nav: [1][2] / [3][4]. right:1->2,3->4; left:2->1,4->3; down:1->3,2->4; up:3->1,4->2
        vp = state_manager.var_player
        if "right" in arrows:
            if vp == 1:
                state_manager.var_player = 2
            elif vp == 3:
                state_manager.var_player = 4
        if "left" in arrows:
            if vp == 2:
                state_manager.var_player = 1
            elif vp == 4:
                state_manager.var_player = 3
        if "down" in arrows:
            if vp == 1:
                state_manager.var_player = 3
            elif vp == 2:
                state_manager.var_player = 4
        if "up" in arrows:
            if vp == 3:
                state_manager.var_player = 1
            elif vp == 4:
                state_manager.var_player = 2

        # btn_a -> start (go to PLAY)
        if button_events.get("btn_a", False):
            state_manager.set_state(PLAY)

        self.data["var_player"] = state_manager.var_player

        # Flying balls spawn
        from entities.flying_ball import FlyingBall

        self.data["flying_spawn_timer"] += dt
        if self.data["flying_spawn_timer"] >= 0.4:
            self.data["flying_spawn_timer"] = 0.0
            self.data["flying_balls"].append(FlyingBall())

        for fb in self.data["flying_balls"][:]:
            if fb.update(dt):
                self.data["flying_balls"].remove(fb)

        self.data["hint_timer"] = self.data.get("hint_timer", 0.0) + dt

    def render(self, main_display, secondary_display, get_font):
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        assets = self.data.get("assets") or {}
        # BG
        bg = assets.get("start_1")
        if bg:
            main_display.blit(bg, (0, 0))

        # Logo at center
        logo = assets.get("logo")
        if logo:
            r = logo.get_rect(midtop=(64, 8))
            main_display.blit(logo, r)

        # Flying balls
        fball = assets.get("flying_ball")
        for fb in self.data.get("flying_balls", []):
            fb.draw(main_display, fball)

        # Player 1-4 labels at bottom, above "Press A to start"; retro block cursor + highlight for selected
        LABELS = ("1 player", "2 players", "3 players", "4 players")
        vp = self.data.get("var_player", 1)
        f = get_font(8)
        CURSOR_COLOR = (255, 200, 80)  # amber
        for i, (zx, zy, zw, zh) in enumerate([ZONE_1P, ZONE_2P, ZONE_3P, ZONE_4P], 1):
            selected = vp == i
            color = (255, 255, 255) if selected else (110, 110, 110)
            t = f.render(LABELS[i - 1], False, color)
            r = t.get_rect(center=(zx + zw // 2, zy + zh // 2))
            main_display.blit(t, r)
            if selected:
                # block cursor to the left of the cell
                pygame.draw.rect(main_display, CURSOR_COLOR, (zx + 2, zy + (zh - 10) // 2, 3, 10))

        # Hint: "Press A to start" with a soft pulse
        f = get_font(8)
        ht = self.data.get("hint_timer", 0.0)
        g = int(180 + 50 * math.sin(ht * 3.5))
        g = max(120, min(230, g))
        t = f.render("Press A to start", False, (g, g, g))
        main_display.blit(t, (20, 108))
