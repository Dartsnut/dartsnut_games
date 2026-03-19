"""Asset manager for loading and preprocessing game assets."""

import os
import pygame


# Available fruit types
FRUIT_TYPES = ["apple", "avocado", "cheese", "melonwater", "strawberry"]


def _scale_image(img, scale=0.25):
    """Scale an image by the given factor.
    
    Args:
        img: Pygame surface to scale
        scale: Scaling factor (default 0.25 for 25%)
        
    Returns:
        pygame.Surface: Scaled image
    """
    orig_w, orig_h = img.get_size()
    new_w = int(orig_w * scale)
    new_h = int(orig_h * scale)
    return pygame.transform.scale(img, (new_w, new_h))


def load_fruit_assets(base_dir):
    """Load fruit images from new folder structure at original size.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        dict: Dictionary mapping fruit type names to their image surfaces
              Format: {"apple": Surface, "avocado": Surface, ...}
    """
    assets_dir = os.path.join(base_dir, "assets")
    fruit_images = {}
    
    for fruit_type in FRUIT_TYPES:
        fruit_dir = os.path.join(assets_dir, fruit_type)
        fruit_path = os.path.join(fruit_dir, f"{fruit_type}.png")
        
        if not os.path.exists(fruit_path):
            print(f"Warning: Fruit asset not found: {fruit_path}")
            # Create a fallback colored circle surface
            fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (8, 8), 8)
            fruit_images[fruit_type] = fallback
            continue
        
        try:
            # Load image with alpha channel support (no scaling)
            img = pygame.image.load(fruit_path).convert_alpha()
            
            # Get original dimensions
            orig_w, orig_h = img.get_size()
            
            fruit_images[fruit_type] = img
            print(f"Loaded fruit asset {fruit_type}: {orig_w}x{orig_h}")
            
        except Exception as e:
            print(f"Error loading fruit asset {fruit_type}: {e}")
            # Create a fallback colored circle surface
            fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (8, 8), 8)
            fruit_images[fruit_type] = fallback
    
    return fruit_images


def load_fruit_cut_animations(base_dir):
    """Load cut animation frames for all fruit types at original size.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        dict: Dictionary mapping fruit type names to lists of cut animation frames
              Format: {"apple": [cut1, cut2, ...], "avocado": [cut1, cut2, ...], ...}
    """
    assets_dir = os.path.join(base_dir, "assets")
    cut_animations = {}
    
    # Frame counts per fruit type
    frame_counts = {
        "apple": 5,
        "avocado": 5,
        "cheese": 5,
        "melonwater": 4,
        "strawberry": 5
    }
    
    for fruit_type in FRUIT_TYPES:
        fruit_dir = os.path.join(assets_dir, fruit_type)
        frames = []
        num_frames = frame_counts.get(fruit_type, 5)
        
        for i in range(1, num_frames + 1):
            cut_path = os.path.join(fruit_dir, f"cut{i}.png")
            
            if not os.path.exists(cut_path):
                print(f"Warning: Cut animation frame not found: {cut_path}")
                # Create a fallback surface
                fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
                frames.append(fallback)
                continue
            
            try:
                # Load image with alpha channel support (no scaling)
                img = pygame.image.load(cut_path).convert_alpha()
                frames.append(img)
                
            except Exception as e:
                print(f"Error loading cut animation frame {cut_path}: {e}")
                # Create a fallback surface
                fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
                frames.append(fallback)
        
        cut_animations[fruit_type] = frames
        print(f"Loaded {len(frames)} cut animation frames for {fruit_type}")
    
    return cut_animations


def load_star_asset(base_dir):
    """Load star image asset scaled to 50%.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        pygame.Surface: Star image surface scaled to 50%, or None if not found
    """
    assets_dir = os.path.join(base_dir, "assets")
    star_path = os.path.join(assets_dir, "star.png")
    
    if not os.path.exists(star_path):
        print(f"Warning: Star asset not found: {star_path}")
        return None
    
    try:
        # Load image with alpha channel support
        img = pygame.image.load(star_path).convert_alpha()
        
        # Scale to 50%
        orig_w, orig_h = img.get_size()
        scaled_img = _scale_image(img, 0.5)
        print(f"Loaded star asset: {orig_w}x{orig_h} -> {scaled_img.get_size()}")
        return scaled_img
        
    except Exception as e:
        print(f"Error loading star asset: {e}")
        return None


