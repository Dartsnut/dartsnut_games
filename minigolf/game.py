"""Main game controller that orchestrates all components."""

import os
import pygame
import numpy as np
from pydartsnut import Dartsnut

import config
from asset_manager import AssetManager
from sound_manager import SoundManager
from level import Level
from ball import Ball
from animation_manager import AnimationManager
from game_state import GameState, GameStateManager
from renderer import Renderer


class Game:
    """Main game controller that orchestrates all components."""

    def __init__(self, base_dir, level_path):
        """Initialize the game.

        Args:
            base_dir: Base directory of the game
            level_path: Path to level JSON file
        """
        # Store base directory
        self.base_dir = base_dir

        # Initialize pygame
        pygame.init()

        # Initialize Dartsnut engine
        self.engine = Dartsnut()

        # Create screen
        self.screen = pygame.display.set_mode(
            (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        )
        pygame.display.set_caption("Minigolf")

        # Create clock
        self.clock = pygame.time.Clock()

        # Initialize components
        self.asset_manager = AssetManager(base_dir)
        self.sound_manager = SoundManager(self.asset_manager)

        # Get special tiles
        special_tiles = self.asset_manager.get_special_tiles()

        # Load level
        self.level = Level(level_path, special_tiles)

        # Initialize animation manager
        self.animation_manager = AnimationManager(self.asset_manager, self.level)

        # Initialize ball
        start_r, start_c = self.level.start_cell
        start_pos = [
            start_c * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
            start_r * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
        ]
        self.ball = Ball(start_pos)

        # Initialize state manager
        opening_frames = self.asset_manager.animation_frames.get("opening", [])
        initial_state = GameState.OPENING if opening_frames else GameState.NORMAL
        self.state_manager = GameStateManager(initial_state)
        
        # Initialize renderer
        self.renderer = Renderer(self.asset_manager, self.level, self.animation_manager)

        # Game state
        self.total_strokes = 0
        self.stage_number = 1
        self.opening_complete_time_ms = 0  # Track when opening animation completed
        self.hole_scores = {}  # Track strokes per hole: {hole_number: strokes}

        # Course selection state
        self.available_courses = ["japan", "usa", "hell"]
        self.selected_course_index = 0

        # Extract course name from level path (e.g., "courses/japan/1.json" -> "japan")
        self.current_course = None
        try:
            path_parts = os.path.normpath(level_path).split(os.sep)
            if "courses" in path_parts:
                courses_index = path_parts.index("courses")
                if courses_index + 1 < len(path_parts):
                    self.current_course = path_parts[courses_index + 1]
        except (ValueError, IndexError):
            pass

        # Try to extract stage number from level path
        try:
            self.stage_number = int(os.path.splitext(os.path.basename(level_path))[0])
        except ValueError:
            pass

        # Initialize game
        self.reset()

    def reset(self):
        """Reset game state to initial values."""
        # Reset ball
        start_r, start_c = self.level.start_cell
        start_pos = [
            start_c * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
            start_r * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
        ]
        self.ball.reset(start_pos)

        # Reset animations
        self.animation_manager.reset()

        # Reset state
        opening_frames = self.asset_manager.animation_frames.get("opening", [])
        initial_state = GameState.OPENING if opening_frames else GameState.NORMAL
        self.state_manager.transition_to(initial_state)

        # Reset game stats
        self.total_strokes = 0
        self.opening_complete_time_ms = 0
        self.selected_course_index = 0
        self.hole_scores = {}

        # Reset input handler
        self.engine.reset_blocking_state()

        # Reset sound cooldowns
        self.sound_manager.clear_cooldowns()

        # Start animations
        current_time = pygame.time.get_ticks()
        if initial_state == GameState.OPENING:
            self.animation_manager.start_opening_animation(current_time)
        else:
            self.animation_manager.start_grid_animation(current_time)

        # Restart BGM
        self.sound_manager.stop_bgm()
        self.sound_manager.play_bgm(restart=True)

    def _handle_button_events(self, button_events):
        """Handle button press events.

        Args:
            button_events: Dictionary of button events
        """
        if self.state_manager.is_state(GameState.SELECT_COURSE):
            if button_events.get("btn_left"):
                self.selected_course_index = (self.selected_course_index - 1) % len(
                    self.available_courses
                )
            elif button_events.get("btn_right"):
                self.selected_course_index = (self.selected_course_index + 1) % len(
                    self.available_courses
                )
            elif button_events.get("btn_a"):
                course_name = self.available_courses[self.selected_course_index]
                self._load_course(course_name)
        elif button_events.get("btn_a"):
            if self.state_manager.is_state(GameState.WIN):
                self._load_next_hole()
            elif self.state_manager.is_state(GameState.SUMMARY):
                # Return to course selection after viewing summary
                self.state_manager.transition_to(GameState.SELECT_COURSE)
                # Reset hole scores for next course
                self.hole_scores = {}

    def _start_normal_gameplay(self):
        """Transition from opening to normal gameplay."""
        self.state_manager.transition_to(GameState.NORMAL)
        current_time = pygame.time.get_ticks()
        self.animation_manager.start_grid_animation(current_time)

    def _discover_holes(self, course_name):
        """Discover all holes in a course.

        Args:
            course_name: Name of the course (e.g., "japan", "usa")

        Returns:
            list: Sorted list of hole numbers (integers)
        """
        holes = []
        course_path = os.path.join(self.base_dir, "courses", course_name)
        if os.path.isdir(course_path):
            for item in os.listdir(course_path):
                if item.endswith(".json"):
                    try:
                        hole_num = int(item[:-5])  # Remove ".json" extension
                        holes.append(hole_num)
                    except ValueError:
                        pass
        return sorted(holes)

    def _load_hole(self, course_name, hole_number):
        """Load a specific hole and transition to gameplay.

        Args:
            course_name: Name of the course to load (e.g., "japan", "usa")
            hole_number: Hole number to load (e.g., 1, 2, 3)
        """
        # Store current course
        self.current_course = course_name

        # Load course-specific assets
        self.asset_manager.load_course_assets(course_name)

        # Construct level path
        courses_dir = os.path.join(self.base_dir, "courses", course_name)
        level_path = os.path.join(courses_dir, f"{hole_number}.json")

        # Get special tiles
        special_tiles = self.asset_manager.get_special_tiles()

        # Reload level
        self.level = Level(level_path, special_tiles)

        # Update animation manager with new level
        self.animation_manager.level = self.level

        # Update renderer with new level
        self.renderer.level = self.level

        # Reset ball position for new level
        start_r, start_c = self.level.start_cell
        start_pos = [
            start_c * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
            start_r * config.TILE_SIZE + config.TILE_SIZE // 2 - 1,
        ]
        self.ball.reset(start_pos)

        # Update stage number
        self.stage_number = hole_number

        # Reset game stats
        self.total_strokes = 0

        # Reset animations
        self.animation_manager.reset()

        # Transition to NORMAL state and start grid animation
        self.state_manager.transition_to(GameState.NORMAL)
        current_time = pygame.time.get_ticks()
        self.animation_manager.start_grid_animation(current_time)

        # Reset input handler
        self.engine.reset_blocking_state()

        # Reset sound cooldowns
        self.sound_manager.clear_cooldowns()

        # Restart BGM
        self.sound_manager.stop_bgm()
        self.sound_manager.play_bgm(restart=True)

    def _load_course(self, course_name):
        """Load a course and transition to gameplay.

        Args:
            course_name: Name of the course to load (e.g., "japan", "usa")
        """
        # Reset hole scores when starting a new course
        self.hole_scores = {}
        self._load_hole(course_name, 1)

    def _load_next_hole(self):
        """Load the next hole if available, otherwise check for course completion or reset the game."""
        if not self.current_course:
            # If no course is set, just reset
            self.reset()
            return

        # Discover all holes in the current course
        holes = self._discover_holes(self.current_course)

        if not holes:
            # No holes found, reset
            self.reset()
            return

        # Check if there's a next hole
        next_hole = self.stage_number + 1
        if next_hole in holes:
            # Load next hole
            self._load_hole(self.current_course, next_hole)
        else:
            # This is the final hole, check if all 9 holes are completed
            if len(self.hole_scores) == 9 and all(
                hole in self.hole_scores for hole in range(1, 10)
            ):
                # All 9 holes completed, transition to summary state
                self.state_manager.transition_to(GameState.SUMMARY)
            else:
                # Not all holes completed, reset the game
                self.reset()

    def _handle_dart_hit(self, dart_index, x, y):
        """Handle dart hit event.

        Args:
            dart_index: Index of dart that hit
            x: X coordinate of hit
            y: Y coordinate of hit
        """
        if self.ball.is_animating:
            return

        print(f"Dart {dart_index + 1} hit at {x}, {y}")
        if self.state_manager.is_state(GameState.PUTTING_AREA):
            self.sound_manager.play_putting_sound()
        else:
            self.sound_manager.play_sound_effect(self.sound_manager.hit_sound)
        self.total_strokes += 1

        current_time = pygame.time.get_ticks()

        # If ball is in sand, reduce distance by half (travel to midpoint)
        if self.ball.is_in_sand:
            midpoint_x = (self.ball.position[0] + x) / 2
            midpoint_y = (self.ball.position[1] + y) / 2
            target_pos = [int(midpoint_x), int(midpoint_y)]
        else:
            target_pos = [x, y]

        self.ball.start_animation(target_pos, current_time)

    def _update_ball_animation(self, current_time_ms):
        """Update ball movement animation and check collisions.

        Args:
            current_time_ms: Current time in milliseconds
        """
        if not self.ball.is_animating:
            return

        completed = self.ball.update_animation(current_time_ms)

        # Check for win condition during animation (putting state)
        if self.state_manager.is_state(GameState.PUTTING_AREA):
            if (
                self.level.is_ball_in_hole(self.ball.position[0], self.ball.position[1])
                and not self.ball.is_fading
            ):
                self.sound_manager.play_sound_effect(self.sound_manager.win_sound)
                self.ball.start_fade(current_time_ms)
                return
        else:
            # Check for special tile collision (normal state)
            r, c = self.level.pixel_to_cell(
                self.ball.position[0], self.ball.position[1]
            )
            tile_key = self.level.get_tile_type(r, c)
            if tile_key == "s":  # Sand tile - special handling
                # Only snap to center if ball is entering sand from a non-sand tile
                # Check if animation started from a sand tile
                start_r, start_c = self.level.pixel_to_cell(
                    self.ball.anim_start_pos[0], self.ball.anim_start_pos[1]
                )
                start_tile = self.level.get_tile_type(start_r, start_c)

                # If ball started in sand, allow it to continue moving
                if start_tile != "s":
                    # Ball is entering sand from non-sand - snap to center
                    sand_center_x, sand_center_y = self.level.cell_to_pixel_center(r, c)
                    self.ball.position = [int(sand_center_x), int(sand_center_y)]
                    self.ball.is_animating = False
                    self.ball.is_in_sand = True
                    return
                # Otherwise, continue animation (ball is moving within/through sand)
            elif tile_key in self.asset_manager.get_special_tiles():
                self.sound_manager.play_sound_effect(self.sound_manager.miss_sound)
                self.ball.is_animating = False
                if not self.ball.is_blinking:
                    target_pos = self.level.find_closest_grass_tile_center(
                        self.ball.position[0], self.ball.position[1]
                    )
                    self.ball.start_blink(target_pos, current_time_ms)
                return

        # Check if animation completed
        if completed:
            landing_r, landing_c = self.level.pixel_to_cell(
                self.ball.position[0], self.ball.position[1]
            )
            landing_tile = self.level.get_tile_type(landing_r, landing_c)
            landing_is_hole = self.level.is_ball_in_hole(
                self.ball.position[0], self.ball.position[1]
            )

            # Update sand state based on landing tile
            if landing_tile == "s":
                self.ball.is_in_sand = True
            else:
                self.ball.is_in_sand = False

            if (
                landing_tile not in self.asset_manager.get_special_tiles()
                and not landing_is_hole
            ):
                self.sound_manager.play_sound_effect(self.sound_manager.land_sound)

            # Check for win condition at end of animation (putting state)
            if self.state_manager.is_state(GameState.PUTTING_AREA):
                if (
                    self.level.is_ball_in_hole(
                        self.ball.position[0], self.ball.position[1]
                    )
                    and not self.ball.is_fading
                ):
                    self.sound_manager.play_sound_effect(self.sound_manager.win_sound)
                    self.ball.start_fade(current_time_ms)

            # Check if ball entered putting area (normal state)
            elif self.state_manager.is_state(
                GameState.NORMAL
            ) and self.level.is_ball_in_putting_area(
                self.ball.position[0], self.ball.position[1]
            ):
                # Map ball position to putting coordinates
                mapped_x, mapped_y = self.level.map_to_putting_coordinates(
                    self.ball.position[0], self.ball.position[1]
                )
                self.ball.position = [int(mapped_x), int(mapped_y)]
                self.state_manager.transition_to(GameState.PUTTING_AREA)

                # Check if ball directly landed on hole
                if (
                    self.level.is_ball_in_hole(
                        self.ball.position[0], self.ball.position[1]
                    )
                    and not self.ball.is_fading
                ):
                    self.sound_manager.play_sound_effect(self.sound_manager.win_sound)
                    self.ball.start_fade(current_time_ms)

                # Initialize zoom animation
                zoom_source = self.animation_manager.capture_putting_area_surface()
                flag_start, flag_end = self._calculate_flag_positions()
                self.animation_manager.start_zoom_animation(
                    zoom_source, flag_start, flag_end, current_time_ms
                )
                self.animation_manager.putting_animation_complete = True
                self.animation_manager.putting_cached_surface = None

    def _calculate_flag_positions(self):
        """Calculate flag positions for zoom transition.

        Returns:
            tuple: (flag_start_pos, flag_end_pos) as [x, y] lists
        """
        flag_start = [0, 0]
        flag_end = [0, 0]

        flag_img = self.asset_manager.get_image("flag")
        if flag_img:
            er, ec = self.level.end_cell
            etx = -1 + ec * config.TILE_SIZE
            ety = -1 + er * config.TILE_SIZE
            fw, fh = flag_img.get_size()
            flag_start[0] = etx + (config.TILE_SIZE - fw) // 2
            flag_start[1] = ety + (config.TILE_SIZE - fh) // 2

        putting_flag_img = self.asset_manager.get_image("putting_flag")
        if putting_flag_img:
            hole_r, hole_c = self.level.hole_cell
            hole_x = -1 + hole_c * config.TILE_SIZE
            hole_y = -1 + hole_r * config.TILE_SIZE
            hole_bottom_center_x = hole_x + config.TILE_SIZE / 2
            hole_bottom_center_y = hole_y + config.TILE_SIZE
            flag_rect = putting_flag_img.get_rect()
            flag_rect.midbottom = (
                int(round(hole_bottom_center_x)) - 1,
                int(round(hole_bottom_center_y)),
            )
            flag_end[0] = flag_rect.left
            flag_end[1] = flag_rect.top

        return (flag_start, flag_end)

    def _update_blink_animation(self, current_time_ms):
        """Update blink animation.

        Args:
            current_time_ms: Current time in milliseconds
        """
        if not self.ball.is_blinking:
            return

        completed = self.ball.update_blink(current_time_ms)

        if completed:
            # Check if ball entered putting area after blink
            if self.state_manager.is_state(
                GameState.NORMAL
            ) and self.level.is_ball_in_putting_area(
                self.ball.position[0], self.ball.position[1]
            ):
                mapped_x, mapped_y = self.level.map_to_putting_coordinates(
                    self.ball.position[0], self.ball.position[1]
                )
                self.ball.position = [int(mapped_x), int(mapped_y)]
                self.state_manager.transition_to(GameState.PUTTING_AREA)

                # Check if ball directly landed on hole
                if (
                    self.level.is_ball_in_hole(
                        self.ball.position[0], self.ball.position[1]
                    )
                    and not self.ball.is_fading
                ):
                    self.sound_manager.play_sound_effect(self.sound_manager.win_sound)
                    self.ball.start_fade(current_time_ms)

                # Initialize zoom animation
                zoom_source = self.animation_manager.capture_putting_area_surface()
                flag_start, flag_end = self._calculate_flag_positions()
                self.animation_manager.start_zoom_animation(
                    zoom_source, flag_start, flag_end, current_time_ms
                )
                self.animation_manager.putting_animation_complete = True
                self.animation_manager.putting_cached_surface = None

    def _update_fade_animation(self, current_time_ms):
        """Update fade animation.

        Args:
            current_time_ms: Current time in milliseconds
        """
        if not self.ball.is_fading:
            return

        completed = self.ball.update_fade(current_time_ms)

        if completed:
            # Save stroke count for current hole when hole is completed
            self.hole_scores[self.stage_number] = self.total_strokes
            hole_delta = self.total_strokes - config.HOLE_PAR
            self.state_manager.transition_to(GameState.WIN)
            self.sound_manager.play_win_score_sound(hole_delta)
            self.animation_manager.start_win_animation(current_time_ms)

    def update(self, current_time_ms):
        """Update game logic.

        Args:
            current_time_ms: Current time in milliseconds
        """
        # Handle opening to select course transition
        if self.state_manager.is_state(GameState.OPENING):
            if self.animation_manager.opening_animation_complete:
                if self.opening_complete_time_ms == 0:
                    self.opening_complete_time_ms = current_time_ms
                elif (
                    current_time_ms - self.opening_complete_time_ms >= 1000
                ):  # 1 second delay
                    self.state_manager.transition_to(GameState.SELECT_COURSE)

        if not self.state_manager.is_in_gameplay():
            return

        # Update ball animations
        self._update_ball_animation(current_time_ms)
        self._update_blink_animation(current_time_ms)
        self._update_fade_animation(current_time_ms)

    def render(self, current_time_ms):
        """Render game frame.

        Args:
            current_time_ms: Current time in milliseconds
        """
        if self.state_manager.is_state(GameState.OPENING):
            self.renderer.render_opening(self.screen, current_time_ms)
        elif self.state_manager.is_state(GameState.SELECT_COURSE):
            course_name = self.available_courses[self.selected_course_index]
            self.renderer.render_select_course(
                self.screen, current_time_ms, course_name
            )
        elif self.state_manager.is_state(GameState.WIN):
            self.renderer.render_win(
                self.screen,
                current_time_ms,
                self.stage_number,
                self.total_strokes,
                self.hole_scores,
                self.stage_number,
            )
        elif self.state_manager.is_state(GameState.SUMMARY):
            self.renderer.render_summary(
                self.screen,
                current_time_ms,
                self.current_course,
                self.hole_scores,
            )
        else:
            self.renderer.render_course(
                self.state_manager.current_state, current_time_ms
            )
            self.renderer.render_ball(
                self.ball, self.state_manager.current_state, current_time_ms
            )
            self.renderer.render_gameplay(
                self.screen,
                self.hole_scores,
                self.stage_number,
                self.state_manager.current_state,
            )

    def run(self):
        """Run the main game loop."""
        running = True

        while running:
            # Handle pygame events
            for event in pygame.event.get([pygame.QUIT]):
                if event.type == pygame.QUIT:
                    running = False

            # Process button inputs
            button_events = self.engine.get_button_events()
            self._handle_button_events(button_events)

            # Process dart hits
            if self.state_manager.is_in_gameplay():
                dart_hits = self.engine.get_dart_hits()
                for dart_index, x, y in dart_hits:
                    self._handle_dart_hit(dart_index, x, y)

            # Update game logic
            current_time = pygame.time.get_ticks()
            self.update(current_time)

            # Render
            self.render(current_time)

            # Update display
            pygame.display.flip()
            self.engine.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
            )
            self.clock.tick(config.FPS)

        # Cleanup
        self.sound_manager.stop_bgm()
        if self.sound_manager.audio_available:
            pygame.mixer.stop()
        pygame.quit()
