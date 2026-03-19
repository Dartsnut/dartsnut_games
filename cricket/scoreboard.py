import os
import pygame


DIRNAME = os.path.dirname(os.path.abspath(__file__))


class Scoreboard:
    """Handles the scoreboard rendering and display"""

    def __init__(self, width=64, height=32):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)

        # Load scoreboard images
        self.score_board_red = pygame.image.load(
            os.path.join(DIRNAME, "Scoreboard Player Red.png")
        ).convert()
        self.score_board_blue = pygame.image.load(
            os.path.join(DIRNAME, "Scoreboard Player Blue.png")
        ).convert()
        # Cricket mode scoreboard image
        self.score_board_cricket = pygame.image.load(
            os.path.join(DIRNAME, "Cricket Points.png")
        ).convert()

        # Load hit count images for both players
        self.hit_images = {}
        for player in ['red', 'blue']:
            self.hit_images[player] = {}
            for i in range(1, 4):  # hit1_red.png, hit2_red.png, hit3_red.png, etc.
                try:
                    image_path = os.path.join(DIRNAME, f"hit{i}_{player}.png")
                    if os.path.exists(image_path):
                        self.hit_images[player][i] = pygame.image.load(image_path).convert_alpha()
                    else:
                        print(f"Warning: {image_path} not found")
                except Exception as e:
                    print(f"Warning: Could not load hit{i}_{player}.png: {e}")

        # Load active-player arrow indicator
        try:
            arrow_path = os.path.join(DIRNAME, "arrow.png")
            if os.path.exists(arrow_path):
                self.arrow_image = pygame.image.load(arrow_path).convert_alpha()
            else:
                self.arrow_image = None
                print(f"Warning: {arrow_path} not found")
        except Exception as e:
            self.arrow_image = None
            print(f"Warning: Could not load arrow.png: {e}")

    def draw(self, player, player_scores, shots, game_mode, player_hits=None, current_state=None):
        """Draw the scoreboard with current game state"""
        self.surface.fill((0, 0, 0, 0))

        # Draw background based on game mode and current player
        if getattr(game_mode, "name", None) == "Cricket":
            self.surface.blit(self.score_board_cricket, (0, 0))
        else:
            if player == 0:
                self.surface.blit(self.score_board_red, (0, 0))
            else:
                self.surface.blit(self.score_board_blue, (0, 0))

        # Draw player total scores
        if game_mode.name == "Cricket":
            # Cricket mode: Show both players' total scores
            # Player 1 (bottom right)
            font = _get_font(10)  # Reduced from 20 to 10 (50% smaller)
            p1_text = font.render(str(player_scores[0]), False, (255, 255, 255))
            p1_rect = p1_text.get_rect(center=(52, 28))  # Bottom right
            self.surface.blit(p1_text, p1_rect)

            # Player 2 (bottom left)
            p2_text = font.render(str(player_scores[1]), False, (255, 255, 255))
            p2_rect = p2_text.get_rect(center=(13, 28))  # Bottom left
            self.surface.blit(p2_text, p2_rect)

            # Draw hit progress for each sector
            if player_hits is not None:
                self._draw_hit_progress(player_hits, game_mode)
        else:
            # Standard mode: Show current player and opponent scores
            font = _get_font(27)
            text_surface = font.render(
                str(player_scores[player]), False, (255, 255, 255)
            )
            text_rect = text_surface.get_rect(center=(46, 13))
            self.surface.blit(text_surface, text_rect)

            font = _get_font(15)
            text_surface = font.render(
                str(player_scores[1 - player]), False, (255, 255, 255)
            )
            text_rect = text_surface.get_rect(center=(48, 28))
            self.surface.blit(text_surface, text_rect)

        # Draw active-player indicator on secondary display during play
        if (
            current_state is not None
            and getattr(current_state, "name", None) == "PLAYING"
            and self.arrow_image is not None
        ):
            arrow_y = 15 if player == 0 else 2
            self.surface.blit(self.arrow_image, (2, arrow_y))

    def _draw_hit_progress(self, player_hits, game_mode):
        """Draw hit progress for each sector from left to right using images"""
        if not hasattr(game_mode, "cricket_targets"):
            return

        # Cricket targets in order: 20, 19, 18, 17, 16, 15, 25
        targets = game_mode.cricket_targets
        hits_needed = getattr(game_mode, "hits_needed", 3)

        # Calculate positions - spread across the width
        start_x = 7
        end_x = self.width
        target_width = (end_x - start_x) // len(targets)

        # Player 2 progress (top row) - y=5
        p2_y = 5
        # Player 1 progress (bottom row) - 15px below P2
        p1_y = p2_y + 15

        for i, target in enumerate(targets):
            x_pos = start_x + (i * target_width) + (target_width // 2)

            # Get hit counts for both players
            p1_hits = player_hits[0].get(target, 0) if len(player_hits) > 0 else 0
            p2_hits = player_hits[1].get(target, 0) if len(player_hits) > 1 else 0

            # Draw Player 2 progress (top) - only if hits > 0
            if p2_hits > 0:
                # Cap display at 3 hits for closed sectors
                display_hits = min(p2_hits, 3)
                # Player 2 is blue (player index 1)
                if display_hits in self.hit_images['blue']:
                    p2_image = self.hit_images['blue'][display_hits]
                    p2_rect = p2_image.get_rect(center=(x_pos, p2_y))
                    self.surface.blit(p2_image, p2_rect)

            # Draw Player 1 progress (bottom) - only if hits > 0
            if p1_hits > 0:
                # Cap display at 3 hits for closed sectors
                display_hits = min(p1_hits, 3)
                # Player 1 is red (player index 0)
                if display_hits in self.hit_images['red']:
                    p1_image = self.hit_images['red'][display_hits]
                    p1_rect = p1_image.get_rect(center=(x_pos, p1_y))
                    self.surface.blit(p1_image, p1_rect)


def _get_font(size: int) -> pygame.font.Font:
    """Load Micro5.ttf or a matching system font; fall back to default."""
    try:
        matched = pygame.font.match_font("Micro5")
    except Exception:
        matched = None
    if matched:
        return pygame.font.Font(matched, size)

    # Try bundled font next to this file
    try:
        font_path = os.path.join(os.path.dirname(__file__), "Micro5.ttf")
        if os.path.exists(font_path):
            return pygame.font.Font(font_path, size)
    except Exception:
        pass

    # Fallback
    return pygame.font.Font(None, size)
