"""Play state implementation."""

import random
import pygame
from states.base_state import BaseState
from state_constants import WIN
from dart_colors import get_dart_color
from entities.fruit import Fruit
from entities.bomb import Bomb
from entities.cut_animation import CutAnimation
from entities.star_animation import StarAnimation
from entities.bomb_explosion import BombExplosionAnimation
import level_config
import os


class PlayState(BaseState):
    """Main gameplay state."""

    def __init__(self):
        """Initialize play state."""
        super().__init__()
        self.data["fruits"] = []
        self.data["bombs"] = []
        self.data["fruits_spawned"] = 0
        self.data["fruits_hit"] = 0
        self.data["fruits_missed"] = 0
        self.data["spawn_timer"] = 0.0
        self.data["bomb_spawn_timer"] = 0.0
        self.data["paused"] = False
        self.data["level_config"] = None
        self.data["base_dir"] = None
        self.data["dart_hit_counts"] = {}
        self.data["countdown_timer"] = 0.0
        self.data["countdown_active"] = False
        self.data["cut_animations"] = []
        self.data["last_hit_color"] = None
        self.data["consecutive_hit_count"] = 0
        self.data["star_animations"] = []
        self.data["bomb_explosions"] = []
        self.data["dart_animation_states"] = {}  # Maps dart_index to (frame_index, frame_timer)
        self.data["monster_x"] = 64  # Start at center
        self.data["monster_animation_frame"] = 0
        self.data["monster_animation_timer"] = 0.0

    def on_enter(self):
        """Initialize play state when entering."""
        self.data["fruits"] = []
        self.data["bombs"] = []
        self.data["fruits_spawned"] = 0
        self.data["fruits_hit"] = 0
        self.data["fruits_missed"] = 0
        self.data["spawn_timer"] = 0.0
        self.data["bomb_spawn_timer"] = 0.0
        self.data["paused"] = False
        self.data["dart_hit_counts"] = {}  # Reset per level
        self.data["countdown_timer"] = 0.0
        self.data["countdown_active"] = False
        self.data["cut_animations"] = []
        self.data["bomb_explosions"] = []
        self.data["last_hit_color"] = None
        self.data["consecutive_hit_count"] = 0
        self.data["star_animations"] = []
        self.data["dart_animation_states"] = {}  # Maps dart_index to (frame_index, frame_timer)
        self.data["monster_x"] = 64  # Reset to center
        self.data["monster_animation_frame"] = 0
        self.data["monster_animation_timer"] = 0.0

        # Reset player scores
        if hasattr(self, "_state_manager") and self._state_manager:
            for player in self._state_manager.get_players():
                player.reset_score()
        
        # Play gameplay background music (loop)
        bgm_path = self.data.get("bgm_path")
        if bgm_path and os.path.exists(bgm_path):
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.load(bgm_path)
                pygame.mixer.music.play(-1)  # Loop indefinitely
            except Exception as e:
                print(f"Error playing gameplay BGM: {e}")

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update play state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Store state_manager reference
        self._state_manager = state_manager

        # Load level config if not loaded
        if self.data["level_config"] is None and state_manager:
            level = state_manager.get_current_level()
            base_dir = self.data.get("base_dir")
            if base_dir:
                self.data["level_config"] = level_config.get_level_config(
                    level, base_dir
                )
            else:
                # Try to get base_dir from state_manager or use current directory
                try:
                    import sys

                    if hasattr(sys, "_getframe"):
                        frame = sys._getframe(1)
                        file_path = frame.f_globals.get("__file__", "")
                        if file_path:
                            base_dir = os.path.dirname(
                                os.path.dirname(os.path.abspath(file_path))
                            )
                            self.data["base_dir"] = base_dir
                            self.data["level_config"] = level_config.get_level_config(
                                level, base_dir
                            )
                    else:
                        self.data["level_config"] = level_config.get_level_config(level)
                except:
                    self.data["level_config"] = level_config.get_level_config(level)

        config = self.data.get("level_config")
        if not config:
            return

        # Store active_darts for rendering
        self.data["active_darts"] = active_darts
        
        # Update dart animation states
        dart_animation_states = self.data.get("dart_animation_states", {})
        active_dart_indices = {dart_index for dart_index, _, _ in active_darts}
        
        # Animation frame rate (frames per second)
        ANIMATION_FRAME_RATE = 12.0
        frame_duration = 1.0 / ANIMATION_FRAME_RATE
        NUM_FRAMES = 4
        
        # Update animation for active darts
        for dart_index, _, _ in active_darts:
            if dart_index not in dart_animation_states:
                # Initialize animation state for new dart
                dart_animation_states[dart_index] = [0, 0.0, False]  # [frame_index, frame_timer, is_complete]
            
            # Skip if animation is already complete
            if dart_animation_states[dart_index][2]:  # is_complete
                continue
            
            # Update frame timer
            dart_animation_states[dart_index][1] += dt
            
            # Advance to next frame if enough time has passed
            if dart_animation_states[dart_index][1] >= frame_duration:
                dart_animation_states[dart_index][1] = 0.0
                frame_index = dart_animation_states[dart_index][0]
                
                # Advance to next frame, but stop at last frame
                if frame_index < NUM_FRAMES - 1:
                    dart_animation_states[dart_index][0] = frame_index + 1
                else:
                    # Animation complete - mark as complete
                    dart_animation_states[dart_index][2] = True
        
        # Remove animation states for darts that are no longer active
        dart_indices_to_remove = [idx for idx in dart_animation_states.keys() if idx not in active_dart_indices]
        for idx in dart_indices_to_remove:
            del dart_animation_states[idx]

        # Update animations even when paused (allow them to complete)
        cut_animations = self.data.get("cut_animations", [])
        for animation in cut_animations[:]:
            animation.update(dt)
            if animation.is_complete():
                cut_animations.remove(animation)
        
        star_animations = self.data.get("star_animations", [])
        for animation in star_animations[:]:
            animation.update(dt)
            if animation.is_complete():
                star_animations.remove(animation)
        
        bomb_explosions = self.data.get("bomb_explosions", [])
        for animation in bomb_explosions[:]:
            animation.update(dt)
            if animation.is_complete():
                bomb_explosions.remove(animation)

        # Handle pause and countdown logic
        if self.data["paused"]:
            # Check for button A press to start countdown
            if button_events.get("btn_a", False) and not self.data["countdown_active"]:
                self.data["countdown_active"] = True
                self.data["countdown_timer"] = 3.0

            # Update countdown if active
            if self.data["countdown_active"]:
                self.data["countdown_timer"] -= dt
                if self.data["countdown_timer"] <= 0:
                    # Resume game
                    self.data["paused"] = False
                    self.data["countdown_active"] = False
                    self.data["dart_hit_counts"] = {}
                    self.data["last_hit_color"] = None
                    self.data["consecutive_hit_count"] = 0

            # Don't update game during pause/countdown (but animations already updated above)
            return

        # Spawn fruits - this runs every frame, independent of dart hits
        spawn_interval = config.get("fruit_spawn_interval", 1.0)
        total_fruits = config.get("total_fruits", 20)
        self.data["spawn_timer"] += dt
        fruits_spawned = self.data["fruits_spawned"]

        # Continue spawning until we've spawned all required fruits
        # This should work independently of dart hits - spawn timer increments every frame
        if self.data["spawn_timer"] >= spawn_interval and fruits_spawned < total_fruits:
            # Spawn a fruit
            x = random.randint(20, 108)  # Random x position
            drop_speed = config.get("fruit_drop_speed", 2.0)
            fruit_scale = config.get("fruit_scale", 1.0)
            fruit = Fruit(x, -10, drop_speed, scale=fruit_scale)
            self.data["fruits"].append(fruit)
            self.data["fruits_spawned"] += 1
            self.data["spawn_timer"] = 0.0

        # Spawn bombs based on probability
        bomb_probability = config.get("bomb_probability", 0.2)
        self.data["bomb_spawn_timer"] += dt

        if self.data["bomb_spawn_timer"] >= 0.5:  # Check every 0.5 seconds
            self.data["bomb_spawn_timer"] = 0.0
            if random.random() < bomb_probability:
                # Spawn a bomb from random edge
                edge = random.choice(["top", "bottom", "left", "right"])
                if edge == "top":
                    x, y = random.randint(10, 118), -10
                elif edge == "bottom":
                    x, y = random.randint(10, 118), 138
                elif edge == "left":
                    x, y = -10, random.randint(10, 118)
                else:  # right
                    x, y = 138, random.randint(10, 118)

                bomb_speed = (
                    config.get("fruit_drop_speed", 2.0) * 0.8
                )  # Slightly slower than fruits
                # Aim bomb toward center of screen (64, 64)
                bomb = Bomb(x, y, bomb_speed, target_x=64, target_y=64)
                self.data["bombs"].append(bomb)

        # Update fruits
        for fruit in self.data["fruits"][:]:
            fruit.update(dt)
            if not fruit.active:
                self.data["fruits"].remove(fruit)
                self.data["fruits_missed"] += 1

        # Update bombs
        for bomb in self.data["bombs"][:]:
            bomb.update(dt)
            if not bomb.active:
                self.data["bombs"].remove(bomb)
        
        # Update monster
        # Find the lowest fruit (highest y value) on screen
        fruits = self.data.get("fruits", [])
        target_x = 64  # Default to center
        if fruits:
            lowest_fruit = max(fruits, key=lambda f: f.y)
            target_x = lowest_fruit.x
        
        # Smoothly interpolate monster x position towards target
        monster_x = self.data.get("monster_x", 64)
        speed_factor = 2.5  # Movement speed
        monster_x = monster_x + (target_x - monster_x) * dt * speed_factor
        self.data["monster_x"] = monster_x
        
        # Update monster animation
        monster_animation_timer = self.data.get("monster_animation_timer", 0.0)
        monster_animation_frame = self.data.get("monster_animation_frame", 0)
        
        # Animation frame rate (12 FPS for 30 frames)
        ANIMATION_FRAME_RATE = 12.0
        frame_duration = 1.0 / ANIMATION_FRAME_RATE
        monster_frames = self.data.get("monster_frames", [])
        num_frames = len(monster_frames) if monster_frames else 30
        
        monster_animation_timer += dt
        if monster_animation_timer >= frame_duration:
            monster_animation_timer = 0.0
            monster_animation_frame = (monster_animation_frame + 1) % num_frames
        
        self.data["monster_animation_timer"] = monster_animation_timer
        self.data["monster_animation_frame"] = monster_animation_frame
        
        # Note: Cut and star animations are updated above (before pause check) so they continue during pause

        # Handle dart hits
        players = state_manager.get_players() if state_manager else []
        player_map = {p.color_name: p for p in players}

        for dart_index, x, y in dart_hits:
            color_name, color_rgb = get_dart_color(dart_index)

            # Track consecutive hits of the same color
            last_hit_color = self.data.get("last_hit_color")
            consecutive_count = self.data.get("consecutive_hit_count", 0)
            
            if color_name == last_hit_color:
                # Same color as last hit - increment consecutive count
                consecutive_count += 1
                self.data["consecutive_hit_count"] = consecutive_count
            else:
                # Different color - reset counter to 1 for this new color
                consecutive_count = 1
                self.data["consecutive_hit_count"] = 1
                self.data["last_hit_color"] = color_name
            
            # Check for pause condition: 3 consecutive hits of same color
            if consecutive_count >= 3:
                self.data["paused"] = True

            player = player_map.get(color_name)

            # Auto-register player if not already registered
            if not player:
                # Register this player (no limit)
                from player import Player

                player_number = len(players) + 1
                player = Player(player_number, color_name, color_rgb)
                players.append(player)
                state_manager.set_players(players)
                # Update player_map to include new player
                player_map[color_name] = player
                # Initialize player_wins dict for this color
                if color_name not in state_manager.player_wins:
                    state_manager.player_wins[color_name] = 0
                print(f"[DEBUG] Auto-registered Player {player_number} ({color_name})")

            # Check collisions in reverse render order (bombs rendered last = on top)
            # Process first collision found, which will be the topmost visually
            entity = None
            entity_type = None
            
            # Check all entities and find the topmost one with an actual mask collision
            # This ensures we don't block fruit hits due to bomb bounding boxes
            # First, collect all potential collisions
            potential_collisions = []
            
            # Check fruits first (rendered first, so appear below)
            for fruit in self.data["fruits"][:]:
                if fruit.check_collision(x, y):
                    potential_collisions.append(("fruit", fruit))
            
            # Check bombs (rendered last, so appear on top)
            for bomb in self.data["bombs"][:]:
                if bomb.check_collision(x, y):
                    potential_collisions.append(("bomb", bomb))
            
            # If we have collisions, prioritize bombs (they're rendered on top)
            if potential_collisions:
                # Find the first bomb collision, or first fruit if no bomb
                bomb_collisions = [(t, e) for t, e in potential_collisions if t == "bomb"]
                if bomb_collisions:
                    entity_type, entity = bomb_collisions[0]
                else:
                    # No bomb collision, use first fruit
                    entity_type, entity = potential_collisions[0]

            # Process colliding entity
            if entity is not None:
                if entity_type == "fruit":
                    player.add_points(entity.points)
                    print(
                        f"[DEBUG] Fruit hit! Player {player.player_number} ({player.color_name}) scored {entity.points} points. New score: {player.score}"
                    )
                    
                    # Play random hit sound
                    hit_sounds = self.data.get("hit_sounds", {})
                    if hit_sounds.get("hit"):
                        try:
                            random.choice(hit_sounds["hit"]).play()
                        except Exception as e:
                            print(f"Error playing hit sound: {e}")
                    
                    # Create cut animation at fruit position (use same scale as fruit)
                    cut_animations_dict = self.data.get("cut_animations_dict", {})
                    if entity.fruit_type in cut_animations_dict:
                        animation_frames = cut_animations_dict[entity.fruit_type]
                        fruit_scale = getattr(entity, 'scale', 1.0)
                        cut_animation = CutAnimation(entity.x, entity.y, animation_frames, scale=fruit_scale)
                        cut_animations = self.data.get("cut_animations", [])
                        cut_animations.append(cut_animation)
                    
                    # Create star animation on secondary display for this player
                    star_image = self.data.get("star_image")
                    if star_image:
                        # Calculate position based on player's position in the 2x2 grid
                        players = state_manager.get_players() if state_manager else []
                        player_index = -1
                        for i, p in enumerate(players):
                            if p.color_name == player.color_name:
                                player_index = i
                                break
                        
                        if player_index >= 0 and player_index < 4:
                            # 2x2 grid positions matching score display
                            grid_positions = [
                                (4, 10),   # Player 1: top-left
                                (36, 10),  # Player 2: top-right
                                (4, 24),   # Player 3: bottom-left
                                (36, 24),  # Player 4: bottom-right
                            ]
                            x_position, y_position = grid_positions[player_index]
                            star_animation = StarAnimation(x_position, y_position, star_image)
                            star_animations = self.data.get("star_animations", [])
                            star_animations.append(star_animation)
                    
                    self.data["fruits"].remove(entity)
                    self.data["fruits_hit"] += 1
                elif entity_type == "bomb":
                    player.add_points(entity.penalty)
                    print(
                        f"[DEBUG] Bomb hit! Player {player.player_number} ({player.color_name}) lost {abs(entity.penalty)} points. New score: {player.score}"
                    )

                    # Play bomb-specific sound effect
                    bomb_sound = self.data.get("bomb_sound")
                    if bomb_sound:
                        try:
                            bomb_sound.play()
                        except Exception as e:
                            print(f"Error playing bomb sound: {e}")
                    
                    # Remove all entities from screen (fruits and bombs)
                    self.data["fruits"].clear()
                    self.data["bombs"].clear()
                    
                    # Clear other animations
                    self.data["cut_animations"].clear()
                    self.data["star_animations"].clear()
                    
                    # Create full-screen bomb explosion animation
                    bomb_explosion_frames = self.data.get("bomb_explosion_frames", [])
                    if bomb_explosion_frames:
                        explosion_animation = BombExplosionAnimation(bomb_explosion_frames, screen_width=128, screen_height=128)
                        bomb_explosions = self.data.get("bomb_explosions", [])
                        bomb_explosions.append(explosion_animation)
            else:
                print(f"[DEBUG] Dart hit at ({x}, {y}) by {color_name} - no collision")
                
                # Play random miss sound
                hit_sounds = self.data.get("hit_sounds", {})
                if hit_sounds.get("miss"):
                    try:
                        random.choice(hit_sounds["miss"]).play()
                    except Exception as e:
                        print(f"Error playing miss sound: {e}")

        # Check level completion - runs every frame, independent of dart hits
        # This ensures level completes even if no darts are thrown (fruits fall off screen)
        total_fruits = config.get("total_fruits", 20)
        fruits_spawned = self.data["fruits_spawned"]
        fruits_remaining = len(self.data["fruits"])

        # Check if any bomb explosion animations are still playing
        bomb_explosions = self.data.get("bomb_explosions", [])
        bomb_explosion_active = any(not explosion.is_complete() for explosion in bomb_explosions)

        # Level complete when all fruits spawned, none remaining, and no bomb explosions playing
        # This check runs every frame, so it will trigger even without dart hits
        # Wait for bomb explosion animation to complete before finishing level
        if fruits_spawned >= total_fruits and fruits_remaining == 0 and not bomb_explosion_active:
            # Determine winner (highest score)
            # If no players exist yet, create a default winner or proceed anyway
            players = state_manager.get_players() if state_manager else []
            if players:
                winner = max(players, key=lambda p: p.score)
            else:
                # No players registered yet, but level is complete - proceed anyway
                winner = None
            
            if state_manager:
                if winner:
                    state_manager.record_level_win(winner)
                state_manager.set_state(WIN)

    def render(self, main_display, secondary_display, get_font):
        """Render play state."""
        # Clear displays
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        # Render monster at bottom of screen (background layer)
        monster_frames = self.data.get("monster_frames", [])
        if monster_frames:
            monster_animation_frame = self.data.get("monster_animation_frame", 0)
            if 0 <= monster_animation_frame < len(monster_frames):
                current_frame = monster_frames[monster_animation_frame]
                frame_width, frame_height = current_frame.get_size()
                monster_x = self.data.get("monster_x", 64)
                # Position at bottom, centered vertically on bottom edge
                monster_y = 128 - frame_height // 2
                frame_rect = current_frame.get_rect()
                frame_rect.center = (int(monster_x), int(monster_y))
                main_display.blit(current_frame, frame_rect)

        # Check if bomb explosion is playing - if so, only render the explosion
        bomb_explosions = self.data.get("bomb_explosions", [])
        explosion_playing = len(bomb_explosions) > 0
        
        if not explosion_playing:
            # Render fruits
            for fruit in self.data["fruits"]:
                fruit.render(main_display)

            # Render bombs
            for bomb in self.data["bombs"]:
                bomb.render(main_display)
            
            # Render cut animations
            cut_animations = self.data.get("cut_animations", [])
            for animation in cut_animations:
                animation.render(main_display)
        
        # Render bomb explosion animations last (on top of everything, full screen)
        for animation in bomb_explosions:
            animation.render(main_display)

        # Render active darts with sprite animation
        active_darts = self.data.get("active_darts", [])
        hit_sprites = self.data.get("hit_sprites", {})
        dart_animation_states = self.data.get("dart_animation_states", {})
        
        for dart_index, x, y in active_darts:
            color_name, color_rgb = get_dart_color(dart_index)
            
            # Get animation frames for this color
            if color_name in hit_sprites and dart_index in dart_animation_states:
                animation_state = dart_animation_states[dart_index]
                is_complete = animation_state[2] if len(animation_state) > 2 else False
                
                # Only show sprite animation if not complete
                if not is_complete:
                    frames = hit_sprites[color_name]
                    frame_index = animation_state[0]
                    
                    # Get current frame (ensure valid index)
                    if 0 <= frame_index < len(frames):
                        current_frame = frames[frame_index]
                        # Get frame rect and center it on dart position
                        frame_rect = current_frame.get_rect()
                        frame_rect.center = (int(x), int(y))
                        main_display.blit(current_frame, frame_rect)
                    # No fallback - don't render anything if frame index is invalid
                # Animation complete - don't render anything
            # No fallback - don't render anything if sprites not loaded or animation state missing

        # Render pause overlay if paused (after all entities so it appears on top)
        if self.data["paused"]:
            overlay = pygame.Surface((128, 128))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            main_display.blit(overlay, (0, 0))

            pause_font = get_font(14)
            pause_text = pause_font.render("paused", False, (255, 255, 0))
            pause_rect = pause_text.get_rect(center=(64, 50))
            main_display.blit(pause_text, pause_rect)

            # Show countdown if active, otherwise show instruction
            if self.data["countdown_active"]:
                # Show countdown number (3, 2, 1)
                countdown_num = int(self.data["countdown_timer"]) + 1
                countdown_font = get_font(20)
                countdown_text = countdown_font.render(
                    str(countdown_num), False, (255, 255, 0)
                )
                countdown_rect = countdown_text.get_rect(center=(64, 75))
                main_display.blit(countdown_text, countdown_rect)
            else:
                inst_font = get_font(8)
                inst_text = inst_font.render(
                    "press a to continue", False, (255, 255, 255)
                )
                inst_rect = inst_text.get_rect(center=(64, 75))
                main_display.blit(inst_text, inst_rect)

        # Render level info at top center
        if hasattr(self, "_state_manager") and self._state_manager:
            level = self._state_manager.get_current_level()
            level_font = get_font(6)
            level_text = level_font.render(f"l{level}", False, (200, 200, 200))
            level_rect = level_text.get_rect(center=(32, 4))
            secondary_display.blit(level_text, level_rect)
        
        # Render scores on secondary display in a 2x2 grid layout
        if hasattr(self, "_state_manager") and self._state_manager:
            players = self._state_manager.get_players()
            if players:
                score_font = get_font(6)
                # 2x2 grid: each cell is 32x14 pixels
                # Top row starts at y=10, bottom row at y=24
                # Left column: x=4, Right column: x=36
                grid_positions = [
                    (4, 10),   # Player 1: top-left
                    (36, 10),  # Player 2: top-right
                    (4, 24),   # Player 3: bottom-left
                    (36, 24),  # Player 4: bottom-right
                ]
                
                for i, player in enumerate(players[:4]):  # Max 4 players
                    x, y = grid_positions[i]
                    # Draw color indicator (smaller, 2px radius)
                    pygame.draw.circle(
                        secondary_display, player.color_rgb, (x, y), 2
                    )
                    # Draw score next to color indicator
                    score_text = score_font.render(
                        f"{player.score}", False, (255, 255, 255)
                    )
                    secondary_display.blit(score_text, (x + 5, y - 3))
        
        # Render star animations on secondary display (after scores so they flow over points)
        star_animations = self.data.get("star_animations", [])
        for animation in star_animations:
            animation.render(secondary_display)
