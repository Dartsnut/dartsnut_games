"""Settle state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import TITLE, COUNT_DOWN, DRAW, REGISTER, SUMMARY
from dart_colors import COLOR_RGB


class SettleState(BaseState):
    """Settle state."""

    # Animation constants
    FRAME_DURATION = 0.1  # Seconds per frame

    def __init__(self):
        """Initialize settle state."""
        super().__init__()
        self.winner_info = None

        # Animation state
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        self.anim_finished = False
        self.current_anim_frames = None  # Will be set to blue_win or red_win frames

        # Load animation frames
        self._load_assets()

    def _load_assets(self):
        """Load animation frames for secondary display."""
        assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
        )

        # Load blue_win frames
        self.blue_win_frames = []
        frames_dir = os.path.join(assets_dir, "blue_win")
        frame_idx = 0
        while True:
            path = os.path.join(frames_dir, f"blue_win_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.blue_win_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1

        # Load red_win frames
        self.red_win_frames = []
        frames_dir = os.path.join(assets_dir, "red_win")
        frame_idx = 0
        while True:
            path = os.path.join(frames_dir, f"red_win_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.red_win_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1

        print(f"SettleState: Loaded {len(self.blue_win_frames)} blue_win frames")
        print(f"SettleState: Loaded {len(self.red_win_frames)} red_win frames")

    def on_enter(self):
        """Reset settle state data when entering."""
        self.winner_info = None
        self.data.clear()

        # Reset animation
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        self.anim_finished = False
        self.current_anim_frames = None
        
        # Auto-transition timer
        self.auto_transition_timer = 0.0

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update settle state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        if state_manager and self.winner_info is None:
            draw_state = state_manager.states.get(DRAW)
            if draw_state:
                draw_data = draw_state.get_data()
                if draw_data:
                    self.winner_info = draw_data
                    self.data = draw_data.copy()

                    # Resolve which player (P1 vs P2) won by matching winner RGB to registered colors
                    register_state = state_manager.states.get(REGISTER)
                    register_data = register_state.get_data() if register_state else {}
                    p1_color = register_data.get("p1_color")
                    p2_color = register_data.get("p2_color")
                    winner_rgb = draw_data.get("winner_color_rgb")

                    if winner_rgb is not None and p1_color is not None and winner_rgb == p1_color:
                        # P1 won: blue_win animation, record as "blu" for summary
                        self.current_anim_frames = self.blue_win_frames
                        state_manager.record_win("blu")
                    elif winner_rgb is not None and p2_color is not None and winner_rgb == p2_color:
                        # P2 won: red_win animation, record as "red" for summary
                        self.current_anim_frames = self.red_win_frames
                        state_manager.record_win("red")
                    else:
                        # Fallback (missing register data or no RGB match): play red_win, record P2
                        self.current_anim_frames = self.red_win_frames
                        state_manager.record_win("red")

        # Update animation (play until last frame, then stop)
        if self.current_anim_frames and not self.anim_finished:
            self.anim_frame_timer += dt
            if self.anim_frame_timer >= self.FRAME_DURATION:
                self.anim_frame_timer -= self.FRAME_DURATION
                if self.anim_frame_index < len(self.current_anim_frames) - 1:
                    self.anim_frame_index += 1
                else:
                    self.anim_finished = True

        # Auto-transition after 3 seconds
        if self.winner_info is not None:
            self.auto_transition_timer += dt
            if self.auto_transition_timer >= 3.0 and state_manager:
                # Advance to next level
                if state_manager.advance_level():
                    # Go to countdown for next level
                    state_manager.set_state(COUNT_DOWN)
                else:
                    # All levels complete, go to summary
                    state_manager.set_state(SUMMARY)

    def render(self, main_display, secondary_display, get_font):
        """Render settle state."""
        main_display.fill((20, 20, 40))

        font = get_font(12)
        time_font = get_font(8)

        if not self.winner_info:
            text = font.render("waiting...", True, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        color_name = self.winner_info.get("winner_color_name", "---")
        color_rgb = COLOR_RGB.get(color_name, (255, 255, 255))
        display_name = {
            "red": "red",
            "yel": "yellow",
            "gre": "green",
            "blu": "blue",
        }.get(color_name, color_name.title())

        title_text = font.render(f"{display_name} wins", True, color_rgb)
        title_rect = title_text.get_rect(center=(64, 54))
        main_display.blit(title_text, title_rect)

        time_taken = self.winner_info.get("time_taken", 0.0)
        time_text = time_font.render(f"{time_taken:.2f}s", True, (255, 255, 255))
        time_rect = time_text.get_rect(center=(64, 74))
        main_display.blit(time_text, time_rect)

        # Render animation on secondary display
        secondary_display.fill((0, 0, 0))
        if self.current_anim_frames:
            frame = self.current_anim_frames[self.anim_frame_index]
            secondary_display.blit(frame, (0, 0))