def load_bomb_asset(base_dir):
    """Load and preprocess bomb image at 25% scale.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        pygame.Surface: Preprocessed bomb image surface, or None if not found
    """
    assets_dir = os.path.join(base_dir, "assets")
    bomb_path = os.path.join(assets_dir, "bomb.png")
    
    if not os.path.exists(bomb_path):
        print(f"Warning: Bomb asset not found: {bomb_path}")
        return None
    
    try:
        # Load image with alpha channel support
        img = pygame.image.load(bomb_path).convert_alpha()
        
        # Get original dimensions
        orig_w, orig_h = img.get_size()
        
        # Calculate 25% scaled dimensions
        new_w = int(orig_w * 0.25)
        new_h = int(orig_h * 0.25)
        
        # Scale image using scale (no antialiasing for pixelated look)
        scaled_img = pygame.transform.scale(img, (new_w, new_h))
        
        print(f"Loaded bomb asset: {orig_w}x{orig_h} -> {new_w}x{new_h}")
        return scaled_img
        
    except Exception as e:
        print(f"Error loading bomb asset: {e}")
        return None


def load_hit_sprites(base_dir):
    """Load hit sprite sheets and split them into individual frames.
    
    Each sprite sheet is horizontal with 4 frames. The function splits
    each sheet into 4 individual frame surfaces.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        dict: Dictionary mapping color names to lists of 4 animation frames
              Format: {"red": [frame1, frame2, frame3, frame4], ...}
    """
    assets_dir = os.path.join(base_dir, "assets")
    hit_dir = os.path.join(assets_dir, "hit")
    hit_sprites = {}
    
    # Color names matching the sprite file names
    colors = ["red", "yellow", "green", "blue"]
    num_frames = 4
    
    for color in colors:
        sprite_path = os.path.join(hit_dir, f"{color}.png")
        
        if not os.path.exists(sprite_path):
            print(f"Warning: Hit sprite not found: {sprite_path}")
            # Create fallback frames (colored circles)
            frames = []
            for _ in range(num_frames):
                fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
                pygame.draw.circle(fallback, (255, 100, 100), (8, 8), 8)
                frames.append(fallback)
            hit_sprites[color] = frames
            continue
        
        try:
            # Load sprite sheet with alpha channel support
            sprite_sheet = pygame.image.load(sprite_path).convert_alpha()
            sheet_w, sheet_h = sprite_sheet.get_size()
            
            # Calculate frame width (spritesheet is horizontal with 4 frames)
            frame_width = sheet_w // num_frames
            
            # Split sprite sheet into individual frames
            frames = []
            for i in range(num_frames):
                # Extract frame from sprite sheet
                frame_rect = pygame.Rect(i * frame_width, 0, frame_width, sheet_h)
                frame = pygame.Surface((frame_width, sheet_h), pygame.SRCALPHA)
                frame.blit(sprite_sheet, (0, 0), frame_rect)
                frames.append(frame)
            
            hit_sprites[color] = frames
            print(f"Loaded hit sprite for {color}: {sheet_w}x{sheet_h} -> {num_frames} frames of {frame_width}x{sheet_h}")
            
        except Exception as e:
            print(f"Error loading hit sprite {sprite_path}: {e}")
            # Create fallback frames
            frames = []
            for _ in range(num_frames):
                fallback = pygame.Surface((16, 16), pygame.SRCALPHA)
                pygame.draw.circle(fallback, (255, 100, 100), (8, 8), 8)
                frames.append(fallback)
            hit_sprites[color] = frames
    
    return hit_sprites


def load_hit_sounds(base_dir):
    """Load hit and miss sound effects.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        dict: Dictionary with keys "hit" (list of 4 Sound objects) and "miss" (list of 2 Sound objects)
              Format: {"hit": [sound1, sound2, sound3, sound4], "miss": [miss1, miss2]}
    """
    sounds_dir = os.path.join(base_dir, "sounds")
    hit_dir = os.path.join(sounds_dir, "hit")
    
    hit_sounds = {"hit": [], "miss": []}
    
    # Load hit sounds (1.mp3 through 4.mp3)
    for i in range(1, 5):
        hit_path = os.path.join(hit_dir, f"{i}.mp3")
        if os.path.exists(hit_path):
            try:
                sound = pygame.mixer.Sound(hit_path)
                hit_sounds["hit"].append(sound)
                print(f"Loaded hit sound: {i}.mp3")
            except Exception as e:
                print(f"Error loading hit sound {hit_path}: {e}")
        else:
            print(f"Warning: Hit sound not found: {hit_path}")
    
    # Load miss sounds (miss1.mp3 and miss2.mp3)
    for i in range(1, 3):
        miss_path = os.path.join(hit_dir, f"miss{i}.mp3")
        if os.path.exists(miss_path):
            try:
                sound = pygame.mixer.Sound(miss_path)
                hit_sounds["miss"].append(sound)
                print(f"Loaded miss sound: miss{i}.mp3")
            except Exception as e:
                print(f"Error loading miss sound {miss_path}: {e}")
        else:
            print(f"Warning: Miss sound not found: {miss_path}")
    
    return hit_sounds


