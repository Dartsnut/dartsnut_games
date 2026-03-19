"""Course editor entry point for creating and editing minigolf courses."""

import os
import json
import pygame
import config
from asset_manager import AssetManager
from level import Level


class Dropdown:
    """Simple dropdown UI component."""

    def __init__(self, x, y, width, height, options, font):
        """Initialize dropdown.

        Args:
            x: X position
            y: Y position
            width: Width of dropdown
            height: Height of dropdown
            options: List of option strings
            font: Pygame font object
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.options = options
        self.selected_index = 0 if options else -1
        self.font = font
        self.is_open = False
        self.option_height = height

    def get_selected(self):
        """Get currently selected option."""
        if self.selected_index >= 0 and self.selected_index < len(self.options):
            return self.options[self.selected_index]
        return None

    def set_options(self, options):
        """Update dropdown options."""
        self.options = options
        if self.selected_index >= len(options):
            self.selected_index = len(options) - 1 if options else -1
        if self.selected_index < 0 and options:
            self.selected_index = 0

    def is_point_in_dropdown(self, pos):
        """Check if point is within dropdown area (including open options).

        Args:
            pos: Mouse position (x, y)

        Returns:
            bool: True if point is in dropdown area
        """
        if self.rect.collidepoint(pos):
            return True

        if self.is_open:
            # Calculate total height of all options
            total_height = len(self.options) * self.option_height
            # Start from top of dropdown minus total height (grow upward)
            option_y = self.rect.top - total_height
            for option in self.options:
                option_rect = pygame.Rect(
                    self.rect.x, option_y, self.rect.width, self.option_height
                )
                if option_rect.collidepoint(pos):
                    return True
                option_y += self.option_height

        return False

    def handle_click(self, pos):
        """Handle mouse click on dropdown.

        Args:
            pos: Mouse position (x, y)

        Returns:
            bool: True if selection changed
        """
        if not self.is_point_in_dropdown(pos):
            self.is_open = False
            return False

        if self.is_open:
            # Click on dropdown - check if clicking an option
            # Calculate total height of all options
            total_height = len(self.options) * self.option_height
            # Start from top of dropdown minus total height (grow upward)
            option_y = self.rect.top - total_height
            for i, option in enumerate(self.options):
                option_rect = pygame.Rect(
                    self.rect.x, option_y, self.rect.width, self.option_height
                )
                if option_rect.collidepoint(pos):
                    if i != self.selected_index:
                        self.selected_index = i
                        self.is_open = False
                        return True
                    self.is_open = False
                    return False
                option_y += self.option_height
        else:
            # Open dropdown
            self.is_open = True
            return False

        return False

    def render(self, screen):
        """Render dropdown on screen.

        Args:
            screen: Pygame screen surface
        """
        # Draw main dropdown box
        pygame.draw.rect(screen, (100, 100, 100), self.rect)
        pygame.draw.rect(screen, (255, 255, 255), self.rect, 2)

        # Draw selected text
        if self.selected_index >= 0 and self.selected_index < len(self.options):
            selected_text = self.options[self.selected_index]
            text_surface = self.font.render(selected_text, True, (255, 255, 255))
            text_rect = text_surface.get_rect()
            text_rect.center = self.rect.center
            screen.blit(text_surface, text_rect)

        # Draw dropdown arrow
        arrow_size = 8
        arrow_x = self.rect.right - arrow_size - 5
        arrow_y = self.rect.centery
        points = [
            (arrow_x, arrow_y - arrow_size // 2),
            (arrow_x + arrow_size, arrow_y - arrow_size // 2),
            (arrow_x + arrow_size // 2, arrow_y + arrow_size // 2),
        ]
        pygame.draw.polygon(screen, (255, 255, 255), points)

        # Draw options if open
        if self.is_open and self.options:
            # Calculate total height of all options
            total_height = len(self.options) * self.option_height
            # Start from top of dropdown minus total height (grow upward)
            option_y = self.rect.top - total_height
            for i, option in enumerate(self.options):
                option_rect = pygame.Rect(
                    self.rect.x, option_y, self.rect.width, self.option_height
                )
                if i == self.selected_index:
                    pygame.draw.rect(screen, (150, 150, 200), option_rect)
                else:
                    pygame.draw.rect(screen, (80, 80, 80), option_rect)
                pygame.draw.rect(screen, (255, 255, 255), option_rect, 1)

                text_surface = self.font.render(option, True, (255, 255, 255))
                text_rect = text_surface.get_rect()
                text_rect.center = option_rect.center
                screen.blit(text_surface, text_rect)

                option_y += self.option_height


class CourseEditor:
    """Main course editor application."""

    def __init__(self, base_dir):
        """Initialize the course editor.

        Args:
            base_dir: Base directory of the game
        """
        self.base_dir = base_dir
        self.courses_dir = os.path.join(base_dir, "courses")

        # Initialize pygame
        pygame.init()

        # Create screen
        self.screen = pygame.display.set_mode((512, 600))
        pygame.display.set_caption("Course Editor")

        # Create clock
        self.clock = pygame.time.Clock()

        # Initialize asset manager
        self.asset_manager = AssetManager(base_dir)

        # Get special tiles
        special_tiles = self.asset_manager.get_special_tiles()

        # Discover courses and holes
        self.courses = self._discover_courses()
        self.selected_course = self.courses[0] if self.courses else None
        self.holes = (
            self._discover_holes(self.selected_course) if self.selected_course else []
        )
        self.selected_hole = self.holes[0] if self.holes else None

        # Load current level
        self.level = None
        if self.selected_course and self.selected_hole:
            self._load_level()

        # Create course surface (128x128, will be scaled to 512x512)
        self.course_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        self.course_surface = self.course_surface.convert_alpha()

        # Create font (use system font)
        self.font = pygame.font.SysFont("Arial", 16)

        # Create UI elements
        ui_y = 512
        ui_height = 20
        ui_spacing = 10
        ui_margin = 10

        # Course dropdown
        course_x = ui_margin
        course_width = 150
        self.course_dropdown = Dropdown(
            course_x,
            ui_y + ui_spacing,
            course_width,
            ui_height,
            self.courses,
            self.font,
        )
        if self.courses:
            self.course_dropdown.selected_index = 0

        # Hole dropdown
        hole_x = course_x + course_width + ui_spacing
        hole_width = 100
        self.hole_dropdown = Dropdown(
            hole_x, ui_y + ui_spacing, hole_width, ui_height, self.holes, self.font
        )
        if self.holes:
            self.hole_dropdown.selected_index = 0

        # Create new hole button
        button_x = hole_x + hole_width + ui_spacing
        button_width = 150
        self.create_button_rect = pygame.Rect(
            button_x, ui_y + ui_spacing, button_width, ui_height
        )

        # Edit mode state
        self.edit_mode = None  # None, 'set_start', 'set_end', or 'set_tile'
        self.selected_tile_type = None  # Tile type when in 'set_tile' mode

        # View mode: 'normal' or 'putting'
        self.view_mode = "normal"

        # Tile type mapping for keys 1-9
        self.tile_key_map = {
            pygame.K_1: "e",  # empty
            pygame.K_2: "s",  # sand
            pygame.K_3: "gl",  # grass light
            pygame.K_4: "gd",  # grass dark
            pygame.K_5: "wl",  # water left
            pygame.K_6: "wm",  # water middle
            pygame.K_7: "wr",  # water right
            pygame.K_8: "wt",  # water top
            pygame.K_9: "wtl",  # water top left
            pygame.K_0: "wtr",  # water top right
        }

        # Running state
        self.running = True

    def _discover_courses(self):
        """Discover available courses from courses directory.

        Returns:
            list: List of course names
        """
        courses = []
        if os.path.isdir(self.courses_dir):
            for item in os.listdir(self.courses_dir):
                course_path = os.path.join(self.courses_dir, item)
                if os.path.isdir(course_path):
                    courses.append(item)
        return sorted(courses)

    def _discover_holes(self, course_name):
        """Discover available holes for a course.

        Args:
            course_name: Name of the course

        Returns:
            list: List of hole numbers as strings
        """
        holes = []
        if course_name:
            course_path = os.path.join(self.courses_dir, course_name)
            if os.path.isdir(course_path):
                for item in os.listdir(course_path):
                    if item.endswith(".json"):
                        try:
                            hole_num = int(item[:-5])  # Remove .json extension
                            holes.append(str(hole_num))
                        except ValueError:
                            pass
        return sorted(holes, key=lambda x: int(x))

    def _load_level(self):
        """Load the currently selected level."""
        if not self.selected_course or not self.selected_hole:
            self.level = None
            return

        # Load course-specific assets if course is selected
        if self.selected_course:
            self.asset_manager.load_course_assets(self.selected_course)

        level_path = os.path.join(
            self.courses_dir, self.selected_course, f"{self.selected_hole}.json"
        )

        special_tiles = self.asset_manager.get_special_tiles()
        self.level = Level(level_path, special_tiles)

    def _get_level_path(self):
        """Get the path to the current level JSON file.

        Returns:
            str: Path to level JSON file, or None if no level selected
        """
        if not self.selected_course or not self.selected_hole:
            return None
        return os.path.join(
            self.courses_dir, self.selected_course, f"{self.selected_hole}.json"
        )

    def _save_level(self):
        """Save the current level to JSON file."""
        if not self.level:
            return

        level_path = self._get_level_path()
        if not level_path:
            return

        # Create JSON data structure
        data = {
            "start": list(self.level.start_cell),
            "end": list(self.level.end_cell),
            "hole": list(self.level.hole_cell),
            "course": self.level.course_grid,
        }

        # Write to file
        with open(level_path, "w") as f:
            json.dump(data, f, indent=2)

    def _pixel_to_grid_cell(self, x, y):
        """Convert pixel coordinates on the 512x512 course area to grid cell coordinates.

        Args:
            x: X pixel coordinate (0-512)
            y: Y pixel coordinate (0-512)

        Returns:
            tuple: (row, col) grid coordinates, or None if outside grid
        """
        # Scale from 512x512 back to 128x128
        scaled_x = (x / 512.0) * 128.0
        scaled_y = (y / 512.0) * 128.0

        # Convert to grid cell using level's pixel_to_cell method
        if self.level:
            row, col = self.level.pixel_to_cell(scaled_x, scaled_y)
            if 0 <= row < config.GRID_SIZE and 0 <= col < config.GRID_SIZE:
                return row, col
        return None

    def _render_course(self):
        """Render the course on the course surface."""
        if not self.level:
            self.course_surface.fill((0, 0, 0))
            return

        # Clear surface
        self.course_surface.fill((0, 0, 0))

        # Render tiles
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                x = -1 + col * config.TILE_SIZE
                y = -1 + row * config.TILE_SIZE

                if self.view_mode == "putting":
                    # In putting mode, all tiles are "gl" except hole which is "e"
                    hole_r, hole_c = self.level.hole_cell
                    if row == hole_r and col == hole_c:
                        # Hole position - use checkerboard pattern
                        bg_key = "gl" if (row % 2) == (col % 2) else "gd"
                        bg_img = self.asset_manager.get_image(bg_key)
                        if bg_img:
                            self.course_surface.blit(bg_img, (x, y))
                    else:
                        # All other tiles are "gl" in putting mode
                        gl_img = self.asset_manager.get_image("gl")
                        if gl_img:
                            self.course_surface.blit(gl_img, (x, y))
                else:
                    # Normal mode - render actual course tiles
                    tile_type = self.level.course_grid[row][col]
                    if tile_type == "e":
                        # Empty tile - use checkerboard pattern
                        bg_key = "gl" if (row % 2) == (col % 2) else "gd"
                        bg_img = self.asset_manager.get_image(bg_key)
                        if bg_img:
                            self.course_surface.blit(bg_img, (x, y))
                    elif (
                        tile_type in self.asset_manager.images
                        and self.asset_manager.images[tile_type]
                    ):
                        # Render tile
                        self.course_surface.blit(
                            self.asset_manager.images[tile_type], (x, y)
                        )

        # Render flag at end cell (only in normal mode)
        if self.view_mode == "normal":
            flag_img = self.asset_manager.get_image("flag")
            if flag_img:
                er, ec = self.level.end_cell
                etx = -1 + ec * config.TILE_SIZE
                ety = -1 + er * config.TILE_SIZE
                fw, fh = flag_img.get_size()
                fx = etx + (config.TILE_SIZE - fw) // 2
                fy = ety + (config.TILE_SIZE - fh) // 2
                self.course_surface.blit(flag_img, (fx, fy))

        # Render putting flag at hole cell (only in putting mode)
        if self.view_mode == "putting":
            putting_flag_img = self.asset_manager.get_image("putting_flag")
            if putting_flag_img:
                hole_r, hole_c = self.level.hole_cell
                hole_x = -1 + hole_c * config.TILE_SIZE
                hole_y = -1 + hole_r * config.TILE_SIZE
                hole_bottom_center_x = hole_x + config.TILE_SIZE / 2
                hole_bottom_center_y = hole_y + config.TILE_SIZE
                flag_rect = putting_flag_img.get_rect()
                flag_rect.midbottom = (
                    int(round(hole_bottom_center_x)),
                    int(round(hole_bottom_center_y)),
                )
                self.course_surface.blit(putting_flag_img, flag_rect.topleft)

    def _create_new_hole(self):
        """Create a new hole with default values."""
        if not self.selected_course:
            return

        # Find next available hole number
        course_path = os.path.join(self.courses_dir, self.selected_course)
        existing_holes = []
        if os.path.isdir(course_path):
            for item in os.listdir(course_path):
                if item.endswith(".json"):
                    try:
                        hole_num = int(item[:-5])
                        existing_holes.append(hole_num)
                    except ValueError:
                        pass

        next_hole = 1
        if existing_holes:
            next_hole = max(existing_holes) + 1

        # Create default course data
        default_course = {
            "start": [0, 0],
            "end": [0, 0],
            "hole": [0, 0],
            "course": [
                ["e" for _ in range(config.GRID_SIZE)] for _ in range(config.GRID_SIZE)
            ],
        }

        # Write JSON file
        hole_path = os.path.join(course_path, f"{next_hole}.json")
        with open(hole_path, "w") as f:
            json.dump(default_course, f, indent=2)

        # Refresh holes and select new hole
        self.holes = self._discover_holes(self.selected_course)
        self.hole_dropdown.set_options(self.holes)
        self.selected_hole = str(next_hole)
        if self.selected_hole in self.holes:
            self.hole_dropdown.selected_index = self.holes.index(self.selected_hole)

        # Load the new level
        self._load_level()

    def _handle_events(self):
        """Handle pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                # Handle keyboard shortcuts
                if event.key == pygame.K_p:
                    # Toggle between normal and putting view mode
                    self.view_mode = (
                        "putting" if self.view_mode == "normal" else "normal"
                    )
                elif event.key == pygame.K_b:
                    # Set start mode
                    self.edit_mode = "set_start"
                    self.selected_tile_type = None
                elif event.key == pygame.K_e:
                    # Set end mode
                    self.edit_mode = "set_end"
                    self.selected_tile_type = None
                elif event.key == pygame.K_h:
                    # Set hole mode
                    self.edit_mode = "set_hole"
                    self.selected_tile_type = None
                elif event.key in self.tile_key_map:
                    # Set tile mode with selected tile type
                    self.edit_mode = "set_tile"
                    self.selected_tile_type = self.tile_key_map[event.key]
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    pos = event.pos

                    # Close other dropdown when interacting with one
                    course_in_dropdown = self.course_dropdown.is_point_in_dropdown(pos)
                    hole_in_dropdown = self.hole_dropdown.is_point_in_dropdown(pos)

                    # Handle dropdowns
                    course_changed = self.course_dropdown.handle_click(pos)
                    if course_changed:
                        self.hole_dropdown.is_open = False
                        self.selected_course = self.course_dropdown.get_selected()
                        # Load course-specific assets
                        if self.selected_course:
                            self.asset_manager.load_course_assets(self.selected_course)
                        self.holes = self._discover_holes(self.selected_course)
                        self.hole_dropdown.set_options(self.holes)
                        if self.holes:
                            self.hole_dropdown.selected_index = 0
                            self.selected_hole = self.holes[0]
                        else:
                            self.selected_hole = None
                        self._load_level()
                    elif not course_in_dropdown:
                        self.course_dropdown.is_open = False

                    hole_changed = self.hole_dropdown.handle_click(pos)
                    if hole_changed:
                        self.course_dropdown.is_open = False
                        self.selected_hole = self.hole_dropdown.get_selected()
                        self._load_level()
                    elif not hole_in_dropdown:
                        self.hole_dropdown.is_open = False

                    # Handle create button
                    if self.create_button_rect.collidepoint(pos):
                        self.course_dropdown.is_open = False
                        self.hole_dropdown.is_open = False
                        self._create_new_hole()
                    # Handle course grid clicks for editing
                    elif pos[1] < 512 and self.level:  # Click is in course area
                        grid_cell = self._pixel_to_grid_cell(pos[0], pos[1])
                        if grid_cell:
                            row, col = grid_cell

                            if self.edit_mode == "set_start":
                                self.level.start_cell = (row, col)
                                self._save_level()
                                self._load_level()  # Reload to ensure consistency
                                self.edit_mode = None
                            elif self.edit_mode == "set_end":
                                self.level.end_cell = (row, col)
                                self._save_level()
                                self._load_level()
                                self.edit_mode = None
                            elif self.edit_mode == "set_hole":
                                self.level.hole_cell = (row, col)
                                self._save_level()
                                self._load_level()
                                self.edit_mode = None
                            elif (
                                self.edit_mode == "set_tile" and self.selected_tile_type
                            ):
                                self.level.course_grid[row][
                                    col
                                ] = self.selected_tile_type
                                self._save_level()
                                self._load_level()
                                # Keep in tile mode so user can continue placing tiles

    def _render(self):
        """Render the editor."""
        # Clear screen
        self.screen.fill((50, 50, 50))

        # Render course (scaled 4x from 128x128 to 512x512)
        if self.level:
            self._render_course()
            scaled_course = pygame.transform.scale(self.course_surface, (512, 512))
            self.screen.blit(scaled_course, (0, 0))
        else:
            # No level loaded - show placeholder
            placeholder = pygame.Surface((512, 512))
            placeholder.fill((30, 30, 30))
            self.screen.blit(placeholder, (0, 0))

        # Render UI background
        ui_rect = pygame.Rect(0, 512, 512, 88)
        pygame.draw.rect(self.screen, (40, 40, 40), ui_rect)

        # Render labels
        label_y = 512 + 5
        course_label = self.font.render("Course:", True, (255, 255, 255))
        self.screen.blit(course_label, (10, label_y))

        hole_label = self.font.render("Hole:", True, (255, 255, 255))
        self.screen.blit(hole_label, (170, label_y))

        # Render view mode and edit mode status
        status_y = 512 + 30
        view_mode_text = self.font.render(
            f"View: {self.view_mode.upper()}", True, (150, 255, 150)
        )
        self.screen.blit(view_mode_text, (10, status_y))

        if self.edit_mode == "set_start":
            edit_text = self.font.render(
                "Mode: Set Start (click grid)", True, (255, 255, 0)
            )
            self.screen.blit(edit_text, (120, status_y))
        elif self.edit_mode == "set_end":
            edit_text = self.font.render(
                "Mode: Set End (click grid)", True, (255, 255, 0)
            )
            self.screen.blit(edit_text, (120, status_y))
        elif self.edit_mode == "set_hole":
            edit_text = self.font.render(
                "Mode: Set Hole (click grid)", True, (255, 255, 0)
            )
            self.screen.blit(edit_text, (120, status_y))
        elif self.edit_mode == "set_tile" and self.selected_tile_type:
            edit_text = self.font.render(
                f"Mode: Place {self.selected_tile_type} (click grid)",
                True,
                (255, 255, 0),
            )
            self.screen.blit(edit_text, (120, status_y))

        # Render tile key mappings
        key_y = 512 + 55
        key_text = self.font.render(
            "Keys: P=View, B=Start, E=End, H=Hole, 1-9=Tiles", True, (200, 200, 200)
        )
        self.screen.blit(key_text, (10, key_y))

        # Render dropdowns
        self.course_dropdown.render(self.screen)
        self.hole_dropdown.render(self.screen)

        # Render create button
        button_color = (
            (80, 120, 80)
            if self.create_button_rect.collidepoint(pygame.mouse.get_pos())
            else (60, 100, 60)
        )
        pygame.draw.rect(self.screen, button_color, self.create_button_rect)
        pygame.draw.rect(self.screen, (255, 255, 255), self.create_button_rect, 2)
        button_text = self.font.render("Create New Hole", True, (255, 255, 255))
        text_rect = button_text.get_rect()
        text_rect.center = self.create_button_rect.center
        self.screen.blit(button_text, text_rect)

    def run(self):
        """Run the editor main loop."""
        while self.running:
            self._handle_events()
            self._render()
            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()


def main():
    """Main entry point."""
    base_dir = os.path.dirname(__file__)
    editor = CourseEditor(base_dir)
    editor.run()


if __name__ == "__main__":
    main()
