import pygame
import sys
import os
from constants import *
from entities import Boss, Mark, Bullet
from animations import load_opening_animation, load_level_animation
from animation_config import *
import machine

DIRNAME = os.path.dirname(os.path.abspath(__file__))


class Game:
    """Main game class that handles the game loop and state management."""

    def __init__(self):
        pygame.init()
        if sys.platform == "darwin":
            pygame.mixer.init()  # Initialize the sound mixer

        # Load sounds
        try:
            self.start_sound = pygame.mixer.Sound(
                os.path.join(DIRNAME, "sounds/clickstart.mp3")
            )
            # Load hit sounds
            self.hit_sounds = []
            for i in range(1, 4):  # Load hit1.mp3, hit2.mp3, hit3.mp3
                try:
                    sound = pygame.mixer.Sound(
                        os.path.join(DIRNAME, f"sounds/hit{i}.mp3")
                    )
                    self.hit_sounds.append(sound)
                except:
                    print(f"Warning: Could not load hit{i}.mp3")

            # Load level background music
            self.bgm_slow = pygame.mixer.Sound(
                os.path.join(DIRNAME, "sounds/bgm-level1to2slow.mp3")
            )
            self.bgm_fast = pygame.mixer.Sound(
                os.path.join(DIRNAME, "sounds/bgm-level3to4faster.mp3")
            )
            self.bgm_slow.set_volume(0.7)
            self.bgm_fast.set_volume(0.7)
        except Exception as e:
            print(f"Warning: Could not load sound files: {e}")
            self.start_sound = None
            self.hit_sounds = []
            self.bgm_slow = None
            self.bgm_fast = None

        # Load and start opening background music
        try:
            self.bgm = pygame.mixer.Sound(
                os.path.join(DIRNAME, "sounds/bgm-startloop.mp3")
            )
            self.bgm.set_volume(0.7)  # Set volume to 70%
            self.bgm.play(-1)  # Start playing immediately, looping
        except Exception as e:
            print(f"Warning: Could not load background music: {e}")
            self.bgm = None

        self.machine = machine.Machine(WIDTH, HEIGHT)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        # Game state variables
        self.current_level = 0
        self.game_state = STATE_OPENING

        # Animation state
        self.animation_state = ANIM_OPENING
        self.waiting_for_loop_end = False

        # Load opening animation
        self.opening_frames, self.loop_frames, self.entering_frames = (
            load_opening_animation()
        )
        self.current_frame = 0
        self.frame_timer = 0

        # Level animation frames (will be loaded when needed)
        self.levelshow_frames = []
        self.level_frames = []

        # Create game instances
        self.boss = Boss(self.current_level, entering=True)
        self.mark = Mark()
        self.bullets = []  # List to store active bullets

        # Setup clock
        self.clock = pygame.time.Clock()
        self.running = True

        # Create the game window
        pygame.display.set_caption("Space Fighter")

    def handle_events(self):
        """Process all game events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif self.game_state == STATE_OPENING and not self.waiting_for_loop_end:
                    # Any key during opening sets the flag to wait for loop end
                    self.waiting_for_loop_end = True
                    if self.start_sound:
                        self.start_sound.play()
                elif self.game_state == STATE_LEVEL_INTRO:
                    # Skip level intro animation
                    self.game_state = STATE_PLAYING
                    self.animation_state = ANIM_FINISHED
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.game_state == STATE_OPENING and not self.waiting_for_loop_end:
                    # Mouse click during opening sets the flag to wait for loop end
                    self.waiting_for_loop_end = True
                    if self.start_sound:
                        self.start_sound.play()
                elif self.game_state == STATE_LEVEL_INTRO:
                    # Skip level intro animation
                    self.game_state = STATE_PLAYING
                    self.animation_state = ANIM_FINISHED
                elif self.game_state == STATE_PLAYING:
                    # Create a new bullet when mouse is clicked
                    if event.button == 1:  # Left mouse button
                        mouse_x, mouse_y = event.pos

                        # Check if click is on the mark
                        on_mark = (
                            mouse_x >= self.mark.x
                            and mouse_x <= self.mark.x + self.mark.width
                            and mouse_y >= self.mark.y
                            and mouse_y <= self.mark.y + self.mark.height
                        )

                        # Create bullet with flag indicating if it was clicked on mark
                        self.bullets.append(Bullet(mouse_x, mouse_y, on_mark))
                elif self.game_state == STATE_GAME_OVER:
                    # Restart the game on mouse click when game is over
                    if self.start_sound:
                        self.start_sound.play()
                    self.restart_game()
        hit = self.machine.get_hit()
        if hit:
            if self.game_state == STATE_OPENING and not self.waiting_for_loop_end:
                # Mouse click during opening sets the flag to wait for loop end
                self.waiting_for_loop_end = True
                if self.start_sound:
                    self.start_sound.play()
            elif self.game_state == STATE_LEVEL_INTRO:
                # Skip level intro animation
                self.game_state = STATE_PLAYING
                self.animation_state = ANIM_FINISHED
            elif self.game_state == STATE_PLAYING:
                # Create a new bullet when mouse is clicked
                mouse_x, mouse_y = hit[1]
                on_mark = (
                    mouse_x >= self.mark.x
                    and mouse_x <= self.mark.x + self.mark.width
                    and mouse_y >= self.mark.y
                    and mouse_y <= self.mark.y + self.mark.height
                )
                if hit[0] == "gre":
                    print("gre")
                elif hit[0] == "yel":
                    print("yel")
                elif hit[0] == "blu":
                    print("blu")
                elif hit[0] == "red":
                    print("red")
                self.bullets.append(Bullet(mouse_x, mouse_y, on_mark))

            elif self.game_state == STATE_GAME_OVER:
                # Restart the game on mouse click when game is over
                if self.start_sound:
                    self.start_sound.play()
                self.restart_game()

    def update_opening_animation(self):
        """Update the opening animation sequence."""
        current_time = pygame.time.get_ticks()

        # Check if it's time to advance to the next frame
        if current_time - self.frame_timer >= OPENING_FRAME_DURATION:
            self.frame_timer = current_time

            if self.animation_state == ANIM_OPENING:
                # Still in the opening sequence
                self.current_frame += 1
                if self.current_frame >= len(self.opening_frames):
                    # Transition to loop sequence
                    self.animation_state = ANIM_LOOPING
                    self.current_frame = 0

            elif self.animation_state == ANIM_LOOPING:
                # In the loop sequence
                self.current_frame += 1
                if self.current_frame >= len(self.loop_frames):
                    # Loop back to the beginning of the loop sequence
                    self.current_frame = 0

                # If we're waiting for the loop to end and we've reached the last frame (start3.png)
                if self.waiting_for_loop_end and self.current_frame == 0:
                    # Transition to entering sequence
                    self.animation_state = ANIM_ENTERING
                    self.current_frame = 0

            elif self.animation_state == ANIM_ENTERING:
                # In the entering sequence
                self.current_frame += 1
                if self.current_frame >= len(self.entering_frames):
                    # Finished the entering sequence, start the level intro
                    self.animation_state = ANIM_LEVELSHOW
                    self.current_frame = 0
                    self.game_state = STATE_LEVEL_INTRO
                    # Load level animation frames
                    self.levelshow_frames, self.level_frames = load_level_animation(
                        self.current_level + 1  # Display level as 1-based
                    )

    def update_level_animation(self):
        """Update the level intro animation sequence."""
        current_time = pygame.time.get_ticks()

        # Check if it's time to advance to the next frame
        if current_time - self.frame_timer >= OPENING_FRAME_DURATION:
            self.frame_timer = current_time

            if self.animation_state == ANIM_LEVELSHOW:
                # In the levelshow sequence
                self.current_frame += 1
                if self.current_frame >= len(self.levelshow_frames):
                    # Transition to level-specific sequence
                    self.animation_state = ANIM_LEVEL_SPECIFIC
                    self.current_frame = 0

            elif self.animation_state == ANIM_LEVEL_SPECIFIC:
                # In the level-specific sequence
                self.current_frame += 1
                if self.current_frame >= len(self.level_frames):
                    # Finished the level intro, start the game
                    self.animation_state = ANIM_FINISHED
                    self.game_state = STATE_PLAYING
                    # Stop opening music
                    try:
                        pygame.mixer.stop()
                    except:
                        pass
                    # Start level-specific background music
                    if self.current_level < 2:  # Levels 0 and 1 (displayed as 1 and 2)
                        if self.bgm_slow:
                            self.bgm_slow.play(-1)
                    else:  # Levels 2 and 3 (displayed as 3 and 4)
                        if self.bgm_fast:
                            self.bgm_fast.play(-1)

    def update(self):
        """Update all game elements based on the current game state."""
        # Update game elements based on game state
        if self.game_state == STATE_OPENING:
            self.update_opening_animation()

        elif self.game_state == STATE_LEVEL_INTRO:
            self.update_level_animation()

        elif self.game_state == STATE_PLAYING:
            # Update boss and mark
            boss_entered = self.boss.update()
            # Only update Mark when boss has finished entering
            if not self.boss.entering:
                self.mark.update(self.boss)

            # Update bullets and check for hits
            for bullet in self.bullets[:]:
                animation_complete = bullet.update()

                # Check if bullet hit the mark
                if bullet.on_mark and not bullet.hit_registered:
                    if self.mark.hit(self.boss):
                        bullet.hit_registered = True
                        # Play random hit sound
                        if self.hit_sounds:
                            import random

                            random.choice(self.hit_sounds).play()
                        # Don't remove the bullet immediately, let its animation play

                # Only damage boss when bullet animation is complete
                if animation_complete:
                    if self.boss.take_damage():
                        # Boss defeated, start exit animation for boss only
                        self.boss.start_exit()
                        self.game_state = STATE_BOSS_EXITING
                        # Set a flag to indicate Mark should be removed first
                        self.removing_mark = True
                        self.current_level += 1

                # Remove bullets that are no longer active after animation completes
                if not bullet.active:
                    self.bullets.remove(bullet)

            # Check if boss has reached the bottom of the screen
            if self.boss.y + self.boss.radius >= STAGE_HEIGHT:
                self.game_state = STATE_GAME_OVER

        elif self.game_state == STATE_BOSS_EXITING:
            # First phase: remove Mark (by not updating or drawing it)
            # Second phase: remove Boss
            if hasattr(self, "removing_mark"):
                # Mark removal phase - wait a few frames
                if not hasattr(self, "mark_removal_counter"):
                    self.mark_removal_counter = 10  # Number of frames to wait

                if self.mark_removal_counter > 0:
                    self.mark_removal_counter -= 1
                else:
                    # Mark removal complete, now start boss exit
                    delattr(self, "removing_mark")
                    delattr(self, "mark_removal_counter")
            else:
                # Boss exit phase
                boss_exited = self.boss.update()

                # When boss has exited and animations are complete, create the next boss
                boss_animations_complete = self.boss.animations_complete()
                if boss_exited and boss_animations_complete:
                    if self.current_level < len(LEVELS):
                        self.boss = Boss(self.current_level, entering=True)
                        self.mark.reset_for_new_level()  # Reset mark position for new level

                        # Start level intro animation
                        self.game_state = STATE_LEVEL_INTRO
                        self.animation_state = ANIM_LEVELSHOW
                        self.current_frame = 0
                        # Load level animation frames
                        self.levelshow_frames, self.level_frames = load_level_animation(
                            self.current_level + 1  # Display level as 1-based
                        )
                    else:
                        self.game_state = STATE_GAME_OVER

    def draw(self):
        """Draw all game elements to the screen."""
        # Clear the screen
        self.screen.fill(BLACK)

        if self.game_state == STATE_OPENING:
            # Draw the current frame of the animation based on animation state
            if (
                self.animation_state == ANIM_OPENING
                and self.opening_frames
                and self.current_frame < len(self.opening_frames)
            ):
                self.screen.blit(self.opening_frames[self.current_frame], (0, 0))
            elif (
                self.animation_state == ANIM_LOOPING
                and self.loop_frames
                and self.current_frame < len(self.loop_frames)
            ):
                self.screen.blit(self.loop_frames[self.current_frame], (0, 0))
            elif (
                self.animation_state == ANIM_ENTERING
                and self.entering_frames
                and self.current_frame < len(self.entering_frames)
            ):
                self.screen.blit(self.entering_frames[self.current_frame], (0, 0))

        elif self.game_state == STATE_LEVEL_INTRO:
            # Draw the current frame of the level intro animation
            if (
                self.animation_state == ANIM_LEVELSHOW
                and self.levelshow_frames
                and self.current_frame < len(self.levelshow_frames)
            ):
                self.screen.blit(self.levelshow_frames[self.current_frame], (0, 0))
            elif (
                self.animation_state == ANIM_LEVEL_SPECIFIC
                and self.level_frames
                and self.current_frame < len(self.level_frames)
            ):
                self.screen.blit(self.level_frames[self.current_frame], (0, 0))

        else:
            # Draw game elements
            self.boss.draw(self.screen)

            # Only draw Mark during active gameplay and when the boss has finished entering
            # Don't draw Mark during boss exit if we're in the removing_mark phase
            if (
                self.game_state == STATE_PLAYING
                and not self.boss.entering
                and not (
                    self.game_state == STATE_BOSS_EXITING
                    and hasattr(self, "removing_mark")
                )
            ):
                self.mark.draw(self.screen)

            # Draw bullets
            for bullet in self.bullets:
                bullet.draw(self.screen)

            # Draw boss HP bar at the bottom
            self.boss.draw_hp_bar(self.screen)

            # Draw game state information
            if self.game_state == STATE_GAME_OVER:
                # Display game over message
                font = pygame.font.SysFont(None, 24)
                if self.current_level >= len(LEVELS):
                    text = font.render("You Win!", True, WHITE)
                else:
                    text = font.render("Game Over", True, WHITE)
                text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
                self.screen.blit(text, text_rect)

        # Update the display
        pygame.display.flip()

    def run(self):
        """Run the main game loop."""
        # Main game loop
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.machine.update_frame_buffer(self.screen)
            self.clock.tick(60)  # 60 FPS

    def restart_game(self):
        """Reset the game to its initial state."""
        # Stop all sounds including background music
        try:
            pygame.mixer.stop()
        except:
            pass

        # Restart opening background music
        if self.bgm:
            self.bgm.play(-1)

        # Reset game state variables
        self.current_level = 0
        self.game_state = STATE_OPENING

        # Reset animation state
        self.animation_state = ANIM_OPENING
        self.waiting_for_loop_end = False
        self.current_frame = 0
        self.frame_timer = 0

        # Reset game entities
        self.boss = Boss(self.current_level, entering=True)
        self.mark = Mark()
        self.bullets = []

        # Clear any temporary attributes
        if hasattr(self, "removing_mark"):
            delattr(self, "removing_mark")
        if hasattr(self, "mark_removal_counter"):
            delattr(self, "mark_removal_counter")
