"""Win state: trophy, winner text, flying balls, firework; game_reset on dart/btn_a."""

import random

import pygame

from state_constants import TITLE

from entities.firework import Firework
from entities.flying_ball import FlyingBall

from .base_state import BaseState


class WinState(BaseState):
    """Game complete: show winner, trophy, flying balls, firework. game_reset -> TITLE."""

    def on_enter(self):
        self.data["phase"] = "init"
        self.data["timer"] = 0.0
        self.data["winner_index"] = 0
        self.data["trophy_size"] = 0
        self.data["flying_balls"] = []
        self.data["flying_spawn_timer"] = 0.0
        self.data["fireworks"] = []
        self.data["firework_timer"] = 0.0

    def update(self, button_events, dart_hits=None, active_darts=None, state_manager=None, dt=None, arrow_keys=None):
        if dart_hits is None:
            dart_hits = []
        if dt is None:
            dt = 1.0 / 60.0
        if state_manager is None:
            return

        # game_reset on dart or btn_a
        if button_events.get("btn_a", False):
            state_manager.set_state(TITLE)
            return
        for _ in dart_hits:
            state_manager.set_state(TITLE)
            return

        ph = self.data["phase"]
        self.data["timer"] += dt

        if ph == "init":
            wi = getattr(state_manager, "var_winning_player", None)
            if wi is None:
                sc = getattr(state_manager, "var_scores", [0, 0, 0, 0])
                wi = 0
                for i in range(min(4, len(sc))):
                    if sc[i] > sc[wi]:
                        wi = i
            self.data["winner_index"] = wi
            self.data["phase"] = "winner_text"
            self.data["timer"] = 0.0
            return

        if ph == "winner_text":
            if self.data["timer"] >= 2.0:
                self.data["phase"] = "trophy_grow"
                self.data["timer"] = 0.0
                self.data["trophy_size"] = 0
            return

        if ph == "trophy_grow":
            self.data["trophy_size"] = min(100, self.data["trophy_size"] + 100 * dt * 0.6)
            if self.data["trophy_size"] >= 100:
                self.data["phase"] = "show"
                self.data["timer"] = 0.0
            return

        if ph == "show":
            # Flying balls
            self.data["flying_spawn_timer"] += dt
            if self.data["flying_spawn_timer"] >= 0.4:
                self.data["flying_spawn_timer"] = 0.0
                self.data["flying_balls"].append(FlyingBall())

            for fb in self.data["flying_balls"][:]:
                if fb.update(dt):
                    self.data["flying_balls"].remove(fb)

            # Firework every 3s
            self.data["firework_timer"] += dt
            if self.data["firework_timer"] >= 3.0:
                self.data["firework_timer"] = 0.0
                rx = 64 + random.randint(-30, 30)
                ry = 64 + random.randint(-30, 30)
                wi = self.data["winner_index"]
                self.data["fireworks"].append(Firework(rx, ry, wi))

            for fw in self.data["fireworks"][:]:
                if fw.update(dt):
                    self.data["fireworks"].remove(fw)

    def render(self, main_display, secondary_display, get_font):
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        assets = self.data.get("assets") or {}
        ph = self.data.get("phase", "init")
        wi = self.data.get("winner_index", 0)

        if ph == "winner_text" or ph == "init":
            t = get_font(16).render(f"{wi + 1}P wins!", False, (255, 255, 255))
            r = t.get_rect(center=(64, 64))
            main_display.blit(t, r)
            return

        if ph == "trophy_grow" or ph == "show":
            # Trophy
            img = assets.get("trophy")
            if img and self.data.get("trophy_size", 0) > 0:
                r = img.get_rect(center=(64, 56))
                main_display.blit(img, r)

        if ph == "show":
            # Flying balls
            fball = assets.get("flying_ball")
            for fb in self.data.get("flying_balls", []):
                fb.draw(main_display, fball)

            # Fireworks
            for fw in self.data.get("fireworks", []):
                fw.draw(main_display)

        # Hint
        t = get_font(8).render("Press A or dart", False, (180, 180, 180))
        main_display.blit(t, (24, 108))
