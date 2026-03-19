from pydartsnut import Dartsnut
import numpy as np
import sys
import pygame
import os
import math

from dartboard import Dartboard
from input_handler import InputHandler

engine = Dartsnut()

pygame.init()

# Initialize mixer for sound
try:
    pygame.mixer.init()
    mixer_available = True
except Exception as e:
    print(f"Warning: pygame.mixer could not be initialized: {e}")
    mixer_available = False

# Window sized to fit main (128x128) and secondary (64x32) stacked vertically
screen = pygame.display.set_mode((128, 160))
pygame.display.set_caption("Toy Darts")

main_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
secondary_surface = pygame.Surface((64, 32))

clock = pygame.time.Clock()
FPS = 60

# Corner sprite configuration
CORNER_COLORS = ["blue", "green", "red", "yellow"]  # logical order
CORNER_POSITIONS = {
    "blue": (0, 0),  # top-left
    "green": (128, 0),  # top-right (aligned from right later)
    "red": (0, 128),  # bottom-left
    "yellow": (128, 128),  # bottom-right (aligned from right/bottom later)
}
CORNER_PADDING = 2

# Dart index -> color index mapping (ported from splashgame/config.py)
# Physical order per group is [blue, red, green, yellow]
# Color index order: 0: red, 1: yellow, 2: green, 3: blue
# Therefore mapping [blue, red, green, yellow] -> [3, 0, 2, 1]
DART_TO_COLOR_INDEX = [3, 0, 2, 1]
COLOR_INDEX_TO_NAME = {
    3: "blue",
    2: "green",
    0: "red",
    1: "yellow",
}


def load_spritesheet(path, frame_count=None):
    """Load a horizontal spritesheet and slice into frames.

    If frame_count is None, infer it by assuming square frames.
    """
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except Exception as e:
        print(f"Warning: could not load spritesheet '{path}': {e}")
        return []

    width, height = sheet.get_size()
    if frame_count is None:
        # Assume square frames
        if height == 0:
            return []
        frame_size = height
        frame_count = max(1, width // frame_size)
    else:
        frame_size = width // max(1, frame_count)

    frames = []
    for i in range(frame_count):
        rect = pygame.Rect(i * frame_size, 0, frame_size, height)
        frame = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), rect)
        frames.append(frame)
    return frames


class CornerSpriteState:
    """Per-color state machine for jog/jump/run animations."""

    def __init__(self, color_name, assets_base_path):
        self.color_name = color_name
        # Idle/default visual state is jump
        self.state = "jump"  # "jog", "jump", "run"
        self.current_frame = 0
        self.time_acc = 0.0

        # Animation speeds (seconds per frame)
        self.frame_duration = {
            "jog": 0.12,
            "jump": 0.12,
            "run": 0.08,
        }

        # Load sprites
        self.frames = {
            "jog": [],
            "jump": [],
            "run": [],
        }

        # Our assets follow the pattern:
        #   {color}_jog_6.png
        #   {color}_jump_4.png
        #   {color}_run_{frames}.png (5 for blue/yellow, 6 for red/green)
        # Per-color, per-state frame counts
        state_frame_counts = {
            "jog": 6,
            "jump": 4,
            "run": 5 if color_name in ["blue", "yellow"] else 6,
        }

        for state in ["jog", "jump", "run"]:
            frame_count = state_frame_counts.get(state)
            filename = f"{color_name}_{state}_{frame_count}.png"
            path = os.path.join(assets_base_path, filename)
            self.frames[state] = load_spritesheet(path, frame_count=frame_count)

    def reset_to_idle(self):
        """Reset this sprite back to its idle jump state."""
        self.state = "jump"
        self.current_frame = 0
        self.time_acc = 0.0

        # Use jog as fallback if specific state sprites missing
        if not self.frames["jog"]:
            # If jog missing, try to use any available state as fallback
            for alt in ["jump", "run"]:
                if self.frames[alt]:
                    self.frames["jog"] = self.frames[alt]
                    break

    def on_hit(self, score):
        """Handle a hit for this color based on the score.

        - Scores > 100 → run
        - Scores <= 100 → jog
        """
        if score > 100:
            self.state = "run"
        else:
            self.state = "jog"
        # Restart animation cycle when state changes
        self.current_frame = 0
        self.time_acc = 0.0

    def update(self, dt):
        """Advance animation frames.

        dt: delta time in seconds.
        """
        # Advance animation frames for current state
        frames = self.frames.get(self.state) or self.frames.get("jog") or []
        if not frames:
            return

        duration = self.frame_duration.get(self.state, 0.12)
        self.time_acc += dt
        while self.time_acc >= duration:
            self.time_acc -= duration
            self.current_frame = (self.current_frame + 1) % len(frames)

    def get_current_frame(self):
        frames = self.frames.get(self.state) or self.frames.get("jog") or []
        if not frames:
            return None
        return frames[self.current_frame % len(frames)]


