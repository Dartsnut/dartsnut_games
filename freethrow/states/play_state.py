"""Play state: stage, basket, net, ball, gorilla, grandparents, firework, panel, round."""

import math
import os
import random
import pygame

from state_constants import WIN

from entities.basket import Basket
from entities.net import draw_net, NET_OFFSET_Y
from entities.ball import Ball
from entities.gorilla import Gorilla
from entities.grandparents import GrandParents
from entities.firework import Firework

from .base_state import BaseState


BASKET_IMAGES = ["basket_red", "basket_green", "basket_blue", "basket_yellow"]


class PlayState(BaseState):
    """Main gameplay state."""

    def on_enter(self):
        self.data["basket"] = Basket()
        self.data["ball"] = None
        self.data["gorilla"] = None
        self.data["gorilla_timer"] = 5.0
        self.data["grandparents"] = []
        self.data["fireworks"] = []
        self.data["start_phase"] = "wait1"
        self.data["start_timer"] = 0.0
        # Load sounds (graceful if missing)
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sounds_dir = os.path.join(base, "assets", "sounds")
        self.data["sounds"] = {}
        for key, fname in [("score", "score.mp3"), ("miss", "miss.mp3"), ("bounce", "bounce.mp3")]:
            p = os.path.join(sounds_dir, fname)
            if os.path.exists(p):
                try:
                    self.data["sounds"][key] = pygame.mixer.Sound(p)
                except Exception:
                    self.data["sounds"][key] = None
            else:
                self.data["sounds"][key] = None
        self.data["shake"] = 0.0
        self.data["streak"] = [0, 0, 0, 0]
        self.data["feedback_text"] = None
        self.data["feedback_timer"] = 0.0
        self.data["play_phase"] = "running"
        self.data["darts_used_this_turn"] = 0

    def update(self, button_events, dart_hits=None, active_darts=None, state_manager=None, dt=None, arrow_keys=None):
        if dart_hits is None:
            dart_hits = []
        if dt is None:
            dt = 1.0 / 60.0
        if state_manager is None:
            return

        assets = self.data.get("assets") or {}
        basket = self.data["basket"]
        curr_round = state_manager.var_rounds[state_manager.var_current_player]
        # Basket size: 1-3 = 100, 4+ = 50
        if curr_round <= 3:
            basket.size = 100
        else:
            basket.size = 50

        self.data["var_round"] = curr_round
        self.data["var_player"] = state_manager.var_player
        self.data["var_scores"] = getattr(state_manager, "var_scores", [0, 0, 0, 0]).copy()

        # ----- Start sequence -----
        sp = self.data["start_phase"]
        if sp == "wait1":
            self.data["start_timer"] += dt
            if self.data["start_timer"] >= 1.0:
                self.data["start_phase"] = "glide"
                self.data["start_timer"] = 0.0
        elif sp == "glide":
            self.data["start_timer"] += dt
            basket.y = 100 - 75 * min(1.0, self.data["start_timer"])
            if basket.y <= 25:
                basket.y = 25
                self.data["start_phase"] = "running"
                state_manager.var_running = True

        if sp != "running":
            basket.update(dt, round=curr_round)
            return

        # ----- Handoff: wait for A to switch player -----
        if self.data.get("play_phase") == "player_change":
            if button_events.get("btn_a", False):
                state_manager.var_current_player = self.data["handoff_next"]
                basket.costume_index = self.data["handoff_next"]
                self.data["darts_used_this_turn"] = 0
                self.data["play_phase"] = "running"
                self.data["grandparents"] = []
            return

        # ----- Running -----
        state_manager.var_running = True
        basket.update(dt, round=curr_round)
        bx, by, bsize = basket.x, basket.y, basket.size

        # Decay screen shake
        sh = self.data.get("shake", 0)
        if sh > 0:
            self.data["shake"] = max(0.0, sh - dt)

        # Decay feedback text
        ft = self.data.get("feedback_timer", 0)
        if ft > 0:
            self.data["feedback_timer"] = max(0.0, ft - dt)
            if self.data["feedback_timer"] <= 0:
                self.data["feedback_text"] = None

        # Dart hit: spawn ball if none
        if self.data["ball"] is None:
            for _di, dx, dy in dart_hits:
                b = Ball(dx, dy, basket, assets, curr_round)
                self.data["ball"] = b
                if getattr(b, "gp_shortcut", False):
                    # Target just in front of the basket (92% along the path)
                    ix = b.x + (b.tx - b.x) * 0.92
                    iy = b.y + (b.ty - b.y) * 0.92
                    # Spawn on the opposite side from the ball so they run across to catch
                    from_left = b.x > 64  # ball from right -> grandma on left; ball from left -> grandpa on right
                    self.data["grandparents"].append(
                        GrandParents(ix, iy, from_left, assets, speed_mult=2.0)
                    )
                break

        # GrandParents (update before ball so catch check uses current positions)
        for gp in self.data["grandparents"][:]:
            gp.update(dt)
            if gp.is_done():
                self.data["grandparents"].remove(gp)

        # Catch check: to_target_gp ball overlapping a grandparent right before the basket
        ball = self.data["ball"]
        CATCH_RADIUS = 18
        MIN_BALL_TRAVEL = 20  # ball must move this far before it can be caught
        APPROACH_ZONE = 40  # only catch when ball is within this range of the basket
        if ball is not None and getattr(ball, "phase", None) == "to_target_gp":
            sx = getattr(ball, "start_x", ball.x)
            sy = getattr(ball, "start_y", ball.y)
            if math.hypot(ball.x - sx, ball.y - sy) >= MIN_BALL_TRAVEL:
                if math.hypot(ball.x - bx, ball.y - by) <= APPROACH_ZONE:
                    for gp in self.data["grandparents"]:
                        if gp.is_done():
                            continue
                        if gp.phase not in ("to_target", "to_exit"):
                            continue
                        if math.hypot(ball.x - gp.x, ball.y - gp.y) < CATCH_RADIUS:
                            ball.set_caught()
                            gp.set_caught()
                            break

        # Ball
        if ball is not None:
            ball.update(dt, bx, by, bsize)
            for ev in ball.pop_events():
                if ev == "score":
                    state_manager.var_scores[state_manager.var_current_player] += 1
                    net_y = by + NET_OFFSET_Y
                    self.data["fireworks"].append(Firework(bx, net_y, state_manager.var_current_player))
                    # Combo: extra firework at 2+ scores in a row
                    st = self.data.get("streak", [0, 0, 0, 0])
                    idx = state_manager.var_current_player
                    if idx < len(st):
                        st[idx] = st[idx] + 1
                        if st[idx] >= 2:
                            self.data["fireworks"].append(Firework(bx, net_y, idx))
                    snd = self.data.get("sounds", {}).get("score")
                    if snd:
                        snd.play()
                    self.data["shake"] = 0.2
                elif isinstance(ev, tuple) and ev[0] == "change_player":
                    reason = ev[1]
                    hint = ev[2] if len(ev) > 2 else None
                    if reason == "miss":
                        snd = self.data.get("sounds", {}).get("miss")
                        if snd:
                            snd.play()
                    elif reason == "bounce":
                        snd = self.data.get("sounds", {}).get("bounce")
                        if snd:
                            snd.play()
                    if reason in ("miss", "bounce", "caught"):
                        st = self.data.get("streak", [0, 0, 0, 0])
                        idx = state_manager.var_current_player
                        if idx < len(st):
                            st[idx] = 0
                    if reason in ("miss", "bounce") and hint:
                        self.data["feedback_text"] = hint
                        self.data["feedback_timer"] = 0.8
                    if reason == "score":
                        state_manager.var_rounds[state_manager.var_current_player] += 1
                        if state_manager.var_rounds[state_manager.var_current_player] >= 16:
                            state_manager.var_winning_player = state_manager.var_current_player
                            state_manager.set_state(WIN)
                            return
                        if state_manager.var_player <= 1:
                            self.data["darts_used_this_turn"] = 0
                        else:
                            self.data["handoff_current"] = state_manager.var_current_player
                            self.data["handoff_next"] = (self.data["handoff_current"] + 1) % state_manager.var_player
                            self.data["play_phase"] = "player_change"
                    else:  # miss, bounce, caught
                        self.data["darts_used_this_turn"] += 1
                        if self.data["darts_used_this_turn"] >= 3:
                            self.data["handoff_current"] = state_manager.var_current_player
                            self.data["handoff_next"] = (state_manager.var_current_player + 1) % state_manager.var_player
                            self.data["play_phase"] = "player_change"
            if ball.is_done():
                self.data["ball"] = None

        # Gorilla: curr_round>=13, no gorilla, basket not vibrating, every 5s
        if curr_round >= 13 and self.data["gorilla"] is None and not basket.vibrating:
            self.data["gorilla_timer"] -= dt
            if self.data["gorilla_timer"] <= 0:
                self.data["gorilla_timer"] = 5.0
                self.data["gorilla"] = Gorilla(bx, by)
        g = self.data["gorilla"]
        if g is not None:
            if g.update(dt, bx, by, bsize):
                basket.trigger_hit(g.direction)
            if g.is_done():
                self.data["gorilla"] = None

        # Fireworks
        for fw in self.data["fireworks"][:]:
            if fw.update(dt):
                self.data["fireworks"].remove(fw)

    def render(self, main_display, secondary_display, get_font):
        shake = self.data.get("shake", 0)
        draw_surf = pygame.Surface((128, 128)) if shake > 0 else main_display

        draw_surf.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        assets = self.data.get("assets") or {}
        basket = self.data["basket"]
        bx, by, bsize = basket.x, basket.y, basket.size

        # BG
        bg = assets.get("game_bg")
        if bg:
            draw_surf.blit(bg, (0, 0))

        # Basket (draw first so net appears in front)
        bi = assets.get(BASKET_IMAGES[basket.costume_index % 4])
        basket.draw(draw_surf, bi, 0)

        # Net (in front of basket; scaled with basket)
        draw_net(draw_surf, assets.get("net"), bx, by, bsize, 0)

        # Gorilla
        g = self.data.get("gorilla")
        if g:
            g.draw(draw_surf, assets.get("gorilla"))

        # GrandParents (drawn before ball so ball stays visible on top)
        for gp in self.data.get("grandparents", []):
            gp.draw(draw_surf)

        # Ball (after grandparents so it is not covered when they overlap)
        ball = self.data.get("ball")
        if ball:
            ball.draw(draw_surf, assets.get("ball"), bsize)

        # When ball is dropping into net, draw net again in front so net appears above the ball
        if ball and getattr(ball, "phase", None) == "score_exit":
            draw_net(draw_surf, assets.get("net"), bx, by, bsize, 0)

        # Fireworks
        for fw in self.data.get("fireworks", []):
            fw.draw(draw_surf)

        # Round
        r = self.data.get("var_round", 1)
        f = get_font(10)
        t = f.render(f"Round {r}", False, (255, 255, 255))
        draw_surf.blit(t, (4, 4))

        # Panel: scores for 1-4 players
        vp = self.data.get("var_player", 1)
        sc = self.data.get("var_scores", [0, 0, 0, 0])
        cols = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
        positions = [(120, 120, "bottomright"), (4, 120, "bottomleft"), (120, 4, "topright"), (4, 4, "topleft")]
        for i in range(min(4, vp)):
            x, y, anchor = positions[i]
            tex = f.render(str(sc[i]), False, cols[i])
            r = tex.get_rect(**{anchor: (x, y)})
            draw_surf.blit(tex, r)

        # Feedback: Short, Long, Left, Right, Rim (on miss/bounce)
        fb = self.data.get("feedback_text")
        if fb and self.data.get("feedback_timer", 0) > 0:
            f8 = get_font(8)
            tfb = f8.render(fb, False, (220, 180, 100))
            rfb = tfb.get_rect(center=(64, 64))
            draw_surf.blit(tfb, rfb)

        # Handoff overlay: remove darts / get ready / Press A (1p: only after 3 misses)
        if self.data.get("play_phase") == "player_change":
            overlay = pygame.Surface((128, 128), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            draw_surf.blit(overlay, (0, 0))
            f8 = get_font(8)
            vp = self.data.get("var_player", 1)
            if vp <= 1:
                t1 = f8.render("Remove darts", False, (255, 255, 255))
                t2 = f8.render("Press A to continue", False, (200, 200, 200))
                draw_surf.blit(t1, t1.get_rect(center=(64, 52)))
                draw_surf.blit(t2, t2.get_rect(center=(64, 76)))
            else:
                cur = self.data.get("handoff_current", 0) + 1
                nxt = self.data.get("handoff_next", 0) + 1
                t1 = f8.render(f"Player {cur}: remove darts", False, (255, 255, 255))
                t2 = f8.render(f"Player {nxt}: get ready", False, (255, 255, 255))
                t3 = f8.render("Press A to continue", False, (200, 200, 200))
                draw_surf.blit(t1, t1.get_rect(center=(64, 48)))
                draw_surf.blit(t2, t2.get_rect(center=(64, 64)))
                draw_surf.blit(t3, t3.get_rect(center=(64, 88)))

        if draw_surf is not main_display:
            sx = random.randint(-2, 2)
            sy = random.randint(-2, 2)
            main_display.blit(draw_surf, (sx, sy))

        # Secondary: round
        t2 = get_font(8).render(f"R{r}", False, (200, 200, 200))
        secondary_display.blit(t2, (2, 2))