def load_monster_sprites(base_dir):
    """Load monster sprite sheet and split it into individual frames.
    
    The sprite sheet is horizontal with 30 frames. The function splits
    the sheet into 30 individual frame surfaces.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        list: List of 30 animation frame surfaces
              Format: [frame1, frame2, ..., frame30]
    """
    assets_dir = os.path.join(base_dir, "assets")
    monster_dir = os.path.join(assets_dir, "monster")
    sprite_path = os.path.join(monster_dir, "monster.png")
    
    num_frames = 30
    
    if not os.path.exists(sprite_path):
        print(f"Warning: Monster sprite not found: {sprite_path}")
        # Create fallback frames
        frames = []
        for _ in range(num_frames):
            fallback = pygame.Surface((75, 35), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (37, 17), 15)
            frames.append(fallback)
        return frames
    
    try:
        # Load sprite sheet with alpha channel support
        sprite_sheet = pygame.image.load(sprite_path).convert_alpha()
        sheet_w, sheet_h = sprite_sheet.get_size()
        
        # Calculate frame width (spritesheet is horizontal with 30 frames)
        frame_width = sheet_w // num_frames
        
        # Split sprite sheet into individual frames
        frames = []
        for i in range(num_frames):
            # Extract frame from sprite sheet
            frame_rect = pygame.Rect(i * frame_width, 0, frame_width, sheet_h)
            frame = pygame.Surface((frame_width, sheet_h), pygame.SRCALPHA)
            frame.blit(sprite_sheet, (0, 0), frame_rect)
            
            # Remove black background by making black/dark pixels transparent
            # Process pixels to make black or very dark pixels transparent
            for x in range(frame_width):
                for y in range(sheet_h):
                    pixel = frame.get_at((x, y))
                    r, g, b, a = pixel
                    # If pixel is black or very dark (threshold), make it transparent
                    if r < 10 and g < 10 and b < 10:
                        frame.set_at((x, y), (r, g, b, 0))
            
            frames.append(frame)
        
        print(f"Loaded monster sprite: {sheet_w}x{sheet_h} -> {num_frames} frames of {frame_width}x{sheet_h}")
        return frames
        
    except Exception as e:
        print(f"Error loading monster sprite {sprite_path}: {e}")
        # Create fallback frames
        frames = []
        for _ in range(num_frames):
            fallback = pygame.Surface((75, 35), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (37, 17), 15)
            frames.append(fallback)
        return frames


def load_bomb_explosion_sprites(base_dir):
    """Load bomb explosion sprite sheet and split it into individual frames.
    
    The sprite sheet is horizontal with 50 frames. The function splits
    the sheet into 50 individual frame surfaces.
    
    Args:
        base_dir: Base directory of the game
        
    Returns:
        list: List of 50 animation frame surfaces
              Format: [frame1, frame2, ..., frame50]
    """
    assets_dir = os.path.join(base_dir, "assets")
    sprite_path = os.path.join(assets_dir, "bomb_explode.png")
    
    num_frames = 50
    
    if not os.path.exists(sprite_path):
        print(f"Warning: Bomb explosion sprite not found: {sprite_path}")
        # Create fallback frames
        frames = []
        for _ in range(num_frames):
            fallback = pygame.Surface((128, 128), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (64, 64), 32)
            frames.append(fallback)
        return frames
    
    try:
        # Load sprite sheet with alpha channel support
        sprite_sheet = pygame.image.load(sprite_path).convert_alpha()
        sheet_w, sheet_h = sprite_sheet.get_size()
        
        # Calculate frame width (spritesheet is horizontal with 50 frames)
        frame_width = sheet_w // num_frames
        
        # Split sprite sheet into individual frames
        frames = []
        for i in range(num_frames):
            # Extract frame from sprite sheet
            frame_rect = pygame.Rect(i * frame_width, 0, frame_width, sheet_h)
            frame = pygame.Surface((frame_width, sheet_h), pygame.SRCALPHA)
            frame.blit(sprite_sheet, (0, 0), frame_rect)
            frames.append(frame)
        
        print(f"Loaded bomb explosion sprite: {sheet_w}x{sheet_h} -> {num_frames} frames of {frame_width}x{sheet_h}")
        return frames
        
    except Exception as e:
        print(f"Error loading bomb explosion sprite {sprite_path}: {e}")
        # Create fallback frames
        frames = []
        for _ in range(num_frames):
            fallback = pygame.Surface((128, 128), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 100, 100), (64, 64), 32)
            frames.append(fallback)
        return frames
