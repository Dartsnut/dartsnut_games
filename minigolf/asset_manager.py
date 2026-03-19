"""Asset manager for loading and managing game assets."""

import os
import pygame
import config

try:
    from PIL import Image, ImageSequence
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class AssetManager:
    """Manages loading and storage of all game assets."""
    
    def __init__(self, base_dir):
        """Initialize the asset manager.
        
        Args:
            base_dir: Base directory of the game
        """
        self.base_dir = base_dir
        self.assets_dir = os.path.join(base_dir, "assets")
        self.sounds_dir = os.path.join(base_dir, "sounds")
        self.font_path = os.path.join(base_dir, "PICO-8.ttf")
        
        # Track current course for course-specific assets
        self.current_course = None
        
        # Asset dictionaries
        self.images = {}
        self.sounds = {}
        self.music = {}
        self.fonts = {}
        self.animation_frames = {}
        
        # Load all assets
        self._load_all_assets()
    
    def _load_all_assets(self, course_name=None):
        """Load all game assets.
        
        Args:
            course_name: Optional course name to load course-specific assets
        """
        # Load course tile assets (will use course-specific if course_name is provided)
        self.images = {
            "e": None,  # empty/transparent
            "s": self.load_image("sand.png", course_name),  # sand
            "wl": self.load_image("water_left.png", course_name),  # water_left
            "wm": self.load_image("water_middle.png", course_name),  # water_middle
            "wr": self.load_image("water_right.png", course_name),  # water_right
            "wt": self.load_image("water_top.png", course_name),  # water_top
            "wtl": self.load_image("water_topleft.png", course_name),  # water_topleft
            "wtr": self.load_image("water_topright.png", course_name),  # water_topright
            "gd": self.load_image("grass_dark.png", course_name),  # grass_dark
            "gl": self.load_image("grass_light.png", course_name),  # grass_light
        }
        
        # Create bottom water variants by flipping top variants
        if self.images["wtl"]:
            self.images["wbl"] = pygame.transform.flip(
                self.images["wtl"], False, True
            )  # water_bottomleft
        if self.images["wtr"]:
            self.images["wbr"] = pygame.transform.flip(
                self.images["wtr"], False, True
            )  # water_bottomright
        
        # Load ball and flag images (always from base assets)
        self.images["ball"] = self.load_image("ball.png")
        self.images["flag"] = self.load_image("putting.png")
        self.images["putting_flag"] = self.load_image("flag.png")
        self.images["board"] = self.load_image("board.png")
        
        # Load summary background images
        self.images["summary_japan"] = self.load_image("summary_japan.png")
        self.images["summary_usa"] = self.load_image("summary_usa.png")
        
        # Load animation frames
        self.animation_frames["opening"] = self.load_animation_frames("opening")
        self.animation_frames["winning"] = self.load_animation_frames("winning")
        self.animation_frames["select"] = self.load_animation_frames("select")
        
        # Load planA.gif frames
        self.animation_frames["planA"] = self.load_gif_frames("planA.gif")
        
        # Load fonts
        self.fonts["win_text"] = self.load_font(self.font_path, config.WIN_TEXT_FONT_SIZE)
        self.fonts["scoreboard"] = self.load_font(self.font_path, 5)  # Font for hole numbers
        self.fonts["scoreboard_scores"] = self.load_font(self.font_path, 5)  # Smaller font for scores
    
    def load_image(self, filename, course_name=None):
        """Load an image asset without scaling (preserve original size).
        
        Args:
            filename: Name of the image file
            course_name: Optional course name to load from course-specific folder first
            
        Returns:
            pygame.Surface or None if file doesn't exist
        """
        # If course_name is provided, try loading from course-specific folder first
        if course_name:
            course_assets_dir = os.path.join(self.assets_dir, course_name)
            course_path = os.path.join(course_assets_dir, filename)
            if os.path.exists(course_path):
                return pygame.image.load(course_path)
        
        # Fall back to base assets folder
        path = os.path.join(self.assets_dir, filename)
        if os.path.exists(path):
            return pygame.image.load(path)
        return None
    
    def load_sound(self, filename):
        """Load a sound effect file.
        
        Args:
            filename: Name of the sound file
            
        Returns:
            pygame.mixer.Sound or None if file doesn't exist or can't be loaded
        """
        path = os.path.join(self.sounds_dir, filename)
        if os.path.exists(path):
            try:
                return pygame.mixer.Sound(path)
            except pygame.error as exc:
                print(f"Failed to load sound '{filename}': {exc}")
        return None
    
    def load_music(self, filename):
        """Load a music file path.
        
        Args:
            filename: Name of the music file
            
        Returns:
            str path to music file or None if file doesn't exist
        """
        path = os.path.join(self.sounds_dir, filename)
        if os.path.exists(path):
            return path
        return None
    
    def load_font(self, path, size):
        """Load a font file.
        
        Args:
            path: Path to font file
            size: Font size
            
        Returns:
            pygame.font.Font object
        """
        try:
            return pygame.font.Font(path, size)
        except Exception:
            return pygame.font.SysFont("Arial", size)
    
    def load_animation_frames(self, directory_name):
        """Load animation frames from a directory.
        
        Args:
            directory_name: Name of the directory containing frames
            
        Returns:
            list of pygame.Surface objects
        """
        frames = []
        frame_dir = os.path.join(self.assets_dir, directory_name)
        
        if directory_name == "winning":
            # Load frames 1.png through 6.png
            for i in range(1, 7):
                frame_path = os.path.join(frame_dir, f"{i}.png")
                if os.path.exists(frame_path):
                    frames.append(pygame.image.load(frame_path))
                else:
                    print(f"Warning: {directory_name} frame {i}.png not found")
        else:
            # Load all PNG files in directory, sorted
            if os.path.isdir(frame_dir):
                for filename in sorted(os.listdir(frame_dir)):
                    if filename.lower().endswith(".png"):
                        frame_path = os.path.join(frame_dir, filename)
                        try:
                            frames.append(pygame.image.load(frame_path))
                        except pygame.error as exc:
                            print(f"Warning: Failed to load {directory_name} frame '{filename}': {exc}")
        
        return frames
    
    def load_gif_frames(self, filename):
        """Load animation frames from a GIF file.
        
        Args:
            filename: Name of the GIF file
            
        Returns:
            list of pygame.Surface objects
        """
        frames = []
        gif_path = os.path.join(self.assets_dir, filename)
        
        if not os.path.exists(gif_path):
            print(f"Warning: GIF file '{filename}' not found")
            return frames
        
        if not PIL_AVAILABLE:
            print(f"Warning: PIL/Pillow not available, cannot load GIF '{filename}'")
            return frames
        
        try:
            # Open the GIF
            gif = Image.open(gif_path)
            canvas = None
            
            for frame in ImageSequence.Iterator(gif):
                # Initialize canvas with first frame for compositing
                if canvas is None:
                    canvas = Image.new('RGBA', frame.size)
                
                # Convert frame to RGBA
                if frame.mode != 'RGBA':
                    frame = frame.convert('RGBA')
                else:
                    frame = frame.copy()
                
                # Composite this frame onto the canvas (handles partial frames)
                canvas = Image.alpha_composite(canvas, frame)
                
                # Convert PIL Image to pygame Surface
                # Convert RGBA to string format that pygame can use
                mode = canvas.mode
                size = canvas.size
                data = canvas.tobytes("raw", mode)
                pygame_surface = pygame.image.fromstring(data, size, mode)
                pygame_surface = pygame_surface.convert_alpha()
                
                frames.append(pygame_surface)
            
        except Exception as exc:
            print(f"Warning: Failed to load GIF '{filename}': {exc}")
        
        return frames
    
    def get_image(self, key):
        """Get an image asset by key.
        
        Args:
            key: Asset key
            
        Returns:
            pygame.Surface or None
        """
        return self.images.get(key)
    
    def load_course_assets(self, course_name):
        """Load course-specific tile assets for a given course.
        
        Args:
            course_name: Name of the course (e.g., "japan", "usa", "hell")
        """
        self.current_course = course_name
        # Reload only the tile assets (sand, water, grass variants)
        # Keep other assets (ball, flag, etc.) unchanged
        tile_assets = {
            "s": self.load_image("sand.png", course_name),
            "wl": self.load_image("water_left.png", course_name),
            "wm": self.load_image("water_middle.png", course_name),
            "wr": self.load_image("water_right.png", course_name),
            "wt": self.load_image("water_top.png", course_name),
            "wtl": self.load_image("water_topleft.png", course_name),
            "wtr": self.load_image("water_topright.png", course_name),
            "gd": self.load_image("grass_dark.png", course_name),
            "gl": self.load_image("grass_light.png", course_name),
        }
        
        # Update tile assets in images dictionary
        for key, value in tile_assets.items():
            self.images[key] = value
        
        # Recreate bottom water variants by flipping top variants
        if self.images["wtl"]:
            self.images["wbl"] = pygame.transform.flip(
                self.images["wtl"], False, True
            )  # water_bottomleft
        if self.images["wtr"]:
            self.images["wbr"] = pygame.transform.flip(
                self.images["wtr"], False, True
            )  # water_bottomright
    
    def get_special_tiles(self):
        """Get set of special (blocking) tile keys.
        
        Returns:
            set of tile keys that are special tiles
        """
        return {k for k in self.images.keys() if k not in {"gl", "gd", "e", "ball", "flag", "putting_flag"}}
