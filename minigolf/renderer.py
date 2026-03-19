"""Renderer for all game rendering operations."""

import pygame
import config
from game_state import GameState


class Renderer:
    """Handles all rendering operations for the game."""

    def __init__(self, asset_manager, level, animation_manager):
        """Initialize the renderer.

        Args:
            asset_manager: AssetManager instance
            level: Level instance
            animation_manager: AnimationManager instance
        """
        self.asset_manager = asset_manager
        self.level = level
        self.animation_manager = animation_manager

        # Create surfaces
        self.main_surface = pygame.Surface(
            (config.MAIN_SURFACE_WIDTH, config.MAIN_SURFACE_HEIGHT), pygame.SRCALPHA
        )
        self.main_surface = self.main_surface.convert_alpha()
        self.main_surface.set_clip(
            (0, 0, config.MAIN_SURFACE_WIDTH, config.MAIN_SURFACE_HEIGHT)
        )

        self.ball_surface = pygame.Surface(
            (config.BALL_SURFACE_WIDTH, config.BALL_SURFACE_HEIGHT), pygame.SRCALPHA
        )
        self.ball_surface = self.ball_surface.convert_alpha()
        self.ball_surface.set_clip(
            (0, 0, config.BALL_SURFACE_WIDTH, config.BALL_SURFACE_HEIGHT)
        )

        self.secondary_surface = pygame.Surface(
            (config.SECONDARY_SURFACE_WIDTH, config.SECONDARY_SURFACE_HEIGHT),
            pygame.SRCALPHA,
        )
        self.secondary_surface = self.secondary_surface.convert_alpha()
        self.secondary_surface.set_clip(
            (0, 0, config.SECONDARY_SURFACE_WIDTH, config.SECONDARY_SURFACE_HEIGHT)
        )

    def render_course(self, game_state, current_time_ms):
        """Render the course grid on the main surface.

        Args:
            game_state: Current GameState
            current_time_ms: Current time in milliseconds
        """
        if game_state == GameState.PUTTING_AREA:
            # Check for zoom animation first
            if not self.animation_manager.zoom_animation_complete:
                zoom_surface = self.animation_manager.render_zoom_transition(
                    current_time_ms
                )
                if zoom_surface:
                    self.main_surface.fill((0, 0, 0))
                    self.main_surface.blit(zoom_surface, (0, 0))
                    if self.animation_manager.zoom_animation_complete:
                        self.animation_manager.putting_cached_surface = (
                            zoom_surface.copy()
                        )
                return

            # Zoom complete - render putting course normally
            if (
                self.animation_manager.putting_animation_complete
                and self.animation_manager.putting_cached_surface is not None
            ):
                self.main_surface.fill((0, 0, 0))
                self.main_surface.blit(
                    self.animation_manager.putting_cached_surface, (0, 0)
                )
                return

            # Animation in progress
            animated_surface = self.animation_manager.render_putting_animation(
                current_time_ms
            )
            if animated_surface:
                self.main_surface.fill((0, 0, 0))
                self.main_surface.blit(animated_surface, (0, 0))
                if self.animation_manager.putting_animation_complete:
                    self.animation_manager.putting_cached_surface = (
                        animated_surface.copy()
                    )
            return

        # Normal course rendering
        if (
            self.animation_manager.grid_animation_complete
            and self.animation_manager.cached_grid_surface is not None
        ):
            self.main_surface.fill((0, 0, 0))
            self.main_surface.blit(self.animation_manager.cached_grid_surface, (0, 0))
            return

        # Animation in progress
        animated_surface = self.animation_manager.render_grid_animation(current_time_ms)
        if animated_surface:
            self.main_surface.fill((0, 0, 0))
            self.main_surface.blit(animated_surface, (0, 0))
            if self.animation_manager.grid_animation_complete:
                self.animation_manager.cached_grid_surface = animated_surface.copy()

    def render_ball(self, ball, game_state, current_time_ms):
        """Render the ball on its own transparent layer.

        Args:
            ball: Ball instance
            game_state: Current GameState
            current_time_ms: Current time in milliseconds
        """
        # Clear ball layer
        self.ball_surface.fill((0, 0, 0, 0))

        if game_state == GameState.PUTTING_AREA:
            # During zoom animation, the flag is already in the zoom source surface
            # so we don't need to render it separately here
            if not self.animation_manager.zoom_animation_complete:
                return

            # Draw flag after zoom completes (always visible in putting area)
            putting_flag_img = self.asset_manager.get_image("putting_flag")
            if putting_flag_img:
                hole_r, hole_c = self.level.hole_cell
                hole_x = -1 + hole_c * config.TILE_SIZE
                hole_y = -1 + hole_r * config.TILE_SIZE
                hole_bottom_center_x = hole_x + config.TILE_SIZE
                hole_bottom_center_y = hole_y + config.TILE_SIZE
                flag_rect = putting_flag_img.get_rect()
                flag_rect.midbottom = (
                    int(round(hole_bottom_center_x)) - 1,
                    int(round(hole_bottom_center_y)),
                )
                self.ball_surface.blit(putting_flag_img, flag_rect.topleft)

            # Draw ball
            ball_img = self.asset_manager.get_image("ball")
            if ball_img:
                bw, bh = ball_img.get_size()
                bx = int(ball.position[0] - bw // 2)
                by = int(ball.position[1] - bh // 2)
                alpha = ball.get_fade_alpha(current_time_ms)
                ball_img.set_alpha(alpha)
                self.ball_surface.blit(ball_img, (bx, by))
            return

        # Normal state: only render after grid animation completes
        if not self.animation_manager.grid_animation_complete:
            return

        # Draw ball
        ball_img = self.asset_manager.get_image("ball")
        if ball_img and ball.should_show_ball(current_time_ms):
            bw, bh = ball_img.get_size()
            bx = int(ball.position[0] - bw // 2)
            by = int(ball.position[1] - bh // 2)
            alpha = ball.get_fade_alpha(current_time_ms)
            ball_img.set_alpha(alpha)
            self.ball_surface.blit(ball_img, (bx, by))

    def _render_planA_on_secondary(self, current_time_ms):
        """Helper method to render planA animation on secondary surface.

        Args:
            current_time_ms: Current time in milliseconds
        """
        self.secondary_surface.fill((0, 0, 0))
        self.animation_manager.update_planA_animation(current_time_ms)
        planA_frame = self.animation_manager.get_planA_frame()
        if planA_frame:
            # Scale frame to fit secondary surface if needed
            frame_width, frame_height = planA_frame.get_size()
            secondary_width = config.SECONDARY_SURFACE_WIDTH
            secondary_height = config.SECONDARY_SURFACE_HEIGHT

            # Scale to fit while maintaining aspect ratio
            scale_x = secondary_width / frame_width
            scale_y = secondary_height / frame_height
            scale = min(scale_x, scale_y)

            scaled_width = int(frame_width * scale)
            scaled_height = int(frame_height * scale)

            if scale != 1.0:
                scaled_frame = pygame.transform.scale(
                    planA_frame, (scaled_width, scaled_height)
                )
            else:
                scaled_frame = planA_frame

            # Center the frame on secondary surface
            x_offset = (secondary_width - scaled_width) // 2
            y_offset = (secondary_height - scaled_height) // 2
            self.secondary_surface.blit(scaled_frame, (x_offset, y_offset))

    def render_opening(self, screen, current_time_ms):
        """Render opening animation state.

        Args:
            screen: Pygame screen surface
            current_time_ms: Current time in milliseconds
        """
        screen.fill((0, 0, 0))
        self.main_surface.fill((0, 0, 0))
        self.ball_surface.fill((0, 0, 0, 0))
        self.secondary_surface.fill((0, 0, 0))

        opening_frames = self.asset_manager.animation_frames.get("opening", [])
        if not opening_frames:
            return

        self.animation_manager.update_opening_animation(current_time_ms)
        current_frame = self.animation_manager.get_opening_frame()
        if current_frame:
            screen.blit(current_frame, (0, 0))

        # Render planA animation on secondary surface
        self._render_planA_on_secondary(current_time_ms)
        screen.blit(self.secondary_surface, (0, 128))

    def render_win(
        self,
        screen,
        current_time_ms,
        stage_number,
        total_strokes,
        hole_scores=None,
        current_hole=1,
    ):
        """Render win state.

        Args:
            screen: Pygame screen surface
            current_time_ms: Current time in milliseconds
            stage_number: Current stage number
            total_strokes: Total strokes taken
            hole_scores: Dictionary mapping hole number to strokes
            current_hole: Current hole number being played
        """
        screen.fill((0, 0, 0))
        self.main_surface.fill((0, 0, 0))
        self.ball_surface.fill((0, 0, 0, 0))

        # Render scoreboard on secondary surface
        if hole_scores is None:
            hole_scores = {}
        self.render_scoreboard(hole_scores, current_hole)

        self.animation_manager.update_win_animation(current_time_ms)
        current_frame = self.animation_manager.get_win_frame()
        if current_frame:
            screen.blit(current_frame, (0, 0))

        # Draw win text
        win_font = self.asset_manager.fonts.get("win_text")
        if (
            self.animation_manager.win_animation_complete
            and self.animation_manager.win_text_start_ms > 0
            and win_font is not None
        ):
            alpha, y_offset = self.animation_manager.get_win_text_alpha(current_time_ms)
            if alpha > 0:
                # Calculate total score relative to par
                hole_delta = 0
                if hole_scores and current_hole in hole_scores:
                    hole_delta = hole_scores[current_hole] - config.HOLE_PAR

                # Format score: negative numbers like "-2", zero as "p", positive as "+1"
                if hole_delta < 0:
                    score_text = str(hole_delta)
                elif hole_delta == 0:
                    score_text = "p"
                else:
                    score_text = f"+{hole_delta}"

                line_texts = [f"Hole {stage_number}", score_text]
                spacing = 4
                rendered_lines = []
                for text_line in line_texts:
                    surface = win_font.render(text_line, False, (255, 255, 255))
                    surface = surface.convert_alpha()
                    surface.set_alpha(alpha)
                    rendered_lines.append(surface)
                total_height = sum(
                    surface.get_height() for surface in rendered_lines
                ) + spacing * (len(rendered_lines) - 1)
                current_y = (config.SCREEN_HEIGHT - total_height) // 2 + y_offset + 10
                for idx, surface in enumerate(rendered_lines):
                    rect = surface.get_rect()
                    rect.centerx = config.SCREEN_WIDTH // 2
                    rect.y = current_y
                    screen.blit(surface, rect.topleft)
                    current_y += surface.get_height()
                    if idx < len(rendered_lines) - 1:
                        current_y += spacing

        # Blit secondary surface (scoreboard) to screen
        screen.blit(self.secondary_surface, (0, 128))

    def render_select_course(self, screen, current_time_ms, course_name):
        """Render select course state.

        Args:
            screen: Pygame screen surface
            current_time_ms: Current time in milliseconds
            course_name: Name of the currently selected course
        """
        screen.fill((0, 0, 0))
        self.main_surface.fill((0, 0, 0))
        self.ball_surface.fill((0, 0, 0, 0))
        self.secondary_surface.fill((0, 0, 0))

        # Update and render select animation background
        self.animation_manager.update_select_animation(current_time_ms)
        current_frame = self.animation_manager.get_select_frame()
        if current_frame:
            screen.blit(current_frame, (0, 0))

        # Render course name label centered on screen
        course_font = self.asset_manager.fonts.get("win_text")
        if course_font is None:
            course_font = pygame.font.SysFont("Arial", 16)

        # Display course name as-is (lowercase assets)
        display_name = course_name
        text_surface = course_font.render(display_name, False, (255, 255, 255))
        text_surface = text_surface.convert_alpha()

        # Center the text on screen (128x160, center at 64, 80)
        rect = text_surface.get_rect()
        rect.centerx = config.SCREEN_WIDTH // 2
        rect.centery = config.SCREEN_HEIGHT // 2

        # Add shadow for better visibility
        shadow_offset = 1
        shadow_color = (0, 0, 0)
        shadow_surface = course_font.render(display_name, False, shadow_color)
        shadow_surface = shadow_surface.convert_alpha()
        shadow_rect = shadow_surface.get_rect(center=rect.center)
        shadow_rect.x += shadow_offset
        shadow_rect.y += shadow_offset
        screen.blit(shadow_surface, shadow_rect.topleft)
        screen.blit(text_surface, rect.topleft)

        # Render planA animation on secondary surface
        self._render_planA_on_secondary(current_time_ms)
        screen.blit(self.secondary_surface, (0, 128))

    def render_summary(self, screen, current_time_ms, course_name, hole_scores):
        """Render summary state showing course completion.

        Args:
            screen: Pygame screen surface
            current_time_ms: Current time in milliseconds
            course_name: Name of the completed course (e.g., "japan", "usa")
            hole_scores: Dictionary mapping hole number to strokes {hole_number: strokes}
        """
        screen.fill((0, 0, 0))
        self.main_surface.fill((0, 0, 0))
        self.ball_surface.fill((0, 0, 0, 0))
        self.secondary_surface.fill((0, 0, 0))

        # Render planA animation on secondary surface
        self._render_planA_on_secondary(current_time_ms)

        # Load and display summary background image
        summary_key = f"summary_{course_name}"
        summary_img = self.asset_manager.get_image(summary_key)
        if summary_img:
            # Scale image to fill screen if needed, or blit as-is
            screen.blit(summary_img, (0, 0))

        # Get font for scores (increased size by 4: from 5 to 9)
        # Load font with size 9 (original scoreboard_scores font is 5, increase by 4 = 9)
        font_path = self.asset_manager.font_path
        scoreboard_scores_font = self.asset_manager.load_font(font_path, 8)
        if not scoreboard_scores_font:
            scoreboard_scores_font = pygame.font.SysFont("Arial", 8)

        num_holes = 9

        # Calculate right alignment position
        right_margin = 4  # Margin from right edge
        max_text_width = 0

        # First pass: calculate maximum text width for alignment
        for hole_num in range(1, num_holes + 1):
            if hole_num in hole_scores:
                strokes = hole_scores[hole_num]
                score = strokes - config.HOLE_PAR
                if score < 0:
                    text = str(score)
                elif score == 0:
                    text = "p"
                else:
                    text = f"+{score}"
            else:
                text = ""

            if text:
                text_surface = scoreboard_scores_font.render(
                    text, False, (255, 255, 255)
                )
                max_text_width = max(max_text_width, text_surface.get_width())

        # Second pass: render scores aligned to the right
        # Moved left by 10px, moved down by 5px
        line_height = 9  # Vertical spacing between scores (increased by 1)
        start_y = (
            23  # Starting Y position for scores column (moved down by 5px: 20 + 5)
        )
        right_x = (
            config.SCREEN_WIDTH - right_margin - max_text_width - 5
        )  # Moved left by 10px

        for hole_num in range(1, num_holes + 1):
            if hole_num in hole_scores:
                strokes = hole_scores[hole_num]
                score = strokes - config.HOLE_PAR
                if score < 0:
                    text = str(score)
                elif score == 0:
                    text = "p"
                else:
                    text = f"+{score}"
            else:
                text = ""

            if text:
                text_surface = scoreboard_scores_font.render(
                    text, False, (255, 255, 255)
                )
                text_surface = text_surface.convert_alpha()
                y_pos = start_y + (hole_num - 1) * line_height
                screen.blit(text_surface, (right_x, y_pos))

        # Blit secondary surface (planA animation) to screen
        screen.blit(self.secondary_surface, (0, 128))

    def render_scoreboard(self, hole_scores, current_hole):
        """Render scoreboard on secondary surface.

        Args:
            hole_scores: Dictionary mapping hole number to strokes {hole_number: strokes}
            current_hole: Current hole number being played
        """
        self.secondary_surface.fill((0, 0, 0))

        # Render board.png as background
        board_img = self.asset_manager.get_image("board")
        if board_img:
            self.secondary_surface.blit(board_img, (0, 0))

        scoreboard_font = self.asset_manager.fonts.get("scoreboard")
        scoreboard_scores_font = self.asset_manager.fonts.get("scoreboard_scores")
        if not scoreboard_font or not scoreboard_scores_font:
            return

        num_holes = 9
        surface_width = config.SECONDARY_SURFACE_WIDTH
        surface_height = config.SECONDARY_SURFACE_HEIGHT

        # Determine visible hole window (up to 4 holes, always includes current hole)
        window_size = min(4, num_holes)
        max_start = num_holes - window_size + 1
        start_hole = current_hole - window_size + 1
        start_hole = max(1, min(start_hole, max_start))
        end_hole = start_hole + window_size - 1
        visible_holes = list(range(start_hole, end_hole + 1))

        # Calculate spacing for visible holes within available width
        margin = 4
        available_width = surface_width - (margin * 2)
        hole_spacing = available_width // len(visible_holes)
        table_offset = 0  # Shift entire table right by 2px

        # Row 1: Hole numbers
        row1_y = 10  # Moved down by 2px more (from 7)
        for idx, hole_num in enumerate(visible_holes):
            text = str(hole_num)
            text_surface = scoreboard_font.render(text, False, (255, 255, 255))
            text_rect = text_surface.get_rect()
            x = (
                margin
                + table_offset
                + idx * hole_spacing
                + (hole_spacing - text_rect.width) // 2
            )
            self.secondary_surface.blit(text_surface, (x, row1_y))

        # Row 2: Scores relative to par
        row2_y = 17  # Moved down by 2px (from 14)
        for idx, hole_num in enumerate(visible_holes):
            if hole_num in hole_scores:
                strokes = hole_scores[hole_num]
                score = strokes - config.HOLE_PAR
                if score < 0:
                    text = str(score)  # Negative numbers like "-2", "-1"
                elif score == 0:
                    text = "p"
                else:
                    text = f"+{score}"  # Positive numbers like "+1", "+2"
            else:
                # Unplayed hole - show blank
                text = ""

            if text:
                text_surface = scoreboard_scores_font.render(
                    text, False, (255, 255, 255)
                )
                text_rect = text_surface.get_rect()
                x = (
                    margin
                    + table_offset
                    + idx * hole_spacing
                    + (hole_spacing - text_rect.width) // 2
                )
                self.secondary_surface.blit(text_surface, (x, row2_y))

        # Display hole number at (30, 2) - moved down by 1px
        hole_text = str(current_hole)
        hole_surface = scoreboard_scores_font.render(hole_text, False, (115, 115, 115))
        self.secondary_surface.blit(hole_surface, (30, 2))

        # Display constant "4" (par) at (58, 2) - moved down by 1px
        par_text = str(config.HOLE_PAR)
        par_surface = scoreboard_scores_font.render(par_text, False, (115, 115, 115))
        self.secondary_surface.blit(par_surface, (58, 2))

        # Display total score at right-aligned position (25) - moved down by 1px
        total_score = sum(hole_scores.values()) if hole_scores else 0
        total_text = str(total_score)
        total_surface = scoreboard_scores_font.render(
            total_text, False, (115, 115, 115)
        )
        # Right-align: position from right edge with 1px margin
        total_x = config.SECONDARY_SURFACE_WIDTH - total_surface.get_width() - 2
        self.secondary_surface.blit(total_surface, (total_x, 25))

    def render_gameplay(
        self, screen, hole_scores=None, current_hole=1, game_state=None
    ):
        """Render gameplay state (normal or putting_area).

        Args:
            screen: Pygame screen surface
            hole_scores: Dictionary mapping hole number to strokes
            current_hole: Current hole number being played
            game_state: Current GameState
        """
        screen.fill((0, 0, 0))
        screen.blit(self.main_surface, (0, 0))
        screen.blit(self.ball_surface, (0, 0))

        # Render scoreboard on secondary surface
        if hole_scores is None:
            hole_scores = {}
        self.render_scoreboard(hole_scores, current_hole)

        screen.blit(self.secondary_surface, (0, 128))
