import pygame
import sys
import numpy as np
from board.dartboard import Dartboard
from title_screen import TitleScreen
from settings_screen import SettingsScreen
import os
from pydartsnut import Dartsnut

engine = Dartsnut()

# Initialize Pygame
pygame.init()

# Initialize pygame mixer for sound
pygame.mixer.init()

# Screen dimensions
SCREEN_WIDTH = 128
SCREEN_HEIGHT = 160
BOARD_SIZE = 128

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


# Sound system
def load_sounds():
    """Load all game sounds"""
    sounds = {}
    sound_files = {
        "bgm": "sound/bgm.mp3",
        "button": "sound/button.mp3",
        "hightscore": "sound/hightscore.mp3",
        "hit": "sound/hit.mp3",
        "miss": "sound/miss.mp3",
        "start": "sound/start.mp3",
        "victory": "sound/victory.mp3",
    }

    for sound_name, file_path in sound_files.items():
        try:
            sounds[sound_name] = pygame.mixer.Sound(file_path)
            print(f"Loaded sound: {sound_name}")
        except pygame.error as e:
            print(f"Failed to load sound {sound_name}: {e}")
            sounds[sound_name] = None

    return sounds


def play_sound(sounds, sound_name, volume=0.5, settings_screen=None):
    """Play a sound if it's loaded and SFX is enabled"""
    # Check if SFX is enabled (skip BGM sounds for SFX check)
    if (
        settings_screen
        and sound_name != "bgm"
        and not settings_screen.get_sfx_enabled()
    ):
        return

    if sound_name in sounds and sounds[sound_name] is not None:
        sounds[sound_name].set_volume(volume)
        sounds[sound_name].play()


# Game states
GAME_STATE_TITLE = "title"
GAME_STATE_SETTINGS = "settings"
GAME_STATE_PLAYING = "playing"

# Game modes
GAME_MODE_NORMAL = "normal"
GAME_MODE_DOUBLE = "double"
GAME_MODE_TRIPLE = "triple"


def _validate_hit(dartboard, dart_x, dart_y, target_number, game_mode=GAME_MODE_NORMAL):
    """Validate if a dart hit is on the correct target for Around the World
    target_number: 1-20 for sectors, 0 for bullseye (after hitting 20)
    """
    if dart_x < 0 or dart_y < 0 or dart_x >= BOARD_SIZE or dart_y >= BOARD_SIZE:
        return False, 0, "miss"

    # Get the score for this position
    score = dartboard.get_score(dart_x, dart_y)

    # Get the sector index to determine the base sector number
    sector_index = dartboard.get_sector_index(dart_x, dart_y)

    if sector_index < 0:
        return False, score, "miss"

    # Special case: target is bullseye (0)
    if target_number == 0:
        # Bullseye target: must hit either double bull (50) or single bull (25)
        if sector_index == 0:
            # Double bull (50) - valid bull hit
            hit_type = "double_bull"
            return True, score, hit_type
        elif sector_index == 1:
            # Single bull (25) - valid bull hit
            hit_type = "single_bull"
            return True, score, hit_type
        else:
            # Not a bull hit
            return False, score, "wrong_target"

    # Normal sector targets (1-20)
    # Sector indices: 0 = double bull (50), 1 = single bull (25), 2+ = main sectors
    if sector_index == 0:
        # Double bull (50) - not a valid target for sectors 1-20
        return False, score, "wrong_target"
    elif sector_index == 1:
        # Single bull (25) - not a valid target for sectors 1-20
        return False, score, "wrong_target"
    else:
        # Main sectors: calculate which of the 20 sectors this is
        main_sector = (sector_index - 2) // 4
        if 0 <= main_sector < len(dartboard.SCORES):
            base_sector_number = dartboard.SCORES[main_sector]
        else:
            return False, score, "wrong_target"

    # Check if the base sector number matches the target
    if base_sector_number != target_number:
        return False, score, "wrong_target"

    # Determine hit type based on the actual score
    # Score can be base_sector_number (single), base_sector_number * 2 (double), or base_sector_number * 3 (triple)
    if score == base_sector_number:
        hit_type = "single"
    elif score == base_sector_number * 2:
        hit_type = "double"
    elif score == base_sector_number * 3:
        hit_type = "triple"
    else:
        # Unexpected score - shouldn't happen but handle it
        return False, score, "wrong_target"

    # Check game mode requirements
    if game_mode == GAME_MODE_DOUBLE and hit_type != "double":
        return False, score, "wrong_mode"
    elif game_mode == GAME_MODE_TRIPLE and hit_type != "triple":
        return False, score, "wrong_mode"

    return True, score, hit_type


