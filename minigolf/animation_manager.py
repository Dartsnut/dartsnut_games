"""Animation manager for all game animations."""

import pygame
import config


class AnimationManager:
    """Manages all game animations including grid, putting, zoom, opening, and win."""
    
    def __init__(self, asset_manager, level):
        """Initialize the animation manager.
        
        Args:
            asset_manager: AssetManager instance
            level: Level instance
        """
        self.asset_manager = asset_manager
        self.level = level
        
        # Grid animation state
        self.grid_animation_complete = False
        self.grid_animation_start_ms = 0
        self.cached_grid_surface = None
        
        # Putting animation state
        self.putting_animation_complete = False
        self.putting_animation_start_ms = 0
        self.putting_cached_surface = None
        
        # Zoom animation state
        self.zoom_animation_start_ms = 0
        self.zoom_animation_complete = False
        self.zoom_source_surface = None
        self.flag_start_pos = [0, 0]
        self.flag_end_pos = [0, 0]
        
        # Opening animation state
        self.opening_animation_start_ms = 0
        self.opening_animation_complete = False
        self.opening_frame_index = 0
        self.opening_last_update_ms = 0
        
        # Win animation state
        self.win_animation_frame_index = 0
        self.win_animation_last_update_ms = 0
        self.win_animation_complete = False
        self.win_text_start_ms = 0
        
        # Select animation state
        self.select_animation_frame_index = 0
        self.select_animation_last_update_ms = 0
        
        # PlanA animation state (for summary screen)
        self.planA_animation_frame_index = 0
        self.planA_animation_last_update_ms = 0
    
    def reset(self):
        """Reset all animation states."""
        self.grid_animation_complete = False
        self.grid_animation_start_ms = 0
        self.cached_grid_surface = None
        
        self.putting_animation_complete = False
        self.putting_animation_start_ms = 0
        self.putting_cached_surface = None
        
        self.zoom_animation_start_ms = 0
        self.zoom_animation_complete = False
        self.zoom_source_surface = None
        self.flag_start_pos = [0, 0]
        self.flag_end_pos = [0, 0]
        
        self.opening_animation_start_ms = 0
        self.opening_animation_complete = False
        self.opening_frame_index = 0
        self.opening_last_update_ms = 0
        
        self.win_animation_frame_index = 0
        self.win_animation_last_update_ms = 0
        self.win_animation_complete = False
        self.win_text_start_ms = 0
        
        self.select_animation_frame_index = 0
        self.select_animation_last_update_ms = 0
        
        self.planA_animation_frame_index = 0
        self.planA_animation_last_update_ms = 0
    
    def start_grid_animation(self, current_time_ms):
        """Start grid animation.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        self.grid_animation_start_ms = current_time_ms
        self.grid_animation_complete = False
        self.cached_grid_surface = None
    
    def start_putting_animation(self, current_time_ms):
        """Start putting animation.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        self.putting_animation_start_ms = current_time_ms
        self.putting_animation_complete = False
        self.putting_cached_surface = None
    
    def start_zoom_animation(self, source_surface, flag_start, flag_end, current_time_ms):
        """Start zoom transition animation.
        
        Args:
            source_surface: Captured 3x3 putting area surface
            flag_start: [x, y] flag start position
            flag_end: [x, y] flag end position
            current_time_ms: Current time in milliseconds
        """
        self.zoom_source_surface = source_surface
        self.flag_start_pos = flag_start
        self.flag_end_pos = flag_end
        self.zoom_animation_start_ms = current_time_ms
        self.zoom_animation_complete = False
    
    def start_opening_animation(self, current_time_ms):
        """Start opening animation.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        self.opening_animation_start_ms = current_time_ms
        self.opening_animation_complete = False
        self.opening_frame_index = 0
        self.opening_last_update_ms = current_time_ms
    
    def start_win_animation(self, current_time_ms):
        """Start win animation.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        self.win_animation_frame_index = 0
        self.win_animation_last_update_ms = 0
        self.win_animation_complete = False
        self.win_text_start_ms = 0
    
    def render_grid_animation(self, current_time_ms):
        """Render course grid with sequential tile animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            pygame.Surface: Rendered grid surface
        """
        if self.grid_animation_complete and self.cached_grid_surface is not None:
            return self.cached_grid_surface
        
        if self.grid_animation_start_ms == 0:
            self.grid_animation_start_ms = current_time_ms
        
        grid_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        grid_surface = grid_surface.convert_alpha()
        grid_surface.fill((0, 0, 0))
        
        elapsed_ms = current_time_ms - self.grid_animation_start_ms
        tiles_appeared = int(elapsed_ms / config.TILE_DELAY_MS) + 1
        total_tiles = config.GRID_SIZE * config.GRID_SIZE
        
        tiles_rendered = 0
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                if tiles_rendered < tiles_appeared:
                    tile_type = self.level.course_grid[row][col]
                    x = -1 + col * config.TILE_SIZE
                    y = -1 + row * config.TILE_SIZE
                    
                    if tile_type == "e":
                        bg_key = "gl" if (row % 2) == (col % 2) else "gd"
                        bg_img = self.asset_manager.get_image(bg_key)
                        if bg_img:
                            grid_surface.blit(bg_img, (x, y))
                    elif tile_type in self.asset_manager.images and self.asset_manager.images[tile_type]:
                        grid_surface.blit(self.asset_manager.images[tile_type], (x, y))
                
                tiles_rendered += 1
        
        # Overlay scaled-down putting state view in 3x3 area at end_cell
        if tiles_appeared >= total_tiles:
            # Create full putting state surface (128x128)
            putting_surface = pygame.Surface((config.PUTTING_STATE_SIZE, config.PUTTING_STATE_SIZE), pygame.SRCALPHA)
            putting_surface = putting_surface.convert_alpha()
            putting_surface.fill((0, 0, 0))
            
            putting_grid = self.level.generate_putting_grid()
            
            for row in range(config.GRID_SIZE):
                for col in range(config.GRID_SIZE):
                    tile_type = putting_grid[row][col]
                    x = -1 + col * config.TILE_SIZE
                    y = -1 + row * config.TILE_SIZE
                    
                    if tile_type == "e":
                        # Hole position - use checkerboard pattern
                        bg_key = "gl" if (row % 2) == (col % 2) else "gd"
                        bg_img = self.asset_manager.get_image(bg_key)
                        if bg_img:
                            putting_surface.blit(bg_img, (x, y))
                    elif tile_type == "gl":
                        gl_img = self.asset_manager.get_image("gl")
                        if gl_img:
                            putting_surface.blit(gl_img, (x, y))
            
            # Scale down to 3x3 area size (30x30)
            scaled_putting = pygame.transform.scale(putting_surface, (config.PUTTING_AREA_SIZE, config.PUTTING_AREA_SIZE))
            
            # Get 3x3 area position (centered at end_cell)
            top_left_x, top_left_y = self.level.get_putting_area_bounds()
            
            # Overlay scaled putting view on grid surface
            grid_surface.blit(scaled_putting, (top_left_x, top_left_y))
            
            # Draw unscaled putting marker aligned to scaled hole position
            putting_marker_img = self.asset_manager.get_image("flag")
            if putting_marker_img:
                scale = config.PUTTING_AREA_SIZE / config.PUTTING_STATE_SIZE
                hole_r, hole_c = self.level.hole_cell
                hole_x = -1 + hole_c * config.TILE_SIZE
                hole_y = -1 + hole_r * config.TILE_SIZE
                hole_bottom_center_x = hole_x + config.TILE_SIZE
                hole_bottom_center_y = hole_y + config.TILE_SIZE
                scaled_midbottom = (
                    int(round(top_left_x + hole_bottom_center_x * scale)) + 2,
                    int(round(top_left_y + hole_bottom_center_y * scale)),
                )
                marker_rect = putting_marker_img.get_rect()
                marker_rect.midbottom = scaled_midbottom
                grid_surface.blit(putting_marker_img, marker_rect.topleft)
            
            self.grid_animation_complete = True
            self.cached_grid_surface = grid_surface.copy()
        
        return grid_surface
    
    def render_putting_animation(self, current_time_ms):
        """Render putting course grid with sequential tile animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            pygame.Surface: Rendered putting grid surface
        """
        if self.putting_animation_complete and self.putting_cached_surface is not None:
            return self.putting_cached_surface
        
        putting_grid = self.level.generate_putting_grid()
        grid_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
        grid_surface = grid_surface.convert_alpha()
        grid_surface.fill((0, 0, 0))
        
        if self.putting_animation_start_ms == 0:
            self.putting_animation_start_ms = current_time_ms
        
        elapsed_ms = current_time_ms - self.putting_animation_start_ms
        tiles_appeared = int(elapsed_ms / config.TILE_DELAY_MS) + 1
        total_tiles = config.GRID_SIZE * config.GRID_SIZE
        
        tiles_rendered = 0
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                if tiles_rendered < tiles_appeared:
                    tile_type = putting_grid[row][col]
                    x = -1 + col * config.TILE_SIZE
                    y = -1 + row * config.TILE_SIZE
                    
                    if tile_type == "e" or tile_type == "gl":
                        gl_img = self.asset_manager.get_image("gl")
                        if gl_img:
                            grid_surface.blit(gl_img, (x, y))
                
                tiles_rendered += 1
        
        if tiles_appeared >= total_tiles:
            self.putting_animation_complete = True
            self.putting_cached_surface = grid_surface.copy()
        
        return grid_surface
    
    def render_zoom_transition(self, current_time_ms):
        """Render zoom transition from 3x3 putting area to full screen.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            pygame.Surface or None: Rendered zoom surface or None if not active
        """
        if self.zoom_source_surface is None or self.zoom_animation_start_ms == 0:
            return None
        
        elapsed_ms = current_time_ms - self.zoom_animation_start_ms
        t = max(0.0, min(1.0, elapsed_ms / config.ZOOM_DURATION_MS))
        eased = 1.0 - (1.0 - t) ** 3
        
        scale_factor = 1.0 + (config.PUTTING_STATE_SIZE / config.PUTTING_AREA_SIZE - 1.0) * eased
        
        target_surface = pygame.Surface((config.PUTTING_STATE_SIZE, config.PUTTING_STATE_SIZE), pygame.SRCALPHA)
        target_surface = target_surface.convert_alpha()
        target_surface.fill((0, 0, 0))
        
        scaled_width = int(config.PUTTING_AREA_SIZE * scale_factor)
        scaled_height = int(config.PUTTING_AREA_SIZE * scale_factor)
        scaled_surface = pygame.transform.scale(self.zoom_source_surface, (scaled_width, scaled_height))
        
        offset_x = (config.PUTTING_STATE_SIZE - scaled_width) // 2
        offset_y = (config.PUTTING_STATE_SIZE - scaled_height) // 2
        target_surface.blit(scaled_surface, (offset_x, offset_y))
        
        if t >= 1.0:
            self.zoom_animation_complete = True
            putting_grid = self.level.generate_putting_grid()
            for row in range(config.GRID_SIZE):
                for col in range(config.GRID_SIZE):
                    tile_type = putting_grid[row][col]
                    x = -1 + col * config.TILE_SIZE
                    y = -1 + row * config.TILE_SIZE
                    if tile_type == "e" or tile_type == "gl":
                        gl_img = self.asset_manager.get_image("gl")
                        if gl_img:
                            target_surface.blit(gl_img, (x, y))
        
        return target_surface
    
    def update_opening_animation(self, current_time_ms):
        """Update opening animation frame index.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        if self.opening_animation_start_ms == 0:
            self.opening_animation_start_ms = current_time_ms
        if self.opening_last_update_ms == 0:
            self.opening_last_update_ms = current_time_ms
        
        opening_frames = self.asset_manager.animation_frames.get("opening", [])
        if not opening_frames:
            self.opening_animation_complete = True
            return
        
        elapsed = current_time_ms - self.opening_last_update_ms
        
        if elapsed >= config.OPENING_FRAME_DURATION_MS and not self.opening_animation_complete:
            frames_advance = elapsed // config.OPENING_FRAME_DURATION_MS
            if frames_advance > 0:
                self.opening_frame_index = min(
                    len(opening_frames) - 1, self.opening_frame_index + frames_advance
                )
                self.opening_last_update_ms += frames_advance * config.OPENING_FRAME_DURATION_MS
        
        if self.opening_frame_index == len(opening_frames) - 1:
            self.opening_animation_complete = True
    
    def get_opening_frame(self):
        """Get current opening animation frame.
        
        Returns:
            pygame.Surface or None: Current frame or None
        """
        opening_frames = self.asset_manager.animation_frames.get("opening", [])
        if opening_frames and self.opening_frame_index < len(opening_frames):
            return opening_frames[self.opening_frame_index]
        return None
    
    def update_win_animation(self, current_time_ms):
        """Update win animation frame index.
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        winning_frames = self.asset_manager.animation_frames.get("winning", [])
        
        if winning_frames:
            if self.win_animation_last_update_ms == 0:
                self.win_animation_last_update_ms = current_time_ms
            
            elapsed = current_time_ms - self.win_animation_last_update_ms
            
            while (
                elapsed >= config.WIN_FRAME_DURATION_MS
                and self.win_animation_frame_index < len(winning_frames) - 1
            ):
                self.win_animation_frame_index += 1
                self.win_animation_last_update_ms += config.WIN_FRAME_DURATION_MS
                elapsed -= config.WIN_FRAME_DURATION_MS
            
            time_since_last_frame = current_time_ms - self.win_animation_last_update_ms
            if self.win_animation_frame_index == len(winning_frames) - 1 and time_since_last_frame >= config.WIN_FRAME_DURATION_MS:
                if not self.win_animation_complete:
                    self.win_animation_complete = True
                    self.win_text_start_ms = current_time_ms
            else:
                self.win_animation_complete = False
                self.win_text_start_ms = 0
        else:
            if not self.win_animation_complete:
                self.win_animation_complete = True
                if self.win_text_start_ms == 0:
                    self.win_text_start_ms = current_time_ms
    
    def get_win_frame(self):
        """Get current win animation frame.
        
        Returns:
            pygame.Surface or None: Current frame or None
        """
        winning_frames = self.asset_manager.animation_frames.get("winning", [])
        if winning_frames and self.win_animation_frame_index < len(winning_frames):
            return winning_frames[self.win_animation_frame_index]
        return None
    
    def get_win_text_alpha(self, current_time_ms):
        """Get alpha value for win text animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            tuple: (alpha, y_offset) for text rendering
        """
        if not self.win_animation_complete or self.win_text_start_ms == 0:
            return (0, 0)
        
        text_elapsed = current_time_ms - self.win_text_start_ms
        if text_elapsed >= config.WIN_TEXT_APPEAR_DELAY_MS:
            if config.WIN_TEXT_EASE_DURATION_MS > 0:
                t = min(1.0, (text_elapsed - config.WIN_TEXT_APPEAR_DELAY_MS) / config.WIN_TEXT_EASE_DURATION_MS)
            else:
                t = 1.0
            t = max(0.0, t)
            eased = t ** 3  # ease-in cubic
            alpha = int(255 * min(1.0, eased))
            y_offset = int((1.0 - min(1.0, eased)) * 10)
            return (alpha, y_offset)
        
        return (0, 0)
    
    def capture_putting_area_surface(self):
        """Capture the scaled-down putting view from the 3x3 area in normal state.
        
        Returns:
            pygame.Surface: Surface containing the scaled putting view (30x30)
        """
        # Create full putting state surface (128x128)
        putting_surface = pygame.Surface((config.PUTTING_STATE_SIZE, config.PUTTING_STATE_SIZE), pygame.SRCALPHA)
        putting_surface = putting_surface.convert_alpha()
        putting_surface.fill((0, 0, 0))
        
        putting_grid = self.level.generate_putting_grid()
        
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                tile_type = putting_grid[row][col]
                x = -1 + col * config.TILE_SIZE
                y = -1 + row * config.TILE_SIZE
                
                if tile_type == "e":
                    # Hole position - use checkerboard pattern
                    bg_key = "gl" if (row % 2) == (col % 2) else "gd"
                    bg_img = self.asset_manager.get_image(bg_key)
                    if bg_img:
                        putting_surface.blit(bg_img, (x, y))
                elif tile_type == "gl":
                    gl_img = self.asset_manager.get_image("gl")
                    if gl_img:
                        putting_surface.blit(gl_img, (x, y))
        
        # Draw flag at hole position in putting surface
        putting_flag_img = self.asset_manager.get_image("putting_flag")
        if putting_flag_img:
            hole_r, hole_c = self.level.hole_cell
            hole_x = -1 + hole_c * config.TILE_SIZE
            hole_y = -1 + hole_r * config.TILE_SIZE
            hole_bottom_center_x = hole_x + config.TILE_SIZE
            hole_bottom_center_y = hole_y + config.TILE_SIZE
            flag_rect = putting_flag_img.get_rect()
            flag_rect.midbottom = (
                int(round(hole_bottom_center_x)),
                int(round(hole_bottom_center_y)),
            )
            putting_surface.blit(putting_flag_img, flag_rect.topleft)
        
        # Scale down to 3x3 area size (30x30)
        scaled_putting = pygame.transform.scale(putting_surface, (config.PUTTING_AREA_SIZE, config.PUTTING_AREA_SIZE))
        
        return scaled_putting
    
    def update_select_animation(self, current_time_ms):
        """Update select animation frame index (looping).
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        if self.select_animation_last_update_ms == 0:
            self.select_animation_last_update_ms = current_time_ms
        
        select_frames = self.asset_manager.animation_frames.get("select", [])
        if not select_frames:
            return
        
        elapsed = current_time_ms - self.select_animation_last_update_ms
        
        if elapsed >= config.OPENING_FRAME_DURATION_MS:
            frames_advance = elapsed // config.OPENING_FRAME_DURATION_MS
            if frames_advance > 0:
                self.select_animation_frame_index = (self.select_animation_frame_index + frames_advance) % len(select_frames)
                self.select_animation_last_update_ms += frames_advance * config.OPENING_FRAME_DURATION_MS
    
    def get_select_frame(self):
        """Get current select animation frame.
        
        Returns:
            pygame.Surface or None: Current frame or None
        """
        select_frames = self.asset_manager.animation_frames.get("select", [])
        if select_frames and self.select_animation_frame_index < len(select_frames):
            return select_frames[self.select_animation_frame_index]
        return None
    
    def update_planA_animation(self, current_time_ms):
        """Update planA animation frame index (looping).
        
        Args:
            current_time_ms: Current time in milliseconds
        """
        if self.planA_animation_last_update_ms == 0:
            self.planA_animation_last_update_ms = current_time_ms
        
        planA_frames = self.asset_manager.animation_frames.get("planA", [])
        if not planA_frames:
            return
        
        elapsed = current_time_ms - self.planA_animation_last_update_ms
        
        # Use same frame duration as opening animation
        if elapsed >= config.OPENING_FRAME_DURATION_MS:
            frames_advance = elapsed // config.OPENING_FRAME_DURATION_MS
            if frames_advance > 0:
                self.planA_animation_frame_index = (self.planA_animation_frame_index + frames_advance) % len(planA_frames)
                self.planA_animation_last_update_ms += frames_advance * config.OPENING_FRAME_DURATION_MS
    
    def get_planA_frame(self):
        """Get current planA animation frame.
        
        Returns:
            pygame.Surface or None: Current frame or None
        """
        planA_frames = self.asset_manager.animation_frames.get("planA", [])
        if planA_frames and self.planA_animation_frame_index < len(planA_frames):
            return planA_frames[self.planA_animation_frame_index]
        return None

