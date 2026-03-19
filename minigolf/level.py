"""Level management for course data and coordinate conversions."""

import json
import config


class Level:
    """Manages level data, course grid, and coordinate conversions."""
    
    def __init__(self, path, special_tiles):
        """Initialize level from JSON file.
        
        Args:
            path: Path to level JSON file
            special_tiles: Set of special (blocking) tile keys
        """
        self.special_tiles = special_tiles
        self.start_cell = (0, 0)
        self.end_cell = (0, 0)
        self.hole_cell = (0, 0)
        self.course_grid = [["e" for _ in range(config.GRID_SIZE)] for _ in range(config.GRID_SIZE)]
        
        self.load_from_file(path)
    
    def load_from_file(self, path):
        """Load level data from JSON file.
        
        Args:
            path: Path to level JSON file
        """
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if isinstance(data, dict):
                # Start position
                s = data.get("start")
                if (
                    isinstance(s, list)
                    and len(s) == 2
                    and all(isinstance(v, int) for v in s)
                ):
                    self.start_cell = (
                        max(0, min(config.GRID_SIZE - 1, s[0])),
                        max(0, min(config.GRID_SIZE - 1, s[1])),
                    )
                
                # End position
                e = data.get("end")
                if (
                    isinstance(e, list)
                    and len(e) == 2
                    and all(isinstance(v, int) for v in e)
                ):
                    self.end_cell = (
                        max(0, min(config.GRID_SIZE - 1, e[0])),
                        max(0, min(config.GRID_SIZE - 1, e[1])),
                    )
                else:
                    self.end_cell = self.start_cell
                
                # Hole position
                h = data.get("hole")
                if (
                    isinstance(h, list)
                    and len(h) == 2
                    and all(isinstance(v, int) for v in h)
                ):
                    self.hole_cell = (
                        max(0, min(config.GRID_SIZE - 1, h[0])),
                        max(0, min(config.GRID_SIZE - 1, h[1])),
                    )
                else:
                    self.hole_cell = self.end_cell
                
                # Course grid
                course = data.get("course")
                if isinstance(course, list) and all(isinstance(r, list) for r in course):
                    tmp = []
                    for r in course[:config.GRID_SIZE]:
                        row = (r + ["e"] * config.GRID_SIZE)[:config.GRID_SIZE]
                        tmp.append(row)
                    while len(tmp) < config.GRID_SIZE:
                        tmp.append(["e"] * config.GRID_SIZE)
                    self.course_grid = tmp
        except Exception:
            pass
    
    def pixel_to_cell(self, x, y):
        """Convert pixel coordinates to grid cell coordinates.
        
        Args:
            x: X pixel coordinate
            y: Y pixel coordinate
            
        Returns:
            tuple: (row, col) grid coordinates
        """
        c = max(0, min(config.GRID_SIZE - 1, int((x + 1) / config.TILE_SIZE)))
        r = max(0, min(config.GRID_SIZE - 1, int((y + 1) / config.TILE_SIZE)))
        return r, c
    
    def cell_to_pixel_center(self, row, col):
        """Convert grid cell coordinates to pixel center coordinates.
        
        Args:
            row: Grid row
            col: Grid column
            
        Returns:
            tuple: (x, y) pixel coordinates of cell center
        """
        x = -1 + col * config.TILE_SIZE + config.TILE_SIZE // 2
        y = -1 + row * config.TILE_SIZE + config.TILE_SIZE // 2
        return x, y
    
    def find_closest_grass_tile_center(self, x, y):
        """Find the center pixel coordinates of the closest non-blocking tile.
        
        Args:
            x: Current x pixel coordinate
            y: Current y pixel coordinate
            
        Returns:
            list: [x, y] pixel coordinates of closest safe tile center
        """
        min_dist = float("inf")
        closest_center = [x, y]  # Default to current position if no safe tile found
        
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                tile_key = self.course_grid[row][col]
                # Check for non-blocking tiles: 'e', 'gl', 'gd' (not in SPECIAL_TILES)
                if tile_key not in self.special_tiles:
                    # Calculate center of this tile
                    center_x, center_y = self.cell_to_pixel_center(row, col)
                    # Calculate distance
                    dist = ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5
                    if dist < min_dist:
                        min_dist = dist
                        closest_center = [center_x, center_y]
        
        return closest_center
    
    def is_ball_in_putting_area(self, ball_x, ball_y):
        """Check if the ball is within a 3x3 tile area centered on the end cell.
        
        Args:
            ball_x: Ball x position in pixels
            ball_y: Ball y position in pixels
            
        Returns:
            bool: True if ball is in the putting area, False otherwise
        """
        # Convert ball position to grid cell
        ball_r, ball_c = self.pixel_to_cell(ball_x, ball_y)
        
        # Get end cell position
        end_r, end_c = self.end_cell
        
        # Check if ball is within 3x3 area (1 tile radius from center)
        row_diff = abs(ball_r - end_r)
        col_diff = abs(ball_c - end_c)
        
        return row_diff <= 1 and col_diff <= 1
    
    def get_putting_area_bounds(self):
        """Get the top-left pixel coordinate of the 3x3 putting area.
        
        The putting area is centered on end_cell, so the top-left cell is at
        (end_r - 1, end_c - 1) in grid coordinates.
        
        Returns:
            tuple: (top_left_x, top_left_y) pixel coordinates
        """
        end_r, end_c = self.end_cell
        # Top-left cell is (end_r - 1, end_c - 1)
        # Convert to pixel coordinates
        top_left_x = -1 + (end_c - 1) * config.TILE_SIZE
        top_left_y = -1 + (end_r - 1) * config.TILE_SIZE
        return top_left_x, top_left_y
    
    def map_to_putting_coordinates(self, ball_x, ball_y):
        """Map ball position from 30x30 putting area to 128x128 putting state.
        
        Args:
            ball_x: Ball x position in pixels (normal state coordinates)
            ball_y: Ball y position in pixels (normal state coordinates)
            
        Returns:
            tuple: (mapped_x, mapped_y) in putting state coordinates (0-128)
        """
        # Get putting area top-left pixel coordinates
        putting_top_left_x, putting_top_left_y = self.get_putting_area_bounds()
        
        # Calculate relative position within 30x30 putting area
        relative_x = ball_x - putting_top_left_x
        relative_y = ball_y - putting_top_left_y
        
        # Map to 128x128 putting state: (relative / 30 * 128)
        mapped_x = (relative_x / config.PUTTING_AREA_SIZE) * config.PUTTING_STATE_SIZE
        mapped_y = (relative_y / config.PUTTING_AREA_SIZE) * config.PUTTING_STATE_SIZE
        
        return mapped_x, mapped_y
    
    def get_tile_type(self, row, col):
        """Get tile type at given grid coordinates.
        
        Args:
            row: Grid row
            col: Grid column
            
        Returns:
            str: Tile type key
        """
        if 0 <= row < config.GRID_SIZE and 0 <= col < config.GRID_SIZE:
            return self.course_grid[row][col]
        return "e"
    
    def generate_putting_grid(self):
        """Generate a grid for putting state: all 'gl' except hole which is 'e'.
        
        Returns:
            list: 2D array representing the putting grid
        """
        putting_grid = [["gl" for _ in range(config.GRID_SIZE)] for _ in range(config.GRID_SIZE)]
        hole_r, hole_c = self.hole_cell
        putting_grid[hole_r][hole_c] = "e"
        return putting_grid
    
    def is_ball_in_hole(self, ball_x, ball_y):
        """Check if the ball is within the expanded hole hitbox.
        
        The hitbox is expanded by 2 pixels to the left and right of the hole cell.
        
        Args:
            ball_x: Ball x position in pixels
            ball_y: Ball y position in pixels
            
        Returns:
            bool: True if ball is within the expanded hole hitbox
        """
        hole_r, hole_c = self.hole_cell
        hole_x = -1 + hole_c * config.TILE_SIZE
        hole_y = -1 + hole_r * config.TILE_SIZE
        
        # Expanded hitbox: 2px left and right
        left = hole_x - 2
        right = hole_x + config.TILE_SIZE + 2
        top = hole_y
        bottom = hole_y + config.TILE_SIZE
        
        return left <= ball_x <= right and top <= ball_y <= bottom