# Initialize game components
dartboard = Dartboard()
input_handler = InputHandler(engine)

# Paths and sound setup
base_path = os.path.dirname(__file__)
sounds_path = os.path.join(base_path, "sounds")
assets_path = os.path.join(base_path, "assets")

# Initialize corner sprite states
corner_sprites = {}
for color_name in CORNER_COLORS:
    corner_sprites[color_name] = CornerSpriteState(color_name, assets_path)

# Load angry animation spritesheets (4 frames each)
angry_frames = {}
for color_name in CORNER_COLORS:
    filename = f"{color_name}_angry_4.png"
    path = os.path.join(assets_path, filename)
    angry_frames[color_name] = load_spritesheet(path, frame_count=4)

# Background music playlist: loop [bgm.mp3, bgm1.mp3]
music_playlist = []
current_music_index = -1
music_enabled = mixer_available

if mixer_available:
    for name in ["bgm.mp3", "bgm1.mp3"]:
        path = os.path.join(sounds_path, name)
        if os.path.exists(path):
            music_playlist.append(path)
        else:
            print(f"Warning: Music file not found: {path}")

# Start first track if possible
if music_enabled and music_playlist:
    try:
        current_music_index = 0
        pygame.mixer.music.load(music_playlist[current_music_index])
        pygame.mixer.music.play()
    except Exception as e:
        print(f"Warning: Failed to start background music: {e}")
        music_enabled = False

# Score-based hit sounds
score_sounds = {}
outside_sound = None
if mixer_available and os.path.isdir(sounds_path):
    for filename in os.listdir(sounds_path):
        name, ext = os.path.splitext(filename)
        full_path = os.path.join(sounds_path, filename)
        # Numeric filenames are score sounds, e.g. 10.MP3
        if ext.lower() == ".mp3" and name.isdigit():
            score_value = int(name)
            try:
                sound = pygame.mixer.Sound(full_path)
                # Slightly boost score sound volume so it stands out over music
                sound.set_volume(1.0)
                score_sounds[score_value] = sound
            except Exception as e:
                print(f"Warning: Could not load score sound {full_path}: {e}")
        # Special outside-hit sound
        if ext.lower() == ".mp3" and name.lower() == "outside":
            try:
                outside_sound = pygame.mixer.Sound(full_path)
                outside_sound.set_volume(1.0)
            except Exception as e:
                print(f"Warning: Could not load outside sound {full_path}: {e}")

# Highlight timeout (clear highlight after this many frames)
highlight_timeout = 0
highlight_timeout_duration = 60  # 1 second at 60 FPS

# Last score for display
last_score = 0
# Last hit sector index for color tracking
last_hit_sector_index = -1
# Hit dart positions for visualization (list of (x, y, sector_index) tuples)
hit_dart_positions = []
# Outside hit positions for visualization (list of (x, y) tuples)
outside_hit_positions = []
# Frame counter for rainbow animation
frame_count = 0
# Frame when last hit occurred (for 5 second timeout to return to rainbow)
last_hit_frame = -1
rainbow_timeout_duration = 300  # 5 seconds at 60 FPS

