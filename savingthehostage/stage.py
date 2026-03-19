import os
import json
from typing import List, Tuple, NamedTuple, Dict, Any
import pygame

from settings import ASSETS_DIR


class SpawnPoint(NamedTuple):
    """Represents a spawn point with x, y coordinates and optional line constraints."""

    x: int
    y: int
    # Line-based spawning
    is_line: bool = False
    line_length: int = 0
    line_angle: float = (
        0.0  # Angle in degrees (0 = horizontal right, 90 = vertical down)
    )


class Stage:
    """Manages stage data including background, enemy spawn points, and hostage spawn points."""

    def __init__(
        self,
        stage_id: int,
        background_path: str,
        enemy_spawn_points: List[SpawnPoint],
        hostage_spawn_points: List[SpawnPoint],
        enemy_speed: float = 0.5,
        enemy_limit: int = 20,
        wait_time: int = 60,
        enemy_size: float = 1.0,
        show_hostage: bool = True,
        scroll_speed: float = 0.1,
        spawn_interval: int = 120,
    ):
        self.stage_id = stage_id
        self.background_path = background_path
        self.enemy_spawn_points = enemy_spawn_points
        self.hostage_spawn_points = hostage_spawn_points
        self.enemy_speed = enemy_speed
        self.enemy_limit = enemy_limit
        self.wait_time = wait_time
        self.enemy_size = enemy_size
        self.show_hostage = show_hostage
        self.spawn_interval = spawn_interval
        self._background_surface = None
        self._original_background = None
        self._scaled_background = None
        self._is_scrolling = False
        self._scroll_speed = scroll_speed  # pixels per frame
        self._scroll_position = (
            0.0  # Will be set to start from left when scrolling begins
        )
        self._scaled_width = 0
        self._scaled_height = 0

    @property
    def background(self) -> pygame.Surface:
        """Load and return the background surface, caching it for performance."""
        if self._background_surface is None:
            # Load the original image
            original_image = pygame.image.load(self.background_path).convert()
            self._original_background = original_image

            # Check if we need to crop and scale
            if original_image.get_width() != 128 or original_image.get_height() != 128:
                # Check if image is non-square (wider than tall) for scrolling
                if original_image.get_width() > original_image.get_height():
                    self._is_scrolling = True
                    # Calculate scaling to fit 128x128 display area while maintaining aspect ratio
                    orig_width, orig_height = original_image.get_size()
                    scale_x = 128.0 / orig_width
                    scale_y = 128.0 / orig_height
                    scale = max(
                        scale_x, scale_y
                    )  # Use the larger scale to fill the display area

                    # Calculate scaled dimensions
                    self._scaled_width = int(orig_width * scale)
                    self._scaled_height = int(orig_height * scale)

                    # Create the scaled background (cached for performance)
                    self._scaled_background = pygame.transform.scale(
                        original_image, (self._scaled_width, self._scaled_height)
                    )

                    # Initialize scroll position to start from the left (showing the leftmost part first)
                    max_scroll = max(0, self._scaled_width - 128)
                    self._scroll_position = 0.0

                    # For scrolling backgrounds, we'll handle rendering in the game loop
                    # For now, return a 128x128 surface that will be updated
                    self._background_surface = pygame.Surface((128, 128))
                    self._background_surface.fill(
                        (0, 0, 0)
                    )  # Black background as fallback
                else:
                    self._background_surface = self._crop_and_scale_to_128x128(
                        original_image
                    )
            else:
                self._background_surface = original_image

        return self._background_surface

    def _crop_and_scale_to_128x128(self, image: pygame.Surface) -> pygame.Surface:
        """Crop the center part of a large image and scale it down to 128x128."""
        # Get original dimensions
        orig_width, orig_height = image.get_size()

        # Calculate the center crop area
        # We want a square crop from the center
        crop_size = min(orig_width, orig_height)
        crop_x = (orig_width - crop_size) // 2
        crop_y = (orig_height - crop_size) // 2

        # Crop the center square
        cropped = image.subsurface(pygame.Rect(crop_x, crop_y, crop_size, crop_size))

        # Scale down to 128x128
        scaled = pygame.transform.scale(cropped, (128, 128))

        return scaled

    def update_scrolling_background(self) -> None:
        """Update the scrolling background position and render the current view with proper scaling."""
        if not self._is_scrolling or self._scaled_background is None:
            return

        # Update scroll position (move from left to right by increasing position)
        self._scroll_position += self._scroll_speed

        # Calculate how much we can scroll in the scaled image
        max_scroll = max(0, self._scaled_width - 128)

        # Stop scrolling when we reach the rightmost part (don't loop back)
        if self._scroll_position >= max_scroll:
            self._scroll_position = max_scroll
            # Optional: Add debug output when scrolling stops
            # print(f"Scrolling stopped at rightmost position")

        # Calculate the source rectangle for the current view in the scaled image
        source_x = int(self._scroll_position)
        source_rect = pygame.Rect(source_x, 0, 128, min(128, self._scaled_height))

        # Crop the current view from the cached scaled image
        current_view = self._scaled_background.subsurface(source_rect)

        # Update the background surface
        self._background_surface.blit(current_view, (0, 0))

    def get_random_enemy_spawn(self) -> Tuple[int, int]:
        """Get a random enemy spawn point."""
        import random

        spawn = random.choice(self.enemy_spawn_points)
        if spawn.is_line:
            return self._get_random_point_on_line(spawn)
        else:
            return (spawn.x, spawn.y)

    def get_random_hostage_spawn(self) -> Tuple[int, int]:
        """Get a random hostage spawn point."""
        import random

        spawn = random.choice(self.hostage_spawn_points)
        if spawn.is_line:
            return self._get_random_point_on_line(spawn)
        else:
            return (spawn.x, spawn.y)

    def _get_random_point_on_line(self, spawn_point: SpawnPoint) -> Tuple[int, int]:
        """Get a random point along a line defined by spawn point."""
        import math
        import random

        # Convert angle from degrees to radians
        angle_rad = math.radians(spawn_point.line_angle)

        # Calculate the end point of the line
        end_x = spawn_point.x + int(spawn_point.line_length * math.cos(angle_rad))
        end_y = spawn_point.y + int(spawn_point.line_length * math.sin(angle_rad))

        # Get a random position along the line (0.0 to 1.0)
        t = random.random()

        # Interpolate between start and end points
        x = int(spawn_point.x + t * (end_x - spawn_point.x))
        y = int(spawn_point.y + t * (end_y - spawn_point.y))

        return (x, y)

    def get_all_enemy_spawns(self) -> List[Tuple[int, int]]:
        """Get all possible enemy spawn points."""
        return [(spawn.x, spawn.y) for spawn in self.enemy_spawn_points]

    def get_spawn_candidates(self, num_candidates: int = 20) -> List[Tuple[int, int]]:
        """Get multiple spawn point candidates for better distribution."""
        import random

        candidates = []

        # First, try to get candidates from all spawn points evenly
        spawn_points = self.enemy_spawn_points.copy()
        random.shuffle(spawn_points)

        # Distribute candidates across all spawn points
        for i in range(num_candidates):
            spawn = spawn_points[i % len(spawn_points)]
            if spawn.is_line:
                x, y = self._get_random_point_on_line(spawn)
            else:
                x, y = spawn.x, spawn.y
            candidates.append((x, y))

        # Add some random variation
        for _ in range(num_candidates // 4):  # Add 25% more random candidates
            spawn = random.choice(self.enemy_spawn_points)
            if spawn.is_line:
                x, y = self._get_random_point_on_line(spawn)
            else:
                x, y = spawn.x, spawn.y
            candidates.append((x, y))

        return candidates


class StageManager:
    """Manages multiple stages and provides stage switching functionality."""

    def __init__(self):
        self.stages: List[Stage] = []
        self.current_stage_index = 0
        self._load_stages()

    def _load_stages(self) -> None:
        """Load all available stages by scanning stage folders."""
        stage_dir = os.path.join(os.path.dirname(__file__), "stage")

        if not os.path.exists(stage_dir):
            print(f"Stage directory not found: {stage_dir}")
            print("Falling back to default stage configuration...")
            self._load_default_stages()
            return

        # Get all stage folders and sort them by name
        stage_folders = []
        for folder_name in os.listdir(stage_dir):
            folder_path = os.path.join(stage_dir, folder_name)
            if os.path.isdir(folder_path):
                stage_folders.append(folder_name)

        # Sort folders to maintain order (00-tutorial, 01-urban-escape, etc.)
        stage_folders.sort()

        for stage_index, folder_name in enumerate(stage_folders):
            stage_path = os.path.join(stage_dir, folder_name)
            config_path = os.path.join(stage_path, "config.json")
            background_path = os.path.join(stage_path, "background.png")

            try:
                # Load stage configuration
                with open(config_path, "r") as f:
                    stage_data = json.load(f)

                # Convert spawn points from config to SpawnPoint objects
                enemy_spawn_points = [
                    SpawnPoint(
                        x=sp["x"],
                        y=sp["y"],
                        is_line=sp.get("is_line", False),
                        line_length=sp.get("line_length", 0),
                        line_angle=sp.get("line_angle", 0.0),
                    )
                    for sp in stage_data["enemy_spawn_points"]
                ]

                hostage_spawn_points = [
                    SpawnPoint(
                        x=sp["x"],
                        y=sp["y"],
                        is_line=sp.get("is_line", False),
                        line_length=sp.get("line_length", 0),
                        line_angle=sp.get("line_angle", 0.0),
                    )
                    for sp in stage_data["hostage_spawn_points"]
                ]

                stage = Stage(
                    stage_id=stage_index,  # Use index as stage_id for ordering
                    background_path=background_path,
                    enemy_spawn_points=enemy_spawn_points,
                    hostage_spawn_points=hostage_spawn_points,
                    enemy_speed=stage_data["enemy_speed"],
                    enemy_limit=stage_data.get("enemy_limit", 20),
                    wait_time=stage_data.get("wait_time", 60),
                    enemy_size=stage_data.get("enemy_size", 1.0),
                    show_hostage=stage_data.get("show_hostage", True),
                    scroll_speed=stage_data.get("scroll_speed", 0.1),
                    spawn_interval=stage_data.get("spawn_interval", 120),
                )
                self.stages.append(stage)
                print(
                    f"Loaded stage {stage_index}: {stage_data.get('name', folder_name)}"
                )

            except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
                print(f"Error loading stage {folder_name}: {e}")
                continue

        if not self.stages:
            print("No valid stages found, falling back to default configuration...")
            self._load_default_stages()

    def _load_default_stages(self) -> None:
        """Load default stages as fallback if config file fails."""
        # Stage 0 - Default fallback
        stage0 = Stage(
            stage_id=0,
            background_path=os.path.join(ASSETS_DIR, "stage", "0.png"),
            enemy_spawn_points=[
                SpawnPoint(x=25, y=8),
                SpawnPoint(x=40, y=70),
            ],
            hostage_spawn_points=[
                SpawnPoint(x=80, y=18),
            ],
            enemy_speed=0.05,
            wait_time=60,
            enemy_size=1.0,
            show_hostage=True,
            scroll_speed=0.1,
            spawn_interval=120,
        )
        self.stages.append(stage0)

        # Add stages 1-13 with default configuration
        for stage_id in range(1, 14):
            enemy_speed = 0.05 + (stage_id * 0.017)  # Adjusted for 30 FPS
            wait_time = max(
                30, 60 - (stage_id * 3)
            )  # Decreasing wait time for higher stages
            stage = Stage(
                stage_id=stage_id,
                background_path=os.path.join(ASSETS_DIR, "stage", f"{stage_id}.png"),
                enemy_spawn_points=[
                    SpawnPoint(x=25, y=8),
                    SpawnPoint(x=40, y=70),
                ],
                hostage_spawn_points=[
                    SpawnPoint(x=80, y=18),
                ],
                enemy_speed=enemy_speed,
                wait_time=wait_time,
                enemy_size=1.0,
                show_hostage=True,
                scroll_speed=0.1,
                spawn_interval=120,
            )
            self.stages.append(stage)

    def get_current_stage(self) -> Stage:
        """Get the currently active stage."""
        return self.stages[self.current_stage_index]

    def switch_stage(self, stage_id: int) -> bool:
        """Switch to a specific stage by ID. Returns True if successful."""
        for i, stage in enumerate(self.stages):
            if stage.stage_id == stage_id:
                self.current_stage_index = i
                return True
        return False

    def add_stage(self, stage: Stage) -> None:
        """Add a new stage to the manager."""
        self.stages.append(stage)

    def get_stage_count(self) -> int:
        """Get the total number of available stages."""
        return len(self.stages)

    def next_stage(self) -> bool:
        """Switch to the next stage. Returns True if successful."""
        if self.current_stage_index < len(self.stages) - 1:
            self.current_stage_index += 1
            return True
        return False

    def previous_stage(self) -> bool:
        """Switch to the previous stage. Returns True if successful."""
        if self.current_stage_index > 0:
            self.current_stage_index -= 1
            return True
        return False