def _draw_game_secondary_screen(
    screen,
    num_players,
    current_player,
    player_targets,
    player_scores,
    game_completed,
    winner,
    darts_thrown,
    max_darts_per_turn,
    waiting_for_next_turn,
    current_time,
    game_mode,
):
    """Draw the secondary screen (64x32) at bottom left for game info"""
    secondary_x = 0
    secondary_y = 128

    secondary_area = pygame.Surface((64, 32))
    secondary_area.fill((0, 0, 0))

    def _get_font(size):
        try:
            return pygame.font.Font("board/PICO-8.ttf", size)
        except:
            return pygame.font.Font(None, size)

    font = _get_font(8)

    # Colors
    label_inactive = (180, 180, 180)
    p_colors = [
        (255, 0, 0),  # P1 red
        (0, 128, 255),  # P2 blue
        (0, 200, 0),  # P3 green
        (255, 200, 0),  # P4 yellow
    ]
    value_color = (255, 255, 255)
    time_label_color = (255, 255, 100)
    mode_color = (0, 255, 255)

    def _draw_player_label(surface, text, center, active_color):
        txt = font.render(text, False, active_color)
        rect = txt.get_rect(center=center)
        surface.blit(txt, rect)

    def _draw_value(surface, text, center, color=value_color):
        txt = font.render(text, False, color)
        rect = txt.get_rect(center=center)
        surface.blit(txt, rect)

    def _compute_player_rects(total_width, players, gap_px, x_start, y, h):
        usable = total_width - gap_px * (players - 1)
        if usable < players:
            base = 1
            remainder = 0
        else:
            base = usable // players
            remainder = usable % players

        rects = []
        x_cursor = x_start
        for i in range(players):
            w = base + (1 if i < remainder else 0)
            rects.append(pygame.Rect(x_cursor, y, w, h))
            x_cursor += w
            if i != players - 1:
                x_cursor += gap_px
        return rects

    # Show winner time when completed, otherwise show game info
    if not game_completed:
        # Header bar with "next"
        pygame.draw.rect(secondary_area, (245, 195, 66), (1, 13, 62, 18))
        next_font = _get_font(4)
        next_text = next_font.render("next", False, (0, 0, 0))
        next_text_rect = next_text.get_rect(center=(32, 16))
        secondary_area.blit(next_text, next_text_rect)

        if num_players >= 2:
            # Compute evenly split rectangles within 62px width, 2px gaps
            rects = _compute_player_rects(
                total_width=62, players=num_players, gap_px=2, x_start=1, y=19, h=11
            )

            # Top labels centered over each rect
            for idx, r in enumerate(rects):
                color = p_colors[idx] if current_player == idx else label_inactive
                _draw_player_label(secondary_area, f"P{idx+1}", (r.centerx, 8), color)

            # Bottom value rectangles and centered values
            for idx, r in enumerate(rects):
                # Display next target: show number for 1-20, "b" for bullseye (0)
                if idx < len(player_targets):
                    target = player_targets[idx]
                    next_target = "O" if target == 0 else str(target)
                else:
                    next_target = "/"
                pygame.draw.rect(secondary_area, (0, 0, 0), r)
                _draw_value(
                    secondary_area, next_target, (r.centerx, r.top + r.height // 2)
                )

        else:
            # Single player: mirror 2-player layout; second slot is time
            rects = _compute_player_rects(
                total_width=62, players=2, gap_px=2, x_start=1, y=19, h=11
            )

            # Labels: P1 and T centered over each rect
            _draw_player_label(secondary_area, "P1", (rects[0].centerx, 8), p_colors[0])
            _draw_player_label(
                secondary_area, "T", (rects[1].centerx, 8), time_label_color
            )

            # Values: player next target and time seconds
            pygame.draw.rect(secondary_area, (0, 0, 0), rects[0])
            # Display next target: show number for 1-20, "b" for bullseye (0)
            if len(player_targets) > 0:
                target = player_targets[0]
                next_target = "O" if target == 0 else str(target)
            else:
                next_target = "/"
            _draw_value(
                secondary_area, next_target, (rects[0].centerx, rects[0].centery)
            )

            pygame.draw.rect(secondary_area, (0, 0, 0), rects[1])
            time_seconds = max(0, current_time // 1000)  # Ensure non-negative
            if time_seconds > 999:
                _draw_value(
                    secondary_area,
                    f"{time_seconds}",
                    (rects[1].centerx, rects[1].centery),
                )
            else:
                _draw_value(
                    secondary_area,
                    f"{time_seconds}s",
                    (rects[1].centerx, rects[1].centery),
                )
    else:
        # Game completed - display winner's time
        # Header bar with "TIME"
        pygame.draw.rect(secondary_area, (245, 195, 66), (1, 13, 62, 18))
        time_header_font = _get_font(4)
        time_header_text = time_header_font.render("TIME", False, (0, 0, 0))
        time_header_rect = time_header_text.get_rect(center=(32, 16))
        secondary_area.blit(time_header_text, time_header_rect)

        # Display time value in the bottom area
        time_rect = pygame.Rect(1, 19, 62, 11)
        pygame.draw.rect(secondary_area, (0, 0, 0), time_rect)
        time_seconds = max(0, current_time // 1000)  # Ensure non-negative
        if time_seconds > 999:
            _draw_value(
                secondary_area,
                f"{time_seconds}",
                (time_rect.centerx, time_rect.centery),
            )
        else:
            _draw_value(
                secondary_area,
                f"{time_seconds}s",
                (time_rect.centerx, time_rect.centery),
            )

    screen.blit(secondary_area, (secondary_x, secondary_y))


def main():
    # Create the screen
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Around The World - Dart Game")

    # Load sounds
    sounds = load_sounds()

    # Create the title screen
    title_screen = TitleScreen(SCREEN_WIDTH, SCREEN_HEIGHT)

    # Create the settings screen
    settings_screen = SettingsScreen(SCREEN_WIDTH, SCREEN_HEIGHT)

    # Start background music for the entire session (if BGM is enabled)
    if sounds["bgm"] is not None and settings_screen.get_bgm_enabled():
        sounds["bgm"].set_volume(0.3)
        sounds["bgm"].play(-1)  # Loop indefinitely

    # Create the dartboard
    dartboard = Dartboard(width=BOARD_SIZE, height=BOARD_SIZE)

    # Clock for controlling frame rate
    clock = pygame.time.Clock()

    # Game state
    game_state = GAME_STATE_TITLE
    num_players = 2
    game_mode = GAME_MODE_NORMAL

    # Around the World game state
    current_player = 0
    current_target = 1  # Start with target 1
    player_targets = [1 for _ in range(num_players)]  # Each player's current target
    player_scores = [0 for _ in range(num_players)]  # Track completed targets
    game_completed = False
    winner = -1

    # Track last valid sector number hit per player (as string); '/' means none yet
    last_valid_sector = ["/" for _ in range(num_players)]

    # Time tracking
    game_start_time = 0
    current_time = 0
    paused_time = 0  # Time accumulated during pauses
    pause_start_time = 0  # When the current pause started (for single player mode)

    # Turn management
    darts_thrown = 0  # Darts thrown in current turn
    max_darts_per_turn = 3
    turn_completed = False
    waiting_for_next_turn = False

    # Track previous BGM setting to detect changes
    previous_bgm_enabled = settings_screen.get_bgm_enabled()

    # Main game loop
    running = True
    while running:
        # Update current time
        if game_state == GAME_STATE_PLAYING:
            # Freeze timer when game is completed
            if not game_completed:
                # Pause timer during turn switch in single player mode
                if num_players == 1 and waiting_for_next_turn:
                    # Timer is paused during turn switch in single player
                    # Track when pause started if not already tracking
                    if pause_start_time == 0:
                        pause_start_time = pygame.time.get_ticks()
                    # Keep current_time unchanged
                    pass
                else:
                    # Timer runs normally
                    # If we were paused, calculate pause duration and add to paused_time
                    if pause_start_time > 0:
                        pause_duration = pygame.time.get_ticks() - pause_start_time
                        paused_time += pause_duration
                        pause_start_time = 0  # Reset pause tracking
                    current_time = (
                        pygame.time.get_ticks() - game_start_time - paused_time
                    )
                    # Ensure current_time is never negative
                    if current_time < 0:
                        current_time = 0

        # Handle events
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                running = False

        # Handle button presses from Dartsnut (event-based button events)
        button_events = engine.get_button_events()

        # Check for button presses (button_events are one-shot per press)
        if button_events.get("btn_a"):
            # A button pressed
            play_sound(sounds, "button", 0.3, settings_screen)
            if game_completed and game_state == GAME_STATE_PLAYING:
                # Game completed - press A to go back to title
                game_state = GAME_STATE_TITLE
                print("Game completed. Returning to title screen.")
            elif waiting_for_next_turn:
                # Player pressed A to end turn and switch to next player
                # Calculate pause duration before resuming timer in single player mode
                if num_players == 1 and pause_start_time > 0:
                    pause_duration = pygame.time.get_ticks() - pause_start_time
                    paused_time += pause_duration
                    pause_start_time = 0
                waiting_for_next_turn = False
                turn_completed = False
                darts_thrown = 0
                current_player = (current_player + 1) % num_players
                print(f"Turn ended. Switching to Player {current_player + 1}")
            elif game_state == GAME_STATE_PLAYING and not game_completed:
                # A button pressed during gameplay - switch to next player at any time
                # Calculate pause duration before resuming timer in single player mode
                if num_players == 1 and pause_start_time > 0:
                    pause_duration = pygame.time.get_ticks() - pause_start_time
                    paused_time += pause_duration
                    pause_start_time = 0
                waiting_for_next_turn = False
                turn_completed = False
                darts_thrown = 0
                current_player = (current_player + 1) % num_players
                print(f"Player switched. Now Player {current_player + 1}'s turn")
            elif game_state == GAME_STATE_TITLE:
                result = title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                )
                if result == "start_game":
                    game_state = GAME_STATE_PLAYING
                    num_players = settings_screen.get_num_players()
                    game_mode = settings_screen.get_game_mode()
                    # Reset game state for new game
                    current_player = 0
                    current_target = 1
                    player_targets = [1 for _ in range(num_players)]
                    player_scores = [0 for _ in range(num_players)]
                    game_completed = False
                    winner = -1
                    darts_thrown = 0
                    turn_completed = False
                    waiting_for_next_turn = False
                    # Initialize time tracking
                    game_start_time = pygame.time.get_ticks()
                    paused_time = 0  # Reset paused time for new game
                    pause_start_time = 0  # Reset pause start time for new game
                    # Reset last valid sector display
                    last_valid_sector = ["/" for _ in range(num_players)]
                    # Play start sound
                    play_sound(sounds, "start", 0.6, settings_screen)
                    print(f"Starting game with {num_players} players")
                elif result == "settings":
                    game_state = GAME_STATE_SETTINGS
            elif game_state == GAME_STATE_SETTINGS:
                result = settings_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                )
                if result == "back_to_title":
                    game_state = GAME_STATE_TITLE
                    # Update title screen with settings
                    title_screen.set_num_players(settings_screen.get_num_players())

        if button_events.get("btn_b"):
            # B button pressed (back/escape)
            play_sound(sounds, "button", 0.3, settings_screen)
            if game_state == GAME_STATE_PLAYING:
                game_state = GAME_STATE_TITLE
            elif game_state == GAME_STATE_SETTINGS:
                game_state = GAME_STATE_TITLE
            elif game_state == GAME_STATE_TITLE:
                result = title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b)
                )
                if result == "settings":
                    game_state = GAME_STATE_SETTINGS
            else:
                running = False

        if button_events.get("btn_up"):
            # Up button pressed
            play_sound(sounds, "button", 0.2, settings_screen)
            if game_state == GAME_STATE_TITLE:
                title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)
                )
            elif game_state == GAME_STATE_SETTINGS:
                settings_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)
                )

        if button_events.get("btn_down"):
            # Down button pressed
            play_sound(sounds, "button", 0.2, settings_screen)
            if game_state == GAME_STATE_TITLE:
                title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
                )
            elif game_state == GAME_STATE_SETTINGS:
                settings_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
                )

        if button_events.get("btn_left"):
            # Left button pressed
            play_sound(sounds, "button", 0.2, settings_screen)
            if game_state == GAME_STATE_TITLE:
                title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
                )
            elif game_state == GAME_STATE_SETTINGS:
                settings_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
                )

        if button_events.get("btn_right"):
            # Right button pressed
            play_sound(sounds, "button", 0.2, settings_screen)
            if game_state == GAME_STATE_TITLE:
                title_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT)
                )
            elif game_state == GAME_STATE_SETTINGS:
                settings_screen.handle_input(
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT)
                )

        # Check for BGM setting changes
        current_bgm_enabled = settings_screen.get_bgm_enabled()
        if current_bgm_enabled != previous_bgm_enabled:
            if current_bgm_enabled and sounds["bgm"] is not None:
                # BGM was turned on - start playing
                sounds["bgm"].set_volume(0.3)
                sounds["bgm"].play(-1)
            elif not current_bgm_enabled:
                # BGM was turned off - stop playing
                pygame.mixer.stop()
            previous_bgm_enabled = current_bgm_enabled
        # Handle dart hits from Dartsnut engine
        if (
            game_state == GAME_STATE_PLAYING
            and not game_completed
            and not waiting_for_next_turn
        ):
            # Get new dart hits (event-based: only when dart transitions from [-1, -1] to [x, y])
            dart_hits = engine.get_dart_hits()

            # Process each new dart hit
            for dart_index, dart_x, dart_y in dart_hits:
                current_target_number = player_targets[current_player]

                # Count this dart
                darts_thrown += 1
                print(f"Dart {darts_thrown}/3 thrown by Player {current_player + 1}")

                # Validate the hit
                is_valid, score, hit_type = _validate_hit(
                    dartboard, dart_x, dart_y, current_target_number, game_mode
                )

                print(
                    f"Dart hit at ({dart_x}, {dart_y}) - Score: {score}, Target: {current_target_number}, Valid: {is_valid}"
                )

                # Only update last valid sector number on valid hits
                if is_valid:
                    sector_index = dartboard.get_sector_index(dart_x, dart_y)
                    if sector_index >= 0:
                        if sector_index == 0:
                            last_valid_sector[current_player] = "BULL"
                        elif sector_index == 1:
                            last_valid_sector[current_player] = "BULL"
                        else:
                            main_sector = (sector_index - 2) // 4
                            if 0 <= main_sector < len(dartboard.SCORES):
                                last_valid_sector[current_player] = str(
                                    dartboard.SCORES[main_sector]
                                )

                    # Check if this is a bullseye hit (target = 0)
                    if current_target_number == 0:
                        # Player hit bullseye after sector 20 - they win!
                        game_completed = True
                        winner = current_player
                        # Play victory sound
                        play_sound(sounds, "victory", 0.8, settings_screen)
                        print(f"Player {current_player + 1} wins!")
                    else:
                        # Player hit a valid sector - move to next target
                        player_targets[current_player] += 1
                        player_scores[current_player] += 1

                        # Check if player just hit sector 20
                        if player_targets[current_player] > 20:
                            # Player hit sector 20 - now they need to hit bullseye
                            player_targets[current_player] = 0  # Set target to bullseye
                            # Play hit sound and high score sound for milestone
                            play_sound(sounds, "hit", 0.5, settings_screen)
                            play_sound(sounds, "hightscore", 0.6, settings_screen)
                            print(
                                f"Player {current_player + 1} hit sector 20! Now need bullseye to win."
                            )
                        else:
                            # Player hit correct target, but turn continues until 3 darts
                            # Play hit sound
                            play_sound(sounds, "hit", 0.5, settings_screen)

                            # Play high score sound for milestones
                            if player_targets[current_player] in [10, 15]:
                                play_sound(sounds, "hightscore", 0.6, settings_screen)
                            pass

                    # Trigger success animations
                    dartboard.trigger_retro_effect(dart_x, dart_y)
                    dartboard.trigger_rotary_once((0, 255, 0))  # Green for success

                else:
                    # Wrong target or miss - trigger different effects
                    if hit_type == "miss":
                        # Out of bounds - trigger shake
                        dartboard.trigger_shake()
                        # Play miss sound
                        play_sound(sounds, "miss", 0.4, settings_screen)
                    else:
                        # Wrong target - trigger X animation and red effect
                        dartboard.trigger_x_animation(dart_x, dart_y)
                        dartboard.trigger_retro_effect(dart_x, dart_y)
                        dartboard.trigger_rotary_once(
                            (255, 0, 0)
                        )  # Red for wrong target
                        # Play miss sound for wrong target
                        play_sound(sounds, "miss", 0.4, settings_screen)

                # Check if turn is complete (3 darts thrown)
                if darts_thrown >= max_darts_per_turn:
                    turn_completed = True
                    waiting_for_next_turn = True
                    print(
                        f"Player {current_player + 1} turn complete. Press A to switch to next player."
                    )

        # Update dartboard effects
        dartboard.update_retro_effect()
        dartboard.update_shake()
        dartboard.update_x_animation()

        # Clear the screen
        screen.fill(BLACK)

        if game_state == GAME_STATE_TITLE:
            # Draw title screen
            title_screen.draw(screen)
        elif game_state == GAME_STATE_SETTINGS:
            # Draw settings screen
            settings_screen.draw(screen)
        elif game_state == GAME_STATE_PLAYING:
            # Draw the dartboard on the main area (128x128)
            board_surface = dartboard.surface
            shake_offset = dartboard.get_shake_offset()

            # Apply shake offset to the board position
            board_x = shake_offset[0]
            board_y = shake_offset[1]

            # Blit the dartboard to the main area
            screen.blit(board_surface, (board_x, board_y))

            # Draw visual effects
            dartboard.draw_retro_effect(screen, (board_x, board_y))
            dartboard.draw_rotary_once(screen, (board_x, board_y))
            dartboard.draw_x_animation(screen, (board_x, board_y))

            # Draw turn switch highlight if turn is complete
            if darts_thrown >= max_darts_per_turn and not game_completed:
                next_player = (current_player + 1) % num_players
                # Use different colors for each player (similar to Cricket)
                highlight_color = (255, 0, 0) if next_player == 0 else (0, 128, 255)
                dartboard.draw_rotary_highlight(
                    screen, highlight_color, (board_x, board_y)
                )

                # Draw "Press A to Continue" message on main screen (like Cricket)
                try:
                    font = pygame.font.Font("board/PICO-8.ttf", 6)
                except:
                    font = pygame.font.Font(None, 6)

                continue_text = "Press A to Continue"
                text_surface = font.render(
                    continue_text, False, (255, 255, 0)
                )  # Yellow text
                text_rect = text_surface.get_rect(center=(64, 64))

                # Draw semi-transparent overlay
                overlay = pygame.Surface((128, 128))
                overlay.set_alpha(80)  # Less transparent than other overlays
                overlay.fill((0, 0, 0))
                screen.blit(overlay, (0, 0))

                # Draw continue text
                screen.blit(text_surface, text_rect)

            # Draw winner message if game is completed
            if game_completed:
                try:
                    winner_font = pygame.font.Font("board/PICO-8.ttf", 8)
                except:
                    winner_font = pygame.font.Font(None, 8)

                winner_text = f"P{winner+1} WINS!"
                winner_surface = winner_font.render(
                    winner_text, False, (255, 255, 0)
                )  # Yellow text
                winner_rect = winner_surface.get_rect(center=(64, 50))

                # Add "Press A to Continue" message below winner
                continue_text = "Press A to Continue"
                continue_surface = winner_font.render(
                    continue_text, False, (200, 200, 200)
                )  # Gray text
                continue_rect = continue_surface.get_rect(center=(64, 70))

                # Draw semi-transparent overlay
                overlay = pygame.Surface((128, 128))
                overlay.set_alpha(120)  # More transparent than turn switch
                overlay.fill((0, 0, 0))
                screen.blit(overlay, (0, 0))

                # Draw winner text
                screen.blit(winner_surface, winner_rect)
                # Draw continue text
                screen.blit(continue_surface, continue_rect)

            # Draw secondary screen (32x32) at bottom left for game info
            _draw_game_secondary_screen(
                screen,
                num_players,
                current_player,
                player_targets,
                player_scores,
                game_completed,
                winner,
                darts_thrown,
                max_darts_per_turn,
                waiting_for_next_turn,
                current_time,
                game_mode,
            )

        # Update the display
        pygame.display.flip()
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
        )

        # Control frame rate
        clock.tick(60)

    # Quit pygame
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
