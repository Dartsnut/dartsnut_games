from pydartsnut import Dartsnut
import numpy as np
import sys
import pygame
import random
import os
import math

engine = Dartsnut()

pygame.init()
pygame.mixer.init()  # Initialize sound mixer

# Window sized to fit main (128x128) and secondary (32x64) stacked vertically, left-aligned
screen = pygame.display.set_mode((128, 160))
pygame.display.set_caption("Dartsnut")

main_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
secondary_surface = pygame.Surface((64, 32))

clock = pygame.time.Clock()
# Load PICO-8 font from the same directory as this file
font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
font = pygame.font.Font(font_path, 16)
# Larger font for plus labels in 4-card state
font_large = pygame.font.Font(font_path, 24)

# Load and cache card images for special labels
assets_dir = os.path.join(os.path.dirname(__file__), "assets")


def load_card_image(name):
    path = os.path.join(assets_dir, f"{name}_s.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        return None


card_images = {
    "a": load_card_image("a"),
    "h": load_card_image("h"),
    "r": load_card_image("r"),
    "s": load_card_image("s"),
    "safe": load_card_image("safe"),
    "assign": load_card_image("assign"),
    "d1": load_card_image("d1"),
}


# Load medium-sized card images for 4-card state
def load_card_image_m(name):
    path = os.path.join(assets_dir, f"{name}_m.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        return None


card_images_m = {
    "a": load_card_image_m("a"),
    "h": load_card_image_m("h"),
    "r": load_card_image_m("r"),
    "s": load_card_image_m("s"),
    "safe": load_card_image_m("safe"),
    "assign": load_card_image_m("assign"),
    "d1": load_card_image_m("d1"),
}

# Load background for main display (scaled to 128x128)
bg_image = None
bg_path = os.path.join(assets_dir, "bg.png")
if os.path.exists(bg_path):
    try:
        _bg = pygame.image.load(bg_path).convert()
        bg_image = pygame.transform.smoothscale(_bg, (128, 128))
    except Exception:
        bg_image = None

# Load background for 4-card state (scaled to 128x128)
bg_4_image = None
bg_4_path = os.path.join(assets_dir, "bg_4.png")
if os.path.exists(bg_4_path):
    try:
        _bg_4 = pygame.image.load(bg_4_path).convert()
        bg_4_image = pygame.transform.smoothscale(_bg_4, (128, 128))
    except Exception:
        bg_4_image = None


# Load full-size images for special-hit effects (keep original size, no scaling)
def load_full_image(name):
    path = os.path.join(assets_dir, f"{name}.png")
    if not os.path.exists(path):
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except Exception:
        return None


full_images = {
    "a": load_full_image("a"),
    "h": load_full_image("h"),
    "r": load_full_image("r"),
    "s": load_full_image("s"),
    "safe": load_full_image("safe"),
    "assign": load_full_image("assign"),
    "d1": load_full_image("d1"),
}

# Pre-create dim overlay surface (reusable for performance)
dim_overlay = pygame.Surface((128, 128), pygame.SRCALPHA)
dim_overlay.fill((0, 0, 0, 128))  # Semi-transparent black (25% opacity)

# Load beer image for secondary surface
beer_image = None
beer_path = os.path.join(assets_dir, "beer.png")
if os.path.exists(beer_path):
    try:
        beer_image = pygame.image.load(beer_path).convert_alpha()
    except Exception:
        beer_image = None

# Load coin sprite sheet for secondary surface animation (5 frames)
coin_secondary_frames = []
coin_5_path = os.path.join(assets_dir, "coin_5.png")
if os.path.exists(coin_5_path):
    try:
        coin_sheet = pygame.image.load(coin_5_path).convert_alpha()
        sheet_width, sheet_height = coin_sheet.get_size()
        frame_width = sheet_width // 5  # Split into 5 frames
        for i in range(5):
            frame = pygame.Surface((frame_width, sheet_height), pygame.SRCALPHA)
            frame.blit(
                coin_sheet, (0, 0), (i * frame_width, 0, frame_width, sheet_height)
            )
            coin_secondary_frames.append(frame)
    except Exception as e:
        print(f"Warning: Could not load coin_5.png: {e}")
        coin_secondary_frames = []

# Load opening animation images
opening_images = []
opening_dir = os.path.join(assets_dir, "opening")
for i in range(1, 11):  # Load opening/1.png through opening/10.png
    opening_path = os.path.join(opening_dir, f"{i}.png")
    if os.path.exists(opening_path):
        try:
            img = pygame.image.load(opening_path).convert_alpha()
            # Scale to fit 128x128 main surface if needed
            if img.get_size() != (128, 128):
                img = pygame.transform.smoothscale(img, (128, 128))
            opening_images.append(img)
        except Exception as e:
            print(f"Warning: Could not load opening/{i}.png: {e}")
    else:
        print(f"Warning: Missing opening/{i}.png")

# Load selection animation images
selection_beer_images = []
selection_coin_images = []
select_dir = os.path.join(assets_dir, "select")
# Load beer animation frames (beer_1.png, beer_2.png)
for i in range(1, 3):  # Load beer_1.png through beer_2.png
    beer_path = os.path.join(select_dir, f"beer_{i}.png")
    if os.path.exists(beer_path):
        try:
            img = pygame.image.load(beer_path).convert_alpha()
            # Don't scale - keep original size
            selection_beer_images.append(img)
        except Exception as e:
            print(f"Warning: Could not load select/beer_{i}.png: {e}")
    else:
        print(f"Warning: Missing select/beer_{i}.png")
# Load coin animation frames (coin_1.png through coin_4.png)
for i in range(1, 5):  # Load coin_1.png through coin_4.png
    coin_path = os.path.join(select_dir, f"coin_{i}.png")
    if os.path.exists(coin_path):
        try:
            img = pygame.image.load(coin_path).convert_alpha()
            # Don't scale - keep original size
            selection_coin_images.append(img)
        except Exception as e:
            print(f"Warning: Could not load select/coin_{i}.png: {e}")
    else:
        print(f"Warning: Missing select/coin_{i}.png")

# Load coin card assets (for 'a' and 'assign' cards when coin mode is selected)
coin_dir = os.path.join(assets_dir, "coin")


def load_coin_card_image(name):
    path = os.path.join(coin_dir, f"{name}_s.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        return None


def load_coin_card_image_m(name):
    path = os.path.join(coin_dir, f"{name}_m.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        return None


def load_coin_full_image(name):
    path = os.path.join(coin_dir, f"{name}.png")
    if not os.path.exists(path):
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except Exception:
        return None


coin_card_images = {
    "a": load_coin_card_image("a"),
    "assign": load_coin_card_image("assign"),
}

coin_card_images_m = {
    "a": load_coin_card_image_m("a"),
    "assign": load_coin_card_image_m("assign"),
}

coin_full_images = {
    "a": load_coin_full_image("a"),
    "assign": load_coin_full_image("assign"),
}

# Load takeall animation frames for coin mode "a" card
takeall_frames = []
takeall_dir = os.path.join(assets_dir, "takeall")
for i in range(18):  # Load takeall_0.png through takeall_17.png
    takeall_path = os.path.join(takeall_dir, f"takeall_{i}.png")
    if os.path.exists(takeall_path):
        try:
            img = pygame.image.load(takeall_path).convert_alpha()
            takeall_frames.append(img)
        except Exception as e:
            print(f"Warning: Could not load takeall/takeall_{i}.png: {e}")
    else:
        print(f"Warning: Missing takeall/takeall_{i}.png")

# Load start sound
sounds_dir = os.path.join(os.path.dirname(__file__), "sounds")
start_sound = None
start_sound_path = os.path.join(sounds_dir, "start.mp3")
if os.path.exists(start_sound_path):
    try:
        start_sound = pygame.mixer.Sound(start_sound_path)
    except Exception as e:
        print(f"Warning: Could not load start.mp3: {e}")
        start_sound = None

# Load hit sound
hit_sound = None
hit_sound_path = os.path.join(sounds_dir, "hit.mp3")
if os.path.exists(hit_sound_path):
    try:
        hit_sound = pygame.mixer.Sound(hit_sound_path)
    except Exception as e:
        print(f"Warning: Could not load hit.mp3: {e}")
        hit_sound = None

# Load special animation sounds
drink_sound = None
drink_sound_path = os.path.join(sounds_dir, "drink.MP3")
if os.path.exists(drink_sound_path):
    try:
        drink_sound = pygame.mixer.Sound(drink_sound_path)
    except Exception as e:
        print(f"Warning: Could not load drink.MP3: {e}")
        drink_sound = None

reverse_sound = None
reverse_sound_path = os.path.join(sounds_dir, "reverse.mp3")
if os.path.exists(reverse_sound_path):
    try:
        reverse_sound = pygame.mixer.Sound(reverse_sound_path)
    except Exception as e:
        print(f"Warning: Could not load reverse.mp3: {e}")
        reverse_sound = None

skip_sound = None
skip_sound_path = os.path.join(sounds_dir, "skip.mp3")
if os.path.exists(skip_sound_path):
    try:
        skip_sound = pygame.mixer.Sound(skip_sound_path)
    except Exception as e:
        print(f"Warning: Could not load skip.mp3: {e}")
        skip_sound = None

plus_sound = None
plus_sound_path = os.path.join(sounds_dir, "plus.mp3")
if os.path.exists(plus_sound_path):
    try:
        plus_sound = pygame.mixer.Sound(plus_sound_path)
    except Exception as e:
        print(f"Warning: Could not load plus.mp3: {e}")
        plus_sound = None

# Load and start background music
bgm_path = os.path.join(sounds_dir, "bgm.mp3")
if os.path.exists(bgm_path):
    try:
        pygame.mixer.music.load(bgm_path)
        pygame.mixer.music.set_volume(0.5)  # Set volume to 50%
        pygame.mixer.music.play(-1)  # Loop infinitely
    except Exception as e:
        print(f"Warning: Could not load/play bgm.mp3: {e}")

if __name__ == "__main__":
    # Initialize and shuffle the 16-card deck at game start
    def create_deck(mode="drink"):
        # Replace "d1" with "+1" if coin mode is selected
        d1_card = "+1" if mode == "coin" else "d1"
        # Replace "h" with "+1" if coin mode is selected
        h_card = "+1" if mode == "coin" else "h"
        return (
            ["safe"] * 3
            + ["s"] * 2
            + ["r"] * 1
            + ["a"] * 1
            + [h_card] * 1
            + ["assign"] * 1
            + [d1_card] * 1
            + ["+3"] * 1
            + ["+2"] * 1
            + ["+1"] * 4
        )

    # Selection state (must be defined before initial deck creation)
    selection_state_active = False
    selected_mode = "drink"  # "drink" or "coin"

    cards = create_deck(selected_mode)
    random.shuffle(cards)
    # Play shuffle sound at game start
    if start_sound is not None:
        try:
            start_sound.play()
        except Exception:
            pass

    # Track face-up state for each of the 16 cards (False = face-down, True = flipped)
    card_flipped = [False for _ in range(16)]

    # Track if we've entered 2x2 state (stays True once entered, until reset)
    in_2x2_state = False
    # Store the original 4 card indices when entering 2x2 state
    original_4_card_indices = []

    # Opening animation state
    opening_animation_active = False
    opening_frame_index = 0
    opening_frame_start_ms = 0
    opening_frame_duration_ms = 200  # 200ms per frame
    opening_forward = True  # True = forward (1->10), False = backward (10->1)

    # Start opening animation if images are loaded
    if len(opening_images) > 0:
        opening_animation_active = True
        opening_frame_index = 0
        opening_frame_start_ms = pygame.time.get_ticks()
        opening_forward = True

    # Selection state (already defined above, just frame index here)
    selection_frame_index = 0
    selection_frame_start_ms = 0
    selection_frame_duration_ms = 200  # 200ms per frame
    last_button_left_state = False
    last_button_right_state = False

    # Coin secondary surface animation state
    coin_secondary_frame_index = 0
    coin_secondary_frame_start_ms = 0
    coin_secondary_frame_duration_ms = 200  # 200ms per frame

    # Track shot count in the cup
    shot_count = 0

    # Special hit alpha-fade effect state
    effect_active = False
    effect_label = None
    effect_target_idx = None
    effect_start_ms = 0
    effect_duration_ms = 2800  # 4x longer than prior 700ms

    # Takeall animation state (for coin mode "a" card)
    takeall_frame_index = 0
    takeall_frame_start_ms = 0
    takeall_frame_duration_ms = (
        155  # ~155ms per frame to display all 18 frames within 2800ms effect duration
    )

    # Reset prompt state (after 'a' card animation completes)
    waiting_for_reset = False
    # State for 'h' card button press
    waiting_for_h_button = False
    # Lock dart-hit processing (e.g., after "all"/takeall) until back to title/selection
    dart_hits_locked = False
    # State for 'a' card countdown after button press
    waiting_for_a_countdown = False
    a_countdown_start_ms = 0
    a_countdown_duration_ms = 1000  # 1 second
    last_button_a_state = False

    # Floating text animation state (for +{1|2|3} cards) - split into two animations
    # First animation: main screen (with 32px offset)
    floating_text_1_active = False
    floating_text_1_label = None
    floating_text_1_start_pos = None
    floating_text_1_end_pos = None
    floating_text_1_start_ms = 0
    floating_text_1_duration_ms = 800  # Animation duration

    # Second animation: secondary screen (drops onto shot_count)
    floating_text_2_active = False
    floating_text_2_label = None
    floating_text_2_start_pos = None
    floating_text_2_end_pos = None
    floating_text_2_start_ms = 0
    floating_text_2_duration_ms = 250  # Faster drop animation

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        buttons = engine.get_button_events()
        dart_hits = engine.get_dart_hits()

        # Update opening animation frame advancement
        if opening_animation_active:
            current_time = pygame.time.get_ticks()
            elapsed = current_time - opening_frame_start_ms
            if elapsed >= opening_frame_duration_ms:
                if opening_forward:
                    # Advance forward
                    if opening_frame_index >= len(opening_images) - 1:
                        # Reached frame 10, start going backward
                        opening_forward = False
                    else:
                        opening_frame_index += 1
                    opening_frame_start_ms = current_time
                else:
                    # Go backward
                    opening_frame_index -= 1
                    if opening_frame_index < 0:
                        # Reached frame 1, stop animation and transition to selection screen
                        opening_animation_active = False
                        opening_frame_index = 0
                        selection_state_active = True
                        dart_hits_locked = False
                        engine.reset_blocking_state()
                        selected_mode = "drink"
                        selection_frame_index = 0
                        selection_frame_start_ms = pygame.time.get_ticks()
                        coin_secondary_frame_index = 0
                        coin_secondary_frame_start_ms = pygame.time.get_ticks()
                    else:
                        opening_frame_start_ms = current_time

        # Update selection screen animation and handle input
        if selection_state_active:
            current_time = pygame.time.get_ticks()
            elapsed = current_time - selection_frame_start_ms
            if elapsed >= selection_frame_duration_ms:
                # Get current animation images based on selected mode
                anim_images = (
                    selection_beer_images
                    if selected_mode == "drink"
                    else selection_coin_images
                )
                if len(anim_images) > 0:
                    selection_frame_index = (selection_frame_index + 1) % len(
                        anim_images
                    )
                    selection_frame_start_ms = current_time

            # Update coin secondary surface animation if coin mode is selected
            if selected_mode == "coin" and len(coin_secondary_frames) > 0:
                elapsed_coin = current_time - coin_secondary_frame_start_ms
                if elapsed_coin >= coin_secondary_frame_duration_ms:
                    coin_secondary_frame_index = (coin_secondary_frame_index + 1) % len(
                        coin_secondary_frames
                    )
                    coin_secondary_frame_start_ms = current_time

            # Handle left/right arrow navigation (looping: drink -> coin -> drink)
            current_button_left = buttons.get("btn_left", False)
            current_button_right = buttons.get("btn_right", False)

            # Edge detection for left arrow - cycle to previous
            if current_button_left and not last_button_left_state:
                # Cycle: coin -> drink -> coin
                selected_mode = "coin" if selected_mode == "drink" else "drink"
                selection_frame_index = 0
                selection_frame_start_ms = pygame.time.get_ticks()
            last_button_left_state = current_button_left

            # Edge detection for right arrow - cycle to next
            if current_button_right and not last_button_right_state:
                # Cycle: drink -> coin -> drink
                selected_mode = "coin" if selected_mode == "drink" else "drink"
                selection_frame_index = 0
                selection_frame_start_ms = pygame.time.get_ticks()
            last_button_right_state = current_button_right

            # Handle A button to confirm selection
            current_button_a = buttons.get("btn_a", False)
            if current_button_a and not last_button_a_state:
                # Confirm selection and start game
                selection_state_active = False
                dart_hits_locked = False
                engine.reset_blocking_state()
                # Shuffle cards and start game (use selected_mode to determine deck)
                cards = create_deck(selected_mode)
                random.shuffle(cards)
                # Play shuffle sound
                if start_sound is not None:
                    try:
                        start_sound.play()
                    except Exception:
                        pass
                card_flipped = [False for _ in range(16)]
                in_2x2_state = False
                original_4_card_indices = []
                shot_count = 0
                effect_active = False
                effect_label = None
                effect_target_idx = None
                waiting_for_reset = False
                waiting_for_h_button = False
                waiting_for_a_countdown = False
                # Initialize coin animation when starting game
                coin_secondary_frame_index = 0
                coin_secondary_frame_start_ms = pygame.time.get_ticks()
            last_button_a_state = current_button_a
        else:
            # Update arrow button states even when not in selection state
            last_button_left_state = buttons.get("btn_left", False)
            last_button_right_state = buttons.get("btn_right", False)
            # Update coin secondary surface animation in playing state if coin mode is selected
            if selected_mode == "coin" and len(coin_secondary_frames) > 0:
                current_time = pygame.time.get_ticks()
                elapsed_coin = current_time - coin_secondary_frame_start_ms
                if elapsed_coin >= coin_secondary_frame_duration_ms:
                    coin_secondary_frame_index = (coin_secondary_frame_index + 1) % len(
                        coin_secondary_frames
                    )
                    coin_secondary_frame_start_ms = current_time
            # Only update last_button_a_state if we're not handling it elsewhere
            # (waiting_for_reset and waiting_for_h_button handle it themselves)
            if not waiting_for_reset and not waiting_for_h_button:
                last_button_a_state = buttons.get("btn_a", False)

        # Handle button press for 'a' card countdown
        if waiting_for_a_countdown:
            current_time = pygame.time.get_ticks()
            elapsed = current_time - a_countdown_start_ms
            if elapsed >= a_countdown_duration_ms:
                # Countdown complete, reset the game
                cards = create_deck(selected_mode)
                random.shuffle(cards)
                # Play shuffle sound on reset
                if start_sound is not None:
                    try:
                        start_sound.play()
                    except Exception:
                        pass
                card_flipped = [False for _ in range(16)]
                in_2x2_state = False
                original_4_card_indices = []
                shot_count = 0
                waiting_for_reset = False
                waiting_for_h_button = False
                waiting_for_a_countdown = False
                effect_active = False
                effect_label = None
                effect_target_idx = None
                # Reset floating text animations
                floating_text_1_active = False
                floating_text_1_label = None
                floating_text_1_start_pos = None
                floating_text_1_end_pos = None
                floating_text_2_active = False
                floating_text_2_label = None
                floating_text_2_start_pos = None
                floating_text_2_end_pos = None
                # Return to selection screen on reset
                selection_state_active = True
                dart_hits_locked = False
                engine.reset_blocking_state()
                selected_mode = "drink"
                selection_frame_index = 0
                selection_frame_start_ms = pygame.time.get_ticks()
                print("Game reset: returning to selection screen")

        # Handle button press when waiting for reset (for 'a' card)
        if waiting_for_reset:
            current_button_a = buttons.get("btn_a", False)
            # Detect button press (edge detection)
            if current_button_a and not last_button_a_state:
                # Reduce shot count to 0, then start countdown
                shot_count = 0
                waiting_for_reset = False
                waiting_for_a_countdown = True
                a_countdown_start_ms = pygame.time.get_ticks()
                print("Button A pressed: shot count reset to 0, starting countdown")
            last_button_a_state = current_button_a
        # Handle button press when waiting for 'h' button
        elif waiting_for_h_button:
            current_button_a = buttons.get("btn_a", False)
            # Detect button press (edge detection)
            if current_button_a and not last_button_a_state:
                # Halve the shot count
                # Special case: if current is 1, display as 0.5
                # For odd numbers, round up
                if shot_count == 1:
                    shot_count = 0.5
                elif (
                    isinstance(shot_count, int) and shot_count % 2 == 1
                ):  # Odd number > 1
                    shot_count = (shot_count + 1) // 2
                else:  # Even number or float
                    if isinstance(shot_count, float):
                        # If it's already a float (like 0.5), just divide by 2
                        shot_count = shot_count / 2
                    else:
                        shot_count = shot_count // 2
                waiting_for_h_button = False
                dart_hits_locked = False
                effect_label = None
                effect_target_idx = None
                print(f"Button A pressed: shot count halved to {shot_count}")
            last_button_a_state = current_button_a
        else:
            last_button_a_state = buttons.get("btn_a", False)

        # Process dart hits: register once when dart first appears; flip the card in the hit cell
        # Only process hits when in playing state (not in opening animation or selection screen)
        in_playing_state = not opening_animation_active and not selection_state_active

        # Process new dart hits (event-based: only when dart transitions from [-1, -1] to [x, y])
        for dart_index, x, y in dart_hits:
            # Only process hits when in playing state
            if in_playing_state and not dart_hits_locked:
                # Only consider hits within the 128x128 main grid
                if 0 <= x < 128 and 0 <= y < 128:
                    # Detect 4-card state for hit detection
                    unflipped_indices_hit = [
                        i for i in range(16) if not card_flipped[i]
                    ]
                    # Use in_2x2_state flag for hit detection
                    is_4_card_state_hit = in_2x2_state

                    if is_4_card_state_hit:
                        # Use 2x2 grid for hit detection in 4-card state
                        cols, rows = 2, 2
                        cell_w = 128 // cols  # 64
                        cell_h = 128 // rows  # 64
                        col = min(x // cell_w, cols - 1)
                        row = min(y // cell_h, rows - 1)
                        # Map 2x2 grid position to original card index (use original_4_card_indices)
                        grid_idx = row * 2 + col
                        if len(original_4_card_indices) == 4 and 0 <= grid_idx < 4:
                            idx = original_4_card_indices[grid_idx]
                        else:
                            idx = None
                    else:
                        # Use 4x4 grid for hit detection
                        cols, rows = 4, 4
                        cell_w = 128 // cols
                        cell_h = 128 // rows
                        col = min(x // cell_w, cols - 1)
                        row = min(y // cell_h, rows - 1)
                        idx = int(row * cols + col)

                    # Only process if card is not already flipped and idx is valid
                    if idx is not None and not card_flipped[idx]:
                        label = str(cards[idx])
                        card_flipped[idx] = True

                        # Play hit sound
                        if hit_sound is not None:
                            try:
                                hit_sound.play()
                            except Exception:
                                pass

                        # Update shot count based on card type
                        if label in ("a", "all"):
                            # Don't reset count yet - wait for button press
                            print(
                                f"Dart {dart_index} hit special 'a' at cell {idx} -> will reset shot count after button press"
                            )
                            # After "all"/takeall, ignore further dart hits until back to title/selection
                            dart_hits_locked = True
                            # Trigger effect overlay (big image)
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()
                            # Initialize takeall animation if in coin mode
                            if selected_mode == "coin":
                                takeall_frame_index = 0
                                takeall_frame_start_ms = pygame.time.get_ticks()
                            # Play drink sound for 'a' animation
                            if drink_sound is not None:
                                try:
                                    drink_sound.play()
                                except Exception:
                                    pass
                            # Ensure no additional hits in the same frame get processed
                            break
                        elif label == "h":
                            # Don't halve count yet - wait for button press
                            print(
                                f"Dart {dart_index} hit special 'h' at cell {idx} -> will halve shot count after button press"
                            )
                            # Trigger effect overlay (big image)
                            dart_hits_locked = True
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()
                            # Play drink sound for 'h' animation
                            if drink_sound is not None:
                                try:
                                    drink_sound.play()
                                except Exception:
                                    pass
                        elif label == "r":
                            # Reverse card: trigger effect but don't modify shot count
                            print(
                                f"Dart {dart_index} hit special 'r' at cell {idx} -> flip up and alpha-fade effect"
                            )
                            # Trigger effect overlay (big image)
                            dart_hits_locked = True
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()
                            # Play reverse sound for 'r' animation
                            if reverse_sound is not None:
                                try:
                                    reverse_sound.play()
                                except Exception:
                                    pass
                        elif label == "s":
                            # Skip card: trigger effect but don't modify shot count
                            print(
                                f"Dart {dart_index} hit special 's' at cell {idx} -> flip up and alpha-fade effect"
                            )
                            # Trigger effect overlay (big image)
                            dart_hits_locked = True
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()
                            # Play skip sound for 's' animation
                            if skip_sound is not None:
                                try:
                                    skip_sound.play()
                                except Exception:
                                    pass
                        elif label == "safe":
                            # Safe card: trigger effect but don't modify shot count
                            print(
                                f"Dart {dart_index} hit special 'safe' at cell {idx} -> flip up and alpha-fade effect"
                            )
                            # Trigger effect overlay (big image)
                            dart_hits_locked = True
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()
                            # Play hit sound for 'safe' animation (reuse hit sound)
                            if hit_sound is not None:
                                try:
                                    hit_sound.play()
                                except Exception:
                                    pass
                        elif label == "assign":
                            # Assign card: in coin mode, add 3; in drink mode, reduce by 1
                            previous_count = shot_count
                            if selected_mode == "coin":
                                # Coin mode: add 3 to total
                                if isinstance(shot_count, (int, float)):
                                    shot_count = shot_count + 3
                                else:
                                    shot_count = 3
                                if (
                                    isinstance(shot_count, float)
                                    and shot_count.is_integer()
                                ):
                                    shot_count = int(shot_count)
                                print(
                                    f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up, shot count increased from {previous_count} to {shot_count}"
                                )
                                # Trigger effect overlay for assign card (big image)
                                dart_hits_locked = True
                                effect_active = True
                                effect_label = label
                                effect_target_idx = idx
                                effect_start_ms = pygame.time.get_ticks()

                                current_time = pygame.time.get_ticks()

                                # First animation: main screen (with 32px offset)
                                start_x_1 = col * cell_w + cell_w // 2
                                start_y_1 = row * cell_h + cell_h // 2
                                end_x_1 = 80
                                end_y_1 = 130

                                floating_text_1_active = True
                                floating_text_1_label = "+3"
                                floating_text_1_start_pos = (start_x_1, start_y_1)
                                floating_text_1_end_pos = (end_x_1, end_y_1)
                                floating_text_1_start_ms = current_time

                                # Second animation: secondary screen (drops onto shot_count)
                                shot_count_x = 64 // 2 + 16
                                shot_count_y = 128 + 32 // 2
                                start_x_2 = shot_count_x
                                start_y_2 = 120
                                end_x_2 = shot_count_x
                                end_y_2 = shot_count_y
                                overlap_ms = 50
                                delay_ms = floating_text_1_duration_ms - overlap_ms

                                floating_text_2_active = True
                                floating_text_2_label = "+3"
                                floating_text_2_start_pos = (start_x_2, start_y_2)
                                floating_text_2_end_pos = (end_x_2, end_y_2)
                                floating_text_2_start_ms = current_time + delay_ms

                                if plus_sound is not None:
                                    try:
                                        plus_sound.play()
                                    except Exception:
                                        pass
                            else:
                                # Drink mode: reduce count by 1
                                if isinstance(shot_count, (int, float)):
                                    new_count = shot_count - 1
                                else:
                                    new_count = 0
                                shot_count = max(new_count, 0)
                                if (
                                    isinstance(shot_count, float)
                                    and shot_count.is_integer()
                                ):
                                    shot_count = int(shot_count)
                                print(
                                    f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up, shot count decreased from {previous_count} to {shot_count}"
                                )
                                # Trigger effect overlay for assign card (big image)
                                dart_hits_locked = True
                                effect_active = True
                                effect_label = label
                                effect_target_idx = idx
                                effect_start_ms = pygame.time.get_ticks()

                                current_time = pygame.time.get_ticks()

                                # First animation: main screen (with 32px offset)
                                start_x_1 = col * cell_w + cell_w // 2
                                start_y_1 = row * cell_h + cell_h // 2
                                end_x_1 = 80
                                end_y_1 = 130

                                floating_text_1_active = True
                                floating_text_1_label = "-1"
                                floating_text_1_start_pos = (start_x_1, start_y_1)
                                floating_text_1_end_pos = (end_x_1, end_y_1)
                                floating_text_1_start_ms = current_time

                                # Second animation: secondary screen (drops onto shot_count)
                                shot_count_x = 64 // 2 + 16
                                shot_count_y = 128 + 32 // 2
                                start_x_2 = shot_count_x
                                start_y_2 = 120
                                end_x_2 = shot_count_x
                                end_y_2 = shot_count_y
                                overlap_ms = 50
                                delay_ms = floating_text_1_duration_ms - overlap_ms

                                floating_text_2_active = True
                                floating_text_2_label = "-1"
                                floating_text_2_start_pos = (start_x_2, start_y_2)
                                floating_text_2_end_pos = (end_x_2, end_y_2)
                                floating_text_2_start_ms = current_time + delay_ms

                                if plus_sound is not None:
                                    try:
                                        plus_sound.play()
                                    except Exception:
                                        pass
                        elif label == "d1":
                            # d1 card: reduce count by 1 and trigger effect animation
                            previous_count = shot_count
                            if isinstance(shot_count, (int, float)):
                                new_count = shot_count - 1
                            else:
                                new_count = 0
                            shot_count = max(new_count, 0)
                            if (
                                isinstance(shot_count, float)
                                and shot_count.is_integer()
                            ):
                                shot_count = int(shot_count)
                            print(
                                f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up, shot count decreased from {previous_count} to {shot_count}"
                            )
                            # Trigger effect overlay for d1 card (big image)
                            dart_hits_locked = True
                            effect_active = True
                            effect_label = label
                            effect_target_idx = idx
                            effect_start_ms = pygame.time.get_ticks()

                            current_time = pygame.time.get_ticks()

                            # First animation: main screen (with 32px offset)
                            start_x_1 = col * cell_w + cell_w // 2
                            start_y_1 = row * cell_h + cell_h // 2
                            end_x_1 = 80
                            end_y_1 = 130

                            floating_text_1_active = True
                            floating_text_1_label = "-1"
                            floating_text_1_start_pos = (start_x_1, start_y_1)
                            floating_text_1_end_pos = (end_x_1, end_y_1)
                            floating_text_1_start_ms = current_time

                            # Second animation: secondary screen (drops onto shot_count)
                            shot_count_x = 64 // 2 + 16
                            shot_count_y = 128 + 32 // 2
                            start_x_2 = shot_count_x
                            start_y_2 = 120
                            end_x_2 = shot_count_x
                            end_y_2 = shot_count_y
                            overlap_ms = 50
                            delay_ms = floating_text_1_duration_ms - overlap_ms

                            floating_text_2_active = True
                            floating_text_2_label = "-1"
                            floating_text_2_start_pos = (start_x_2, start_y_2)
                            floating_text_2_end_pos = (end_x_2, end_y_2)
                            floating_text_2_start_ms = current_time + delay_ms

                            if plus_sound is not None:
                                try:
                                    plus_sound.play()
                                except Exception:
                                    pass
                        elif label.startswith("+"):
                            # Number cards: increase shot count by the value
                            try:
                                value = int(label[1:])  # Extract number after "+"
                                shot_count += value
                                print(
                                    f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up, shot count increased by {value} to {shot_count}"
                                )

                                current_time = pygame.time.get_ticks()

                                # First animation: main screen (with 32px offset)
                                # Calculate start position (center of card cell on main_surface)
                                start_x_1 = col * cell_w + cell_w // 2
                                start_y_1 = row * cell_h + cell_h // 2

                                # Calculate end position (slightly below main screen with fixed x=80)
                                end_x_1 = 80  # Fixed x coordinate
                                end_y_1 = 130  # Slightly below main screen (y=128)

                                floating_text_1_active = True
                                floating_text_1_label = label
                                floating_text_1_start_pos = (start_x_1, start_y_1)
                                floating_text_1_end_pos = (end_x_1, end_y_1)
                                floating_text_1_start_ms = current_time

                                # Second animation: secondary screen (drops onto shot_count)
                                # Calculate shot_count position (without offset)
                                shot_count_x = (
                                    64 // 2 + 16
                                )  # Center of secondary_surface (32) + offset (16) = 48
                                shot_count_y = (
                                    128 + 32 // 2
                                )  # 128 (start of secondary) + center of 32 height = 144

                                # Second animation starts from above secondary screen
                                start_x_2 = shot_count_x
                                start_y_2 = 120

                                # Second animation ends at shot_count position
                                end_x_2 = shot_count_x
                                end_y_2 = shot_count_y

                                # Delay second animation start by 750ms (50ms before first ends)
                                overlap_ms = 50
                                delay_ms = (
                                    floating_text_1_duration_ms - overlap_ms
                                )  # 800 - 50 = 750ms

                                floating_text_2_active = True
                                floating_text_2_label = label
                                floating_text_2_start_pos = (start_x_2, start_y_2)
                                floating_text_2_end_pos = (end_x_2, end_y_2)
                                floating_text_2_start_ms = current_time + delay_ms

                                # Play plus sound during animation
                                if plus_sound is not None:
                                    try:
                                        plus_sound.play()
                                    except Exception:
                                        pass
                            except ValueError:
                                print(
                                    f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up"
                                )
                        else:
                            print(
                                f"Dart {dart_index} hit cell {idx} ({col},{row}) -> flip '{label}' up"
                            )

        # Clear screen
        screen.fill((255, 255, 255))

        # Detect 4-card state: check if exactly 4 unflipped cards remain
        unflipped_indices = [i for i in range(16) if not card_flipped[i]]
        # Enter 2x2 state when we first reach 4 unflipped cards, stay in it once entered
        if len(unflipped_indices) == 4 and not in_2x2_state:
            in_2x2_state = True
            # Store the original 4 card indices
            original_4_card_indices = unflipped_indices.copy()
        is_4_card_state = in_2x2_state

        # Mapping function: map 2x2 grid position to original card index
        def grid_pos_to_card_idx(row, col):
            """Map 2x2 grid position (row, col) to original card index in 4-card state."""
            if not is_4_card_state:
                return None
            # In 2x2 state, use the original 4 card indices (regardless of flip state)
            if len(original_4_card_indices) == 4:
                grid_idx = row * 2 + col
                if 0 <= grid_idx < 4:
                    return original_4_card_indices[grid_idx]
            return None

        # Render opening animation if active (blocks normal game rendering)
        if opening_animation_active and opening_frame_index < len(opening_images):
            # Display current opening frame
            main_surface.fill((0, 0, 0, 0))
            img = opening_images[opening_frame_index]
            img_rect = img.get_rect(center=main_surface.get_rect().center)
            main_surface.blit(img, img_rect)
            screen.blit(main_surface, (0, 0))

            # Secondary surface remains visible during opening animation
            secondary_surface.fill((0, 0, 0))
            if beer_image is not None:
                secondary_surface.blit(beer_image, (6, 6))
            # Handle 0.5 display specially
            if shot_count == 0.5:
                count_text = "0.5"
            else:
                count_text = f"{int(shot_count)}"
            count_surface = font.render(count_text, False, (255, 255, 255))
            count_rect = count_surface.get_rect(
                center=secondary_surface.get_rect().center
            )
            count_rect.x += 16
            secondary_surface.blit(count_surface, count_rect)
            screen.blit(secondary_surface, (0, 128))

            pygame.display.flip()
            engine.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
            )
            clock.tick(60)
            continue  # Skip normal game rendering during opening animation

        # Render selection screen if active (blocks normal game rendering)
        if selection_state_active:
            # Display first opening frame as background
            main_surface.fill((0, 0, 0, 0))
            if len(opening_images) > 0:
                bg_img = opening_images[0]
                img_rect = bg_img.get_rect(center=main_surface.get_rect().center)
                main_surface.blit(bg_img, img_rect)

            # Display current selection animation frame (aligned to bottom center, 5px up)
            anim_images = (
                selection_beer_images
                if selected_mode == "drink"
                else selection_coin_images
            )
            if len(anim_images) > 0 and selection_frame_index < len(anim_images):
                anim_img = anim_images[selection_frame_index]
                # Align to bottom center of main surface, moved up by 5px
                anim_rect = anim_img.get_rect()
                anim_rect.centerx = main_surface.get_rect().centerx
                anim_rect.bottom = main_surface.get_rect().bottom - 5
                main_surface.blit(anim_img, anim_rect)

            screen.blit(main_surface, (0, 0))

            # Secondary surface remains visible during selection
            secondary_surface.fill((0, 0, 0))
            # Show beer.png or coin animation at the same center position
            # Calculate center position based on beer.png's original position (6, 6)
            if beer_image is not None:
                beer_center_x = 6 + beer_image.get_width() // 2
                beer_center_y = 6 + beer_image.get_height() // 2
            else:
                # Fallback to secondary surface center if beer image not loaded
                beer_center_x = secondary_surface.get_rect().centerx
                beer_center_y = secondary_surface.get_rect().centery

            if selected_mode == "drink" and beer_image is not None:
                beer_rect = beer_image.get_rect(center=(beer_center_x, beer_center_y))
                secondary_surface.blit(beer_image, beer_rect)
            elif selected_mode == "coin" and len(coin_secondary_frames) > 0:
                coin_frame = coin_secondary_frames[coin_secondary_frame_index]
                coin_rect = coin_frame.get_rect(center=(beer_center_x, beer_center_y))
                secondary_surface.blit(coin_frame, coin_rect)

            # Display shot count during selection
            # Handle 0.5 display specially
            if shot_count == 0.5:
                count_text = "0.5"
            else:
                count_text = f"{int(shot_count)}"
            count_surface = font.render(count_text, False, (255, 255, 255))
            count_rect = count_surface.get_rect(
                center=secondary_surface.get_rect().center
            )
            count_rect.x += 16
            secondary_surface.blit(count_surface, count_rect)

            screen.blit(secondary_surface, (0, 128))

            pygame.display.flip()
            engine.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
            )
            clock.tick(60)
            continue  # Skip normal game rendering during selection screen

        # Main rendering area: 128x128 at (0, 0)
        # Clear to transparent first (since we're using SRCALPHA)
        main_surface.fill((0, 0, 0, 0))
        # Use bg_4.png in 4-card state, otherwise use bg.png
        if is_4_card_state:
            if bg_4_image is not None:
                main_surface.blit(bg_4_image, (0, 0))
            else:
                main_surface.fill((230, 230, 230))
        else:
            if bg_image is not None:
                main_surface.blit(bg_image, (0, 0))
            else:
                main_surface.fill((230, 230, 230))

        # Draw grid; use 2x2 in 4-card state, otherwise 4x4
        if is_4_card_state:
            # Draw 2x2 grid for 4 unflipped cards
            cols, rows = 2, 2
            cell_w = main_surface.get_width() // cols
            cell_h = main_surface.get_height() // rows
            for row in range(rows):
                for col in range(cols):
                    x = col * cell_w
                    y = row * cell_h
                    cell_rect = pygame.Rect(x, y, cell_w, cell_h)
                    inner_rect = cell_rect.inflate(-2, -2)
                    # Map 2x2 grid position to original card index
                    idx = grid_pos_to_card_idx(row, col)
                    if idx is not None and card_flipped[idx]:
                        label = str(cards[idx])
                        # Use _m.png images in 4-card state
                        # Use coin assets for 'a' and 'assign' if coin mode is selected
                        if selected_mode == "coin" and label in ("a", "assign"):
                            img = coin_card_images_m.get(label)
                        else:
                            img = card_images_m.get(label)
                        if img is not None:
                            # Draw at native size, centered in the cell
                            img_rect = img.get_rect(center=inner_rect.center)
                            main_surface.blit(img, img_rect)
                        else:
                            # Use larger font for plus labels in 4-card state
                            if label.startswith("+"):
                                text_surface = font_large.render(
                                    label, False, (255, 126, 0)
                                )
                            else:
                                text_surface = font.render(label, False, (255, 126, 0))
                            text_rect = text_surface.get_rect(center=inner_rect.center)
                            main_surface.blit(text_surface, text_rect)
                    # If face-down: draw nothing (no rectangles)
        else:
            # Draw 4x4 grid; only draw content for flipped cards (no rounded rectangles)
            cols, rows = 4, 4
            cell_w = main_surface.get_width() // cols
            cell_h = main_surface.get_height() // rows
            for row in range(rows):
                for col in range(cols):
                    x = col * cell_w
                    y = row * cell_h
                    cell_rect = pygame.Rect(x, y, cell_w, cell_h)
                    inner_rect = cell_rect.inflate(-2, -2)
                    idx = row * cols + col
                    if card_flipped[idx]:
                        label = str(cards[idx])
                        # Use coin assets for 'a' and 'assign' if coin mode is selected
                        if selected_mode == "coin" and label in ("a", "assign"):
                            img = coin_card_images.get(label)
                        else:
                            img = card_images.get(label)
                        if img is not None:
                            # Draw at native size, centered in the cell
                            img_rect = img.get_rect(center=inner_rect.center)
                            main_surface.blit(img, img_rect)
                        else:
                            text_surface = font.render(label, False, (255, 126, 0))
                            text_rect = text_surface.get_rect(center=inner_rect.center)
                            main_surface.blit(text_surface, text_rect)
                    # If face-down: draw nothing (no rectangles)

        # If an effect is active, render a fullscreen alpha-fading image over the grid
        # Check if effect_label exists in full_images or coin_full_images (for coin mode)
        effect_has_image = effect_label in full_images or (
            selected_mode == "coin" and effect_label in coin_full_images
        )
        if effect_active and effect_has_image:
            elapsed = pygame.time.get_ticks() - effect_start_ms
            if elapsed >= effect_duration_ms:
                # End animation effect: no flip here (already flipped at start)
                # If 'a' card was hit, show reset prompt and keep image visible
                # If 'h' card was hit, show button prompt and keep image visible
                was_a_card = effect_label == "a"
                was_h_card = effect_label == "h"
                effect_active = False
                if was_a_card:
                    waiting_for_reset = True
                    # Keep effect_label as "a" so we can continue displaying the image
                elif was_h_card:
                    waiting_for_h_button = True
                    # Keep effect_label as "h" so we can continue displaying the image
                else:
                    effect_label = None
                    effect_target_idx = None
                # Unlock dart hits once big-image phase is done, unless we're still in a prompt/countdown
                dart_hits_locked = (
                    waiting_for_reset or waiting_for_h_button or waiting_for_a_countdown
                )
            else:
                # Dim the background during special card animation (behind the big card PNG)
                main_surface.blit(dim_overlay, (0, 0))

                # Display image at full opacity (no fade animation)
                # Use coin assets for 'a' and 'assign' if coin mode is selected
                # For 'a' in coin mode, use animated takeall frames
                if effect_label is not None:
                    if selected_mode == "coin" and effect_label == "a":
                        # Update takeall animation frame
                        current_time = pygame.time.get_ticks()
                        elapsed_frame = current_time - takeall_frame_start_ms
                        if elapsed_frame >= takeall_frame_duration_ms:
                            if len(takeall_frames) > 0:
                                takeall_frame_index = (takeall_frame_index + 1) % len(
                                    takeall_frames
                                )
                            takeall_frame_start_ms = current_time
                        # Display current takeall frame
                        if len(takeall_frames) > 0 and takeall_frame_index < len(
                            takeall_frames
                        ):
                            img = takeall_frames[takeall_frame_index]
                        else:
                            img = coin_full_images.get(effect_label)
                    elif selected_mode == "coin" and effect_label == "assign":
                        img = coin_full_images.get(effect_label)
                    else:
                        img = full_images.get(effect_label)
                else:
                    img = None
                if img is not None:
                    img_rect = img.get_rect(center=main_surface.get_rect().center)
                    main_surface.blit(img, img_rect)

        # If waiting for reset, keep 'a' image visible (static, no animation)
        if waiting_for_reset and effect_label == "a":
            # Dim the background (use pre-created dim overlay)
            main_surface.blit(dim_overlay, (0, 0))

            # Display 'a' image at full opacity (centered)
            # Use coin assets for 'a' if coin mode is selected
            if selected_mode == "coin":
                img = coin_full_images.get("a")
            else:
                img = full_images.get("a")
            if img is not None:
                img_rect = img.get_rect(center=main_surface.get_rect().center)
                main_surface.blit(img, img_rect)

            # Display "Press A" text on main screen
            hint_font = pygame.font.Font(font_path, 9)
            press_text = "press a when done"
            press_surface = hint_font.render(press_text, False, (255, 255, 255))
            press_rect = press_surface.get_rect(center=(64, 120))
            main_surface.blit(press_surface, press_rect)

        # If waiting for 'h' button, keep 'h' image visible (static, no animation)
        if waiting_for_h_button and effect_label == "h":
            # Dim the background (use pre-created dim overlay)
            main_surface.blit(dim_overlay, (0, 0))

            # Display 'h' image at full opacity (centered)
            img = full_images.get("h")
            if img is not None:
                img_rect = img.get_rect(center=main_surface.get_rect().center)
                main_surface.blit(img, img_rect)

            # Display "Press A" text on main screen
            hint_font = pygame.font.Font(font_path, 9)
            press_text = "press a when done"
            press_surface = hint_font.render(press_text, False, (255, 255, 255))
            press_rect = press_surface.get_rect(center=(64, 120))
            main_surface.blit(press_surface, press_rect)

        # If waiting for 'a' countdown, show countdown (or just dimmed screen)
        if waiting_for_a_countdown:
            # Dim the background (use pre-created dim overlay)
            main_surface.blit(dim_overlay, (0, 0))
            # Could optionally show countdown text here if needed

        screen.blit(main_surface, (0, 0))

        # Secondary rendering area: 64x32 at (0, 128)
        # Fill with black background
        secondary_surface.fill((0, 0, 0))

        # Display beer image or coin animation at the same center position
        # Calculate center position based on beer.png's original position (6, 6)
        if beer_image is not None:
            beer_center_x = 6 + beer_image.get_width() // 2
            beer_center_y = 6 + beer_image.get_height() // 2
        else:
            # Fallback to secondary surface center if beer image not loaded
            beer_center_x = secondary_surface.get_rect().centerx
            beer_center_y = secondary_surface.get_rect().centery

        if selected_mode == "drink" and beer_image is not None:
            beer_rect = beer_image.get_rect(center=(beer_center_x, beer_center_y))
            secondary_surface.blit(beer_image, beer_rect)
        elif selected_mode == "coin" and len(coin_secondary_frames) > 0:
            coin_frame = coin_secondary_frames[coin_secondary_frame_index]
            coin_rect = coin_frame.get_rect(center=(beer_center_x, beer_center_y))
            secondary_surface.blit(coin_frame, coin_rect)

        # Display shot count (always show, even when waiting for reset)
        # Handle 0.5 display specially
        if shot_count == 0.5:
            count_text = "0.5"
        else:
            count_text = f"{int(shot_count)}"
        count_surface = font.render(count_text, False, (255, 255, 255))
        count_rect = count_surface.get_rect(center=secondary_surface.get_rect().center)
        count_rect.x += 16  # Move right by 6px
        secondary_surface.blit(count_surface, count_rect)

        screen.blit(secondary_surface, (0, 128))

        # Render first floating text animation (for +{1|2|3} cards) - main screen
        if (
            floating_text_1_active
            and floating_text_1_label is not None
            and floating_text_1_start_pos is not None
            and floating_text_1_end_pos is not None
        ):
            current_time = pygame.time.get_ticks()
            elapsed = current_time - floating_text_1_start_ms
            if elapsed >= floating_text_1_duration_ms:
                # Animation complete
                floating_text_1_active = False
                floating_text_1_label = None
                floating_text_1_start_pos = None
                floating_text_1_end_pos = None
            else:
                # Calculate current position (linear interpolation)
                progress = elapsed / floating_text_1_duration_ms
                current_x = (
                    floating_text_1_start_pos[0]
                    + (floating_text_1_end_pos[0] - floating_text_1_start_pos[0])
                    * progress
                )
                current_y = (
                    floating_text_1_start_pos[1]
                    + (floating_text_1_end_pos[1] - floating_text_1_start_pos[1])
                    * progress
                )

                # Render only when within main screen bounds (clip to main screen)
                if current_y < 128:
                    text_surface = font.render(
                        floating_text_1_label, False, (255, 126, 0)
                    )
                    text_rect = text_surface.get_rect(center=(current_x, current_y))
                    screen.blit(text_surface, text_rect)

        # Render second floating text animation (for +{1|2|3} cards) - secondary screen
        if (
            floating_text_2_active
            and floating_text_2_label is not None
            and floating_text_2_start_pos is not None
            and floating_text_2_end_pos is not None
        ):
            current_time = pygame.time.get_ticks()
            # Check if animation should start (delayed start)
            if current_time >= floating_text_2_start_ms:
                elapsed = current_time - floating_text_2_start_ms
                if elapsed >= floating_text_2_duration_ms:
                    # Animation complete
                    floating_text_2_active = False
                    floating_text_2_label = None
                    floating_text_2_start_pos = None
                    floating_text_2_end_pos = None
                else:
                    # Calculate current position (linear interpolation)
                    progress = elapsed / floating_text_2_duration_ms
                    current_x = (
                        floating_text_2_start_pos[0]
                        + (floating_text_2_end_pos[0] - floating_text_2_start_pos[0])
                        * progress
                    )
                    current_y = (
                        floating_text_2_start_pos[1]
                        + (floating_text_2_end_pos[1] - floating_text_2_start_pos[1])
                        * progress
                    )

                    # Render with clipping to secondary screen bounds
                    # Secondary display is at (0, 128) with size 64x32
                    # Save current clipping rectangle
                    old_clip = screen.get_clip()
                    # Set clipping rectangle to secondary display area
                    screen.set_clip(pygame.Rect(0, 128, 64, 32))
                    text_surface = font.render(
                        floating_text_2_label, False, (255, 126, 0)
                    )
                    text_rect = text_surface.get_rect(center=(current_x, current_y))
                    screen.blit(text_surface, text_rect)
                    # Restore original clipping rectangle
                    screen.set_clip(old_clip)

        pygame.display.flip()
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
        )
        clock.tick(60)
