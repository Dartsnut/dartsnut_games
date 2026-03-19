import os
import pygame
import sys
import numpy as np
from pydartsnut import Dartsnut
from state_manager import StateManager
from asset_manager import load_fruit_assets, load_bomb_asset, load_fruit_cut_animations, load_star_asset, load_hit_sprites, load_hit_sounds, load_monster_sprites, load_bomb_explosion_sprites
from entities.fruit import Fruit
from entities.bomb import Bomb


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
        pygame.display.set_caption("Fruit Havoc")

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

        # Initialize Dartsnut engine
        self.engine = Dartsnut()

        # Initialize font
        self._init_font()

        # Initialize state manager
        self.state_manager = StateManager(self.engine, None, None)
        
        # Set base directory for level configs and assets
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Load and preprocess fruit assets (scale to 25%)
        fruit_images = load_fruit_assets(base_dir)
        
        # Set fruit images in Fruit class (shared across all instances)
        Fruit.fruit_images = fruit_images
        
        # Load and preprocess cut animation frames (scale to 25%)
        cut_animations = load_fruit_cut_animations(base_dir)
        
        # Load and preprocess bomb asset (scale to 25%)
        bomb_image = load_bomb_asset(base_dir)
        
        # Set bomb image in Bomb class (shared across all instances)
        Bomb.bomb_image = bomb_image
        
        # Load star asset
        star_image = load_star_asset(base_dir)
        
        # Load hit sprites (dart animations)
        hit_sprites = load_hit_sprites(base_dir)
        
        # Load hit and miss sounds
        hit_sounds = load_hit_sounds(base_dir)
        
        # Load bomb hit sound effect
        bomb_sound = None
        sounds_dir = os.path.join(base_dir, "sounds")
        bomb_sound_path = os.path.join(sounds_dir, "bomb.mp3")
        if os.path.exists(bomb_sound_path):
            try:
                bomb_sound = pygame.mixer.Sound(bomb_sound_path)
                print(f"Loaded bomb sound: {bomb_sound_path}")
            except Exception as e:
                print(f"Error loading bomb sound {bomb_sound_path}: {e}")
        
        # Load monster sprites
        monster_frames = load_monster_sprites(base_dir)
        
        # Load bomb explosion sprites
        bomb_explosion_frames = load_bomb_explosion_sprites(base_dir)
        
        # Store base_dir, fruit_images, cut_animations, star_image, hit_sprites, hit_sounds, monster_frames, and bomb_explosion_frames in play state data
        play_state = self.state_manager.states.get("play")
        if play_state:
            play_state.data["base_dir"] = base_dir
            play_state.data["cut_animations_dict"] = cut_animations
            play_state.data["star_image"] = star_image
            play_state.data["hit_sprites"] = hit_sprites
            play_state.data["hit_sounds"] = hit_sounds
            play_state.data["monster_frames"] = monster_frames
            play_state.data["bomb_explosion_frames"] = bomb_explosion_frames
            play_state.data["bomb_sound"] = bomb_sound
        
        # Store music file paths in all states
        title_state = self.state_manager.states.get("title")
        if title_state:
            title_state.data["open_bgm_path"] = os.path.join(sounds_dir, "open_bgm.mp3")
        
        if play_state:
            play_state.data["bgm_path"] = os.path.join(sounds_dir, "bgm.mp3")
        
        win_state = self.state_manager.states.get("win")
        if win_state:
            win_state.data["summary_music_path"] = os.path.join(sounds_dir, "summary.mp3")
        
        summary_state = self.state_manager.states.get("summary")
        if summary_state:
            summary_state.data["summary_music_path"] = os.path.join(sounds_dir, "summary.mp3")
        
        # Call on_enter for the initial state (title) to start music
        if title_state:
            title_state.on_enter()

    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

    def update(self, dt):
        """Update game state"""
        button_events = self.engine.get_button_events()
        dart_hits = self.engine.get_dart_hits()
        active_darts = self.engine.get_active_darts()
        self.state_manager.update(button_events, dart_hits, active_darts, dt)

    def render(self):
        """Render to mainDisplay and secondaryDisplay"""
        # Get current state and render it
        current_state = self.state_manager.get_current_state()
        current_state.render(self.mainDisplay, self.secondaryDisplay, self.get_font)

        # Update display
        pygame.display.flip()
        self.engine.update_frame_buffer(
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
            # Try to load PICO-8 font if available
            font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
            if os.path.exists(font_path):
                self.font = pygame.font.Font(font_path, 8)
            else:
                self.font = pygame.font.Font(None, 12)
        except:
            self.font = pygame.font.Font(None, 12)

    def get_font(self, size):
        """Get a font of the specified size"""
        try:
            font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
            if os.path.exists(font_path):
                return pygame.font.Font(font_path, size)
            else:
                return pygame.font.Font(None, size)
        except:
            return pygame.font.Font(None, size)


if __name__ == "__main__":
    game = Game()
    game.run()
