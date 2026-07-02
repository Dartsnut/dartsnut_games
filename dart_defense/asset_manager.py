"""Asset manager for loading and managing game assets."""

import os
import re
import pygame


class AssetManager:
    """Manages loading and storage of all game assets.
    
    Automatically detects and loads images from the assets folder.
    Files with `-{x}` suffix (e.g., `end-5.png`) are treated as horizontal spritesheets
    and split into individual frames.
    """
    
    def __init__(self, base_dir):
        """Initialize the asset manager.
        
        Args:
            base_dir: Base directory of the game (typically __file__ directory)
        """
        self.base_dir = base_dir
        self.assets_dir = os.path.join(base_dir, "assets")
        
        # Asset dictionaries
        self.images = {}  # Regular images: {name: pygame.Surface}
        self.spritesheets = {}  # Spritesheet frames: {name: [frame1, frame2, ...]}
        self.enemy_sprites = {}  # Enemy sprites: {id: {"walking": [frames], "destroy": [frames]}}
        
        # Load all assets
        self._load_all_assets()
    
    def _parse_spritesheet_name(self, filename):
        """Extract frame count from filename with `-{x}` pattern.
        
        Args:
            filename: Filename to parse (e.g., "end-5.png")
            
        Returns:
            tuple: (base_name, frame_count) if spritesheet, (None, None) otherwise
        """
        # Match pattern: {name}-{count}.png
        match = re.match(r'^(.+)-(\d+)\.png$', filename, re.IGNORECASE)
        if match:
            base_name = match.group(1)
            frame_count = int(match.group(2))
            return base_name, frame_count
        return None, None
    
    def _parse_enemy_sprite_name(self, filename):
        """Extract enemy sprite ID and animation type from filename.
        
        Args:
            filename: Filename to parse (e.g., "1_walking.png", "5_destroy.png")
            
        Returns:
            tuple: (sprite_id, anim_type) if enemy sprite, (None, None) otherwise
        """
        # Match pattern: {id}_walking.png or {id}_destroy.png
        match = re.match(r'^(\d+)_(walking|destroy)\.png$', filename, re.IGNORECASE)
        if match:
            sprite_id = int(match.group(1))
            anim_type = match.group(2).lower()
            return sprite_id, anim_type
        return None, None
    
    def _load_spritesheet(self, path, frame_count, alpha_clean=False, alpha_cutoff=20, apply_colorkey=None):
        """Load a horizontal spritesheet and split into frames.
        
        Args:
            path: Path to the spritesheet image
            frame_count: Number of frames in the spritesheet
            
        Returns:
            list: List of pygame.Surface objects (frames)
        """
        try:
            # Load image and convert to ensure it has per-pixel alpha
            # convert_alpha() creates a surface optimized for alpha blending
            sheet = pygame.image.load(path).convert_alpha()
            # Verify the sheet has alpha channel
            if not (sheet.get_flags() & pygame.SRCALPHA):
                print(f"Warning: spritesheet '{path}' does not have alpha channel")
        except pygame.error as e:
            print(f"Warning: could not load spritesheet '{path}': {e}")
            return []
        
        width, height = sheet.get_size()
        if width == 0 or height == 0:
            print(f"Warning: invalid spritesheet dimensions for '{path}'")
            return []
        
        # Calculate frame width - each frame gets equal width
        # If width isn't perfectly divisible, the last frame will be slightly wider
        frame_width = width // max(1, frame_count)
        frames = []
        
        for i in range(frame_count):
            # Calculate exact pixel boundaries for this frame
            x_start = i * frame_width
            # For the last frame, use remaining width to include all pixels
            if i == frame_count - 1:
                frame_w = width - x_start
            else:
                frame_w = frame_width
            
            # Create rect for exact frame region
            rect = pygame.Rect(x_start, 0, frame_w, height)
            
            # Extract frame - subsurface preserves pixel data including alpha
            # Copy to create independent surface
            frame = sheet.subsurface(rect).copy()
            # Keep original per-pixel alpha from the PNG frame.
            frame = frame.convert_alpha()
            if alpha_clean:
                self._clean_alpha(frame, alpha_cutoff)
                self._strip_checkerboard_background(frame)
                # Fallback: treat specific colors as transparent if alpha is ignored
                # Set colorkey for black (checkerboard background)
                if apply_colorkey is not None:
                    frame.set_colorkey(apply_colorkey)
                # Also handle white pixels in checkerboard pattern
                # Create a mask for white pixels and make them transparent via colorkey
                # Since we can only set one colorkey, we'll handle white in the cleanup function
            frames.append(frame)
        
        return frames

    def _clean_alpha(self, surface, cutoff):
        """Remove speckle by thresholding alpha values."""
        alpha = pygame.surfarray.pixels_alpha(surface)
        if cutoff >= 255:
            # Binary alpha: keep only fully opaque pixels.
            alpha[alpha < 255] = 0
        else:
            alpha[alpha < cutoff] = 0
        del alpha

    def _strip_checkerboard_background(self, surface):
        """Remove checkerboard background - convert white pixels to black so colorkey handles them."""
        width, height = surface.get_size()
        
        # Convert white pixels to black pixel-by-pixel
        # This ensures colorkey makes them transparent
        for y in range(height):
            for x in range(width):
                r, g, b, a = surface.get_at((x, y))
                # Convert pure white (255,255,255) to black (0,0,0)
                # The colorkey set to (0,0,0) will make these transparent
                if r == 255 and g == 255 and b == 255:
                    surface.set_at((x, y), (0, 0, 0, a))
    
    def _load_all_assets(self):
        """Scan assets folder and load all images."""
        if not os.path.exists(self.assets_dir):
            print(f"Warning: assets directory not found: {self.assets_dir}")
            return
        
        # Recursively get all PNG files under assets directory.
        for root, _, files in os.walk(self.assets_dir):
            for filename in files:
                if not filename.lower().endswith(".png"):
                    continue

                filepath = os.path.join(root, filename)

                # Check if it's an enemy sprite first
                sprite_id, anim_type = self._parse_enemy_sprite_name(filename)
                if sprite_id is not None:
                    # Load as enemy sprite sheet
                    # walking has 7 frames, destroy has 5 frames
                    frame_count = 7 if anim_type == "walking" else 5
                    frames = self._load_spritesheet(
                        filepath,
                        frame_count,
                        alpha_clean=True,
                        alpha_cutoff=255,
                        apply_colorkey=(0, 0, 0),
                    )
                    if frames:
                        if sprite_id not in self.enemy_sprites:
                            self.enemy_sprites[sprite_id] = {}
                        self.enemy_sprites[sprite_id][anim_type] = frames
                    continue

                # Check if it's a spritesheet
                base_name, frame_count = self._parse_spritesheet_name(filename)
                if base_name is not None:
                    # Load as spritesheet
                    if base_name in ("start", "end"):
                        frames = self._load_spritesheet(
                            filepath,
                            frame_count,
                            alpha_clean=True,
                            alpha_cutoff=255,
                            apply_colorkey=(0, 0, 0),
                        )
                    else:
                        frames = self._load_spritesheet(filepath, frame_count)
                    if frames:
                        self.spritesheets[base_name] = frames
                        print(f"Loaded spritesheet '{base_name}': {len(frames)} frames from {filename}")
                else:
                    # Load as regular image
                    try:
                        image = pygame.image.load(filepath).convert_alpha()
                        # Store by name without extension
                        name = os.path.splitext(filename)[0]
                        self.images[name] = image
                        print(f"Loaded image '{name}' from {filename}")
                    except pygame.error as e:
                        print(f"Warning: could not load image '{filename}': {e}")
    
    def get_image(self, name):
        """Get a regular image by name.
        
        Args:
            name: Image name (without extension)
            
        Returns:
            pygame.Surface or None if not found
        """
        return self.images.get(name)
    
    def get_spritesheet_frames(self, name):
        """Get frames from a spritesheet by base name.
        
        Args:
            name: Spritesheet base name (e.g., "end" for "end-5.png")
            
        Returns:
            list: List of pygame.Surface objects (frames), or empty list if not found
        """
        return self.spritesheets.get(name, [])
    
    def get_all_images(self):
        """Get dictionary of all loaded images.
        
        Returns:
            dict: {name: pygame.Surface}
        """
        return self.images.copy()
    
    def get_all_spritesheets(self):
        """Get dictionary of all spritesheet frames.
        
        Returns:
            dict: {name: [frame1, frame2, ...]}
        """
        return self.spritesheets.copy()
    
    def get_enemy_sprite_frames(self, sprite_id, anim_type):
        """Get frames for an enemy sprite animation.
        
        Args:
            sprite_id: Enemy sprite ID (1-12)
            anim_type: Animation type ("walking" or "destroy")
            
        Returns:
            list: List of pygame.Surface objects (frames), or empty list if not found
        """
        if sprite_id not in self.enemy_sprites:
            return []
        return self.enemy_sprites[sprite_id].get(anim_type, [])

    def get_tower_frames(self, tower_type, tower_level, anim_type):
        """Get frames for a tower animation by type/level/state."""
        key = f"tower_{tower_type}_l{tower_level}_{anim_type}"
        return self.spritesheets.get(key, [])

    def get_bullet_frames(self, tower_type, tower_level, anim_type):
        """Get frames for a bullet animation by type/level/state."""
        key = f"bullet_{tower_type}_l{tower_level}_{anim_type}"
        return self.spritesheets.get(key, [])

    DART_HIT_FRAME_W = 30
    DART_HIT_FRAME_H = 60

    def _load_horizontal_strip_fixed(self, path, frame_w, frame_h):
        """Split a horizontal strip into frames of fixed size (left to right)."""
        if not os.path.isfile(path):
            return []
        try:
            sheet = pygame.image.load(path).convert_alpha()
        except pygame.error as e:
            print(f"Warning: could not load dart hit strip '{path}': {e}")
            return []
        sw, sh = sheet.get_size()
        if frame_w <= 0 or frame_h <= 0 or sw < frame_w:
            return []
        crop_h = min(frame_h, sh)
        if sh != frame_h:
            print(f"Warning: dart hit strip height {sh} != expected {frame_h} for '{path}'")
        n = sw // frame_w
        frames = []
        for i in range(n):
            rect = pygame.Rect(i * frame_w, 0, frame_w, crop_h)
            frame = sheet.subsurface(rect).copy().convert_alpha()
            frames.append(frame)
        return frames

    def load_dart_hit_effect_frames(self):
        """Load dart-board color hit VFX from source_assets/dart_hit_effects."""
        base = os.path.join(self.base_dir, "source_assets", "dart_hit_effects")
        mapping = {
            "frost": "skill_frost_60x30.png",
            "fire": "skill_fire_60x30.png",
            "poison": "skill_poison_60x30.png",
            "arrow": "skill_multishot.png",
        }
        out = {}
        for element, filename in mapping.items():
            path = os.path.join(base, filename)
            frames = self._load_horizontal_strip_fixed(
                path, self.DART_HIT_FRAME_W, self.DART_HIT_FRAME_H
            )
            if frames:
                out[element] = frames
            else:
                print(f"Warning: dart hit VFX missing or empty: {path}")
        return out