# Angry animation state
angry_animation_active = False
angry_animation_color = None  # "blue", "green", "red", or "yellow"
angry_animation_frame = 0
angry_animation_time = 0.0
angry_animation_frame_duration = 0.12  # seconds per frame
angry_animation_total_duration = 0.96  # 8 frames * 0.12 seconds (2 cycles of 4 frames)

# Load font for secondary display (PICO-8 font)
font_path = None
try:
    font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
except Exception:
    pass

if font_path and os.path.exists(font_path):
    font = pygame.font.Font(font_path, 24)  # Increased size for secondary display
else:
    font = pygame.font.Font(None, 24)


def hsv_to_rgb(h, s, v):
    """Convert HSV color to RGB"""
    h = h % 360
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c

    if 0 <= h < 60:
        r, g, b = c, x, 0
    elif 60 <= h < 120:
        r, g, b = x, c, 0
    elif 120 <= h < 180:
        r, g, b = 0, c, x
    elif 180 <= h < 240:
        r, g, b = 0, x, c
    elif 240 <= h < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x

    return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))


def get_rainbow_color(frame_count, speed=2):
    """Generate a morphing rainbow color based on frame count"""
    # Cycle through hue (0-360 degrees) over time
    hue = (frame_count * speed) % 360
    # Full saturation and value for vibrant colors
    return hsv_to_rgb(hue, 1.0, 1.0)


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            # Stop music cleanly before quitting
            if mixer_available:
                try:
                    pygame.mixer.music.stop()
                except Exception:
                    pass
            pygame.quit()
            sys.exit()

    # Get dart hits and button presses
    dart_hits = input_handler.get_dart_hits()
    buttons = input_handler.get_buttons()

    # Process dart hits (dart_hits is now list of tuples (dart_index, x, y))
    for dart_index, x, y in dart_hits:
        print(f"Dart hit at ({x}, {y})")

        # Check if hit is within main display area
        if 0 <= x < 128 and 0 <= y < 128:
            # Get sector index and score
            sector_index = dartboard.get_sector_index(x, y)
            score = dartboard.get_score(x, y)

            if sector_index >= 0:
                # Highlight the sector
                dartboard.highlight_sector(sector_index)
                highlight_timeout = highlight_timeout_duration
                last_score = score
                last_hit_sector_index = sector_index
                last_hit_frame = frame_count  # Track when hit occurred
                # Add hit position and sector for visualization
                hit_dart_positions.append((x, y, sector_index))
                print(
                    f"Hit sector {sector_index}, score: {score}, position: ({x}, {y})"
                )
                # Corner sprite color update based on dart index and score
                # If score is 200, make all sprites run
                if score == 200:
                    for sprite in corner_sprites.values():
                        sprite.on_hit(score)
                else:
                    # Otherwise, only update the sprite for the hitting dart color
                    color_index = DART_TO_COLOR_INDEX[dart_index % 4]
                    color_name = COLOR_INDEX_TO_NAME.get(color_index)
                    if color_name in corner_sprites:
                        corner_sprites[color_name].on_hit(score)

                # Play score-based sound effect if available
                if mixer_available and score in score_sounds:
                    try:
                        score_sounds[score].play()
                    except Exception as e:
                        print(f"Warning: Failed to play score sound for {score}: {e}")

                # Debug: verify score matches sector
                if sector_index == 0:
                    expected_score = 200
                elif 1 <= sector_index <= 12:
                    expected_score = dartboard.INNER_SCORES[sector_index - 1]
                else:
                    expected_score = dartboard.OUTER_SCORES[sector_index - 13]
                print(
                    f"Expected score for sector {sector_index}: {expected_score}, got: {score}"
                )
            else:
                # Hit is inside the main display but outside the dartboard rings
                print(f"Hit outside dartboard at ({x}, {y})")
                outside_hit_positions.append((x, y))

                # Determine which corner the hit is in
                # Top-left: x < 64, y < 64 → blue
                # Top-right: x >= 64, y < 64 → green
                # Bottom-left: x < 64, y >= 64 → red
                # Bottom-right: x >= 64, y >= 64 → yellow
                if x < 64 and y < 64:
                    corner_color = "blue"
                elif x >= 64 and y < 64:
                    corner_color = "green"
                elif x < 64 and y >= 64:
                    corner_color = "red"
                else:  # x >= 64 and y >= 64
                    corner_color = "yellow"

                # Trigger angry animation
                if corner_color in angry_frames and angry_frames[corner_color]:
                    angry_animation_active = True
                    angry_animation_color = corner_color
                    angry_animation_frame = 0
                    angry_animation_time = 0.0
                    print(f"Triggering {corner_color} angry animation")

                # Play outside sound if available
                if mixer_available and outside_sound is not None:
                    try:
                        outside_sound.play()
                    except Exception as e:
                        print(f"Warning: Failed to play outside sound: {e}")

    # Update highlight timeout
    if highlight_timeout > 0:
        highlight_timeout -= 1
        if highlight_timeout == 0:
            dartboard.clear_highlight()
            # Clear hit dart positions when highlight clears
            # But keep last_hit_sector_index so background color persists
            hit_dart_positions.clear()
            outside_hit_positions.clear()

    # Background music playlist handling
    if music_enabled and mixer_available:
        try:
            if not pygame.mixer.music.get_busy() and len(music_playlist) > 0:
                current_music_index = (current_music_index + 1) % len(music_playlist)
                next_track = music_playlist[current_music_index]
                if os.path.exists(next_track):
                    pygame.mixer.music.load(next_track)
                    pygame.mixer.music.play()
                else:
                    print(f"Warning: Music file not found: {next_track}")
        except Exception as e:
            print(f"Warning: Error updating music playlist: {e}")
            music_enabled = False

    # Clear main surface with solid black each frame
    main_surface.fill((0, 0, 0))

    # Draw dartboard
    main_surface.blit(dartboard.surface, (0, 0))

    # Draw hit dart markers on the dartboard
    for hit_x, hit_y, hit_sector_index in hit_dart_positions:
        if 0 <= hit_x < 128 and 0 <= hit_y < 128:
            # Get the sector color for this hit
            hit_color = dartboard._get_original_sector_color(hit_sector_index)
            # Draw a small colored circle at the hit position using sector color
            pygame.draw.circle(main_surface, hit_color, (hit_x, hit_y), 3)
            # Draw a white outline for contrast
            pygame.draw.circle(main_surface, (255, 255, 255), (hit_x, hit_y), 3, 1)

    # Draw outside-hit markers as small X's
    for ox, oy in outside_hit_positions:
        if 0 <= ox < 128 and 0 <= oy < 128:
            # White X for good contrast on dark background
            pygame.draw.line(
                main_surface, (255, 255, 255), (ox - 3, oy - 3), (ox + 3, oy + 3), 1
            )
            pygame.draw.line(
                main_surface, (255, 255, 255), (ox - 3, oy + 3), (ox + 3, oy - 3), 1
            )

    # Update corner sprite animations
    dt = 1.0 / FPS
    for sprite in corner_sprites.values():
        sprite.update(dt)

    # Update angry animation
    if angry_animation_active:
        angry_animation_time += dt
        # Check if animation duration has elapsed
        if angry_animation_time >= angry_animation_total_duration:
            angry_animation_active = False
            angry_animation_color = None
            angry_animation_frame = 0
            angry_animation_time = 0.0
        else:
            # Advance frame based on frame duration
            frame_index = int(angry_animation_time / angry_animation_frame_duration)
            if angry_animation_color and angry_animation_color in angry_frames:
                frames = angry_frames[angry_animation_color]
                if frames:
                    angry_animation_frame = min(frame_index, len(frames) - 1)

    # Draw corner sprites on top of the dartboard
    for color_name, sprite in corner_sprites.items():
        frame = sprite.get_current_frame()
        if frame is None:
            continue
        fw, fh = frame.get_size()
        cx, cy = CORNER_POSITIONS[color_name]

        # Align based on corner with padding
        if cx == 0:
            draw_x = CORNER_PADDING
        else:
            draw_x = max(0, 128 - fw - CORNER_PADDING)

        if cy == 0:
            draw_y = CORNER_PADDING
        else:
            draw_y = max(0, 128 - fh - CORNER_PADDING)

        main_surface.blit(frame, (draw_x, draw_y))

    # Blit main surface to screen
    screen.blit(main_surface, (0, 0))

    # Update frame counter for rainbow animation
    frame_count += 1

    # Check if 5 seconds have passed since last hit, return to rainbow
    if last_hit_sector_index >= 0 and last_hit_frame >= 0:
        frames_since_hit = frame_count - last_hit_frame
        if frames_since_hit >= rainbow_timeout_duration:
            last_hit_sector_index = -1
            last_hit_frame = -1
            # Reset all corner sprites back to idle jump when score disappears
            for sprite in corner_sprites.values():
                sprite.reset_to_idle()

    # Clear secondary surface and fill with hit sector color or rainbow
    # Show angry animation if active, otherwise show score/rainbow
    if (
        angry_animation_active
        and angry_animation_color
        and angry_animation_color in angry_frames
    ):
        # Show angry animation
        frames = angry_frames[angry_animation_color]
        if frames and 0 <= angry_animation_frame < len(frames):
            # Fill with black background
            secondary_surface.fill((0, 0, 0))
            # Get current frame
            current_frame = frames[angry_animation_frame]
            frame_width, frame_height = current_frame.get_size()
            secondary_width, secondary_height = secondary_surface.get_size()

            # Scale frame to fit secondary surface if needed, maintaining aspect ratio
            scale_x = secondary_width / frame_width
            scale_y = secondary_height / frame_height
            scale = min(scale_x, scale_y)

            scaled_width = int(frame_width * scale)
            scaled_height = int(frame_height * scale)

            if scale != 1.0:
                scaled_frame = pygame.transform.scale(
                    current_frame, (scaled_width, scaled_height)
                )
            else:
                scaled_frame = current_frame

            # Center the frame on secondary surface
            x_offset = (secondary_width - scaled_width) // 2
            y_offset = (secondary_height - scaled_height) // 2 + 4  # Move down by 4px
            secondary_surface.blit(scaled_frame, (x_offset, y_offset))
        else:
            # Fallback: show black if frame not available
            secondary_surface.fill((0, 0, 0))
    elif last_hit_sector_index >= 0:
        sector_color = dartboard._get_original_sector_color(last_hit_sector_index)
        secondary_surface.fill(sector_color)
        # Use red text when background is yellow, otherwise use brightness calculation
        if sector_color == dartboard.COLOR_YELLOW:
            text_color = (255, 0, 0)  # Red text on yellow background
        else:
            brightness = (
                sector_color[0] * 299 + sector_color[1] * 587 + sector_color[2] * 114
            ) / 1000
            text_color = (0, 0, 0) if brightness > 128 else (255, 255, 255)

        # Draw score on secondary surface (centered, no "Score: " prefix)
        score_text = f"{last_score}"
        score_surface = font.render(score_text, False, text_color)
        score_rect = score_surface.get_rect(center=secondary_surface.get_rect().center)
        secondary_surface.blit(score_surface, score_rect)
    else:
        # Show morphing rainbow background when no sector is hit
        rainbow_color = get_rainbow_color(frame_count)
        secondary_surface.fill(rainbow_color)
        # Display "0.0" on top of the morphing background
        # Use white text for visibility on rainbow background
        score_text = "0.0"
        score_surface = font.render(score_text, False, (255, 255, 255))
        score_rect = score_surface.get_rect(center=secondary_surface.get_rect().center)
        secondary_surface.blit(score_surface, score_rect)

    # Blit secondary surface to screen
    screen.blit(secondary_surface, (0, 128))

    # Update frame buffer
    pygame.display.flip()
    engine.update_frame_buffer(
        np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
    )
    clock.tick(FPS)
