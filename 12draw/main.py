import os
import pygame
import random
import sys
import numpy as np
from pydartsnut import Dartsnut
from state_manager import StateManager

engine = Dartsnut()


class SoundManager:
    """Manages background music and sound effects."""

    def __init__(self):
        """Initialize sound manager and load sounds."""
        self.sounds_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
        self.current_bgm = None
        self.mixer_available = False
        
        # Try to initialize mixer
        try:
            if pygame.mixer.get_init():
                self.mixer_available = True
        except Exception:
            pass
        
        if not self.mixer_available:
            print("SoundManager: Mixer not available, sounds disabled")
            return
        
        # Load BGM tracks
        self.bgm_tracks = {}
        self._load_bgm("title", "title_bgm.mp3")
        self._load_bgm("playing", "playing_bgm.mp3")
        
        # Load sound effects
        self.sfx = {}
        self._load_sfx("checkin", "checkin.mp3")
        self._load_sfx("hit_1", "hit_1.MP3")
        self._load_sfx("hit_2", "hit_2.MP3")

    def _load_bgm(self, name, filename):
        """Load a BGM track."""
        path = os.path.join(self.sounds_dir, filename)
        if os.path.exists(path):
            self.bgm_tracks[name] = path
            print(f"SoundManager: Loaded BGM '{name}'")
        else:
            print(f"SoundManager: BGM not found: {path}")

    def _load_sfx(self, name, filename):
        """Load a sound effect."""
        path = os.path.join(self.sounds_dir, filename)
        if os.path.exists(path):
            try:
                self.sfx[name] = pygame.mixer.Sound(path)
                print(f"SoundManager: Loaded SFX '{name}'")
            except Exception as e:
                print(f"SoundManager: Error loading SFX '{name}': {e}")
        else:
            print(f"SoundManager: SFX not found: {path}")

    def play_bgm(self, track_name):
        """Play a BGM track (loops forever). Switches if different from current."""
        if not self.mixer_available:
            return
        
        if track_name == self.current_bgm:
            return  # Already playing this track
        
        if track_name in self.bgm_tracks:
            try:
                pygame.mixer.music.load(self.bgm_tracks[track_name])
                pygame.mixer.music.play(-1)  # Loop forever
                self.current_bgm = track_name
                print(f"SoundManager: Playing BGM '{track_name}'")
            except Exception as e:
                print(f"SoundManager: Error playing BGM '{track_name}': {e}")

    def play_sfx(self, name):
        """Play a sound effect."""
        if not self.mixer_available:
            return
        
        if name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception as e:
                print(f"SoundManager: Error playing SFX '{name}': {e}")

    def play_random_hit(self):
        """Play a random hit sound (hit_1 or hit_2)."""
        hit_sound = random.choice(["hit_1", "hit_2"])
        self.play_sfx(hit_sound)


class Game:
    def __init__(self):
        # Initialize pygame
        pygame.init()
        pygame.font.init()

        # Initialize audio (optional)
        try:
            pygame.mixer.init()
        except Exception:
            pass

        # Create 128x160 window
        self.screen = pygame.display.set_mode((128, 160))
        pygame.display.set_caption("12 Draw")

        # Create mainDisplay subsurface (0, 0, 128, 128)
        self.mainDisplay = self.screen.subsurface((0, 0, 128, 128))
        # Set clip to ensure drawing is clipped to main display boundaries
        self.mainDisplay.set_clip((0, 0, 128, 128))

        # Create secondaryDisplay subsurface (0, 128, 64, 32)
        self.secondaryDisplay = self.screen.subsurface((0, 128, 64, 32))
        # Set clip to ensure drawing is clipped to secondary display boundaries
        self.secondaryDisplay.set_clip((0, 0, 64, 32))

        # Initialize clock
        self.clock = pygame.time.Clock()
        self.running = True
        self.FPS = 60

        # Initialize font
        self._init_font()

        # Initialize sound manager
        self.sound_manager = SoundManager()

        # Initialize game components
        self.state_manager = StateManager(engine, self.sound_manager)

    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

    def update(self, dt):
        """Update game state"""
        button_events = engine.get_buttons()
        dart_hits = engine.get_dart_hits()  # For future use
        active_darts = engine.get_active_darts()  # For register state
        self.state_manager.update(button_events, dart_hits, active_darts, dt)

    def render(self):
        """Render to mainDisplay and secondaryDisplay"""
        # Clear secondary display with darker background
        self.secondaryDisplay.fill((10, 10, 20))
        
        # Get current state and render it
        current_state = self.state_manager.get_current_state()
        current_state.render(self.mainDisplay, self.secondaryDisplay, self.get_font)

        # Update display
        pygame.display.flip()
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
        )

    def run(self):
        """Main game loop"""
        while self.running:
            dt_ms = self.clock.tick(self.FPS)
            dt = dt_ms / 1000.0  # Convert milliseconds to seconds
            self.handle_events()
            self.update(dt)
            self.render()

        pygame.quit()
        sys.exit()

    def _init_font(self):
        """Initialize the main font"""
        try:
            self.font = pygame.font.Font("PICO-8.ttf", 12)
        except:
            self.font = pygame.font.Font(None, 12)

    def get_font(self, size):
        """Get a font of the specified size"""
        try:
            return pygame.font.Font("PICO-8.ttf", size)
        except:
            return pygame.font.Font(None, size)


if __name__ == "__main__":
    game = Game()
    game.run()
