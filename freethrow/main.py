import os
import sys

import numpy as np
import pygame
from pydartsnut import Dartsnut

from asset_manager import load_all_assets
from state_manager import StateManager


class Game:
    def __init__(self):
        pygame.init()
        pygame.font.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass

        self.screen = pygame.display.set_mode((128, 160))
        pygame.display.set_caption("Free Throw")

        self.mainDisplay = self.screen.subsurface((0, 0, 128, 128))
        self.mainDisplay.set_clip((0, 0, 128, 128))

        self.secondaryDisplay = self.screen.subsurface((0, 128, 64, 32))
        self.secondaryDisplay.set_clip((0, 0, 64, 32))

        self.clock = pygame.time.Clock()
        self.running = True
        self.FPS = 60
        self._arrow_keys = []

        self.engine = Dartsnut()
        self._init_font()
        self.state_manager = StateManager(self.engine, None, None)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        assets = load_all_assets(base_dir)

        for name in ["title", "play", "win"]:
            s = self.state_manager.states.get(name)
            if s:
                s.data["assets"] = assets

        self.state_manager.get_current_state().on_enter()

    def handle_events(self):
        self._arrow_keys = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                k = event.key
                if k == pygame.K_UP: self._arrow_keys.append("up")
                elif k == pygame.K_DOWN: self._arrow_keys.append("down")
                elif k == pygame.K_LEFT: self._arrow_keys.append("left")
                elif k == pygame.K_RIGHT: self._arrow_keys.append("right")

    def update(self, dt):
        button_events = self.engine.get_button_events()
        dart_hits = self.engine.get_dart_hits()
        active_darts = self.engine.get_active_darts()
        self.state_manager.update(button_events, dart_hits, active_darts, dt, arrow_keys=self._arrow_keys)

    def render(self):
        current = self.state_manager.get_current_state()
        current.render(self.mainDisplay, self.secondaryDisplay, self.get_font)
        pygame.display.flip()
        self.engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
        )

    def run(self):
        while self.running:
            dt = self.clock.tick(self.FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.render()
        pygame.quit()
        sys.exit()

    def _init_font(self):
        try:
            p = os.path.join(os.path.dirname(__file__), "Silkscreen.ttf")
            if not os.path.exists(p):
                p = os.path.join(os.path.dirname(__file__), "..", "fonttester", "fonts", "Silkscreen.ttf")
            self.font = pygame.font.Font(p, 8) if os.path.exists(p) else pygame.font.Font(None, 12)
        except Exception:
            self.font = pygame.font.Font(None, 12)

    def get_font(self, size):
        try:
            p = os.path.join(os.path.dirname(__file__), "Silkscreen.ttf")
            if not os.path.exists(p):
                p = os.path.join(os.path.dirname(__file__), "..", "fonttester", "fonts", "Silkscreen.ttf")
            return pygame.font.Font(p, size) if os.path.exists(p) else pygame.font.Font(None, size)
        except Exception:
            return pygame.font.Font(None, size)


if __name__ == "__main__":
    Game().run()
