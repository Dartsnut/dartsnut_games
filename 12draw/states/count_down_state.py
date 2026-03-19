"""Count down state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import DRAW


class CountDownState(BaseState):
    """Count down state."""

    # Animation constants
    FRAME_DURATION = 0.1  # Seconds per frame

    def __init__(self):
        """Initialize count down state."""
        super().__init__()
        self.countdown_started = False
        self.countdown_timer = 0.0
        
        # Animation state
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        self.anim_finished = False
        
        # Load animation frames
        self._load_assets()

    def _load_assets(self):
        """Load animation frames for secondary display."""
        assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
        )
        frames_dir = os.path.join(assets_dir, "countdown_start")
        
        self.anim_frames = []
        frame_idx = 0
        while True:
            path = os.path.join(frames_dir, f"countdown_start_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.anim_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1
        
        print(f"CountDownState: Loaded {len(self.anim_frames)} countdown_start frames")

    def on_enter(self):
        """Reset countdown when entering this state."""
        self.countdown_started = False
        self.countdown_timer = 0.0
        
        # Reset animation
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        self.anim_finished = False
        
        # Current round (will be set during update)
        self.current_round = 1

    def update(self, button_events, dart_hits=None, active_darts=None, state_manager=None, dt=None):
        """Update count down state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0  # Default to 60 FPS if dt not provided
        
        # Get current round from state manager
        if state_manager:
            self.current_round = state_manager.get_current_level()
        
        # Check for button A release to start countdown
        if not self.countdown_started and button_events.get("btn_a", False):
            self.countdown_started = True
            self.countdown_timer = 0.0
        
        # Update countdown timer if countdown has started
        if self.countdown_started:
            self.countdown_timer += dt
            
            # Update animation (play until last frame, then stop)
            if not self.anim_finished and self.anim_frames:
                self.anim_frame_timer += dt
                if self.anim_frame_timer >= self.FRAME_DURATION:
                    self.anim_frame_timer -= self.FRAME_DURATION
                    if self.anim_frame_index < len(self.anim_frames) - 1:
                        self.anim_frame_index += 1
                    else:
                        self.anim_finished = True
            
            # Check if countdown has reached 0 (5 seconds total)
            if self.countdown_timer >= 5.0:
                # Transition to DRAW state
                if state_manager:
                    state_manager.set_state(DRAW)

    def render(self, main_display, secondary_display, get_font):
        """Render count down state."""
        main_display.fill((20, 20, 40))
        
        if not self.countdown_started:
            # Display round number
            round_font = get_font(16)
            round_text = round_font.render(f"round {self.current_round}", True, (255, 255, 255))
            round_rect = round_text.get_rect(center=(64, 50))
            main_display.blit(round_text, round_rect)
            
            # Display "press a to start"
            font = get_font(6)
            text = font.render("press a to start", True, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 78))
            main_display.blit(text, text_rect)
        else:
            # Display countdown number (5, 4, 3, then hide for last 2 seconds)
            # Hide countdown when timer >= 3.0 (last 2 seconds: 3.0-5.0)
            if self.countdown_timer < 3.0:
                # Calculate current countdown value (5 -> 4 -> 3)
                countdown_value = 5 - int(self.countdown_timer)
                
                # Use large font for countdown number
                font = get_font(32)
                text = font.render(str(countdown_value), True, (255, 255, 255))
                text_rect = text.get_rect(center=(64, 64))
                main_display.blit(text, text_rect)
        
        # Render animation on secondary display
        secondary_display.fill((0, 0, 0))
        if self.countdown_started and self.anim_frames:
            frame = self.anim_frames[self.anim_frame_index]
            secondary_display.blit(frame, (0, 0))
