#!/usr/bin/env python3
"""
Demonstration of Dartboard Sector Highlighting

This script shows how to use the highlighting functionality in the DartGame.
The highlighting feature allows you to visually highlight specific sectors
on the dartboard with a bright yellow overlay.
"""

import pygame
import sys
import os

# Add the parent directory to the path so we can import DartGame
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .dartboard import Dartboard


def _get_font(size: int) -> pygame.font.Font:
    try:
        matched = pygame.font.match_font("Micro5")
    except Exception:
        matched = None
    if matched:
        return pygame.font.Font(matched, size)
    try:
        font_path = os.path.join(os.path.dirname(__file__), "Micro5.ttf")
        if os.path.exists(font_path):
            return pygame.font.Font(font_path, size)
    except Exception:
        pass
    return pygame.font.Font(None, size)


def demonstrate_highlighting():
    """Demonstrate the highlighting functionality"""
    pygame.init()

    # Create a window for demonstration
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Dartboard Sector Highlighting Demonstration")
    clock = pygame.time.Clock()

    # Create dartboard
    dartboard = Dartboard(128, 128)

    # Scale factor for better visibility
    scale = 3

    # Example sectors to highlight
    example_sectors = [
        (0, "Double Bull (50 points)"),
        (1, "Single Bull (25 points)"),
        (2, "Sector 1 Inner Single"),
        (6, "Sector 1 Triple Ring"),
        (10, "Sector 1 Double Ring"),
        (22, "Sector 5 Inner Single"),
        (26, "Sector 5 Triple Ring"),
        (30, "Sector 5 Double Ring"),
        (42, "Sector 10 Inner Single"),
        (46, "Sector 10 Triple Ring"),
        (50, "Sector 10 Double Ring"),
        (82, "Sector 20 Inner Single"),
        (86, "Sector 20 Triple Ring"),
        (90, "Sector 20 Double Ring"),
    ]

    current_example = 0
    highlight_duration = 120  # 2 seconds at 60 FPS
    frame_count = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Manually cycle through examples
                    current_example = (current_example + 1) % len(example_sectors)
                    sector_index, description = example_sectors[current_example]
                    dartboard.highlight_sector(sector_index)
                elif event.key == pygame.K_c:
                    # Clear highlight
                    dartboard.clear_highlight()
                elif event.key == pygame.K_n:
                    # Next example
                    current_example = (current_example + 1) % len(example_sectors)
                    sector_index, description = example_sectors[current_example]
                    dartboard.highlight_sector(sector_index)
                elif event.key == pygame.K_p:
                    # Previous example
                    current_example = (current_example - 1) % len(example_sectors)
                    sector_index, description = example_sectors[current_example]
                    dartboard.highlight_sector(sector_index)

        # Auto-cycle through examples for demo
        if frame_count % highlight_duration == 0:
            current_example = (current_example + 1) % len(example_sectors)
            sector_index, description = example_sectors[current_example]
            dartboard.highlight_sector(sector_index)

        frame_count += 1

        # Clear screen
        screen.fill((30, 30, 30))

        # Scale and display dartboard
        scaled_surface = pygame.transform.scale(
            dartboard.surface, (128 * scale, 128 * scale)
        )
        screen.blit(scaled_surface, (50, 50))

        # Display current example info
        font_large = _get_font(36)
        font_medium = _get_font(28)
        font_small = _get_font(24)

        # Title
        title = font_large.render(
            "Dartboard Sector Highlighting", False, (255, 255, 255)
        )
        screen.blit(title, (50, 20))

        # Current example
        sector_index, description = example_sectors[current_example]
        current_text = font_medium.render(
            f"Current: {description}", False, (255, 255, 0)
        )
        screen.blit(current_text, (50, 128 * scale + 50))

        sector_info = font_small.render(
            f"Sector Index: {sector_index}", False, (200, 200, 200)
        )
        screen.blit(sector_info, (50, 128 * scale + 80))

        # Instructions
        instructions = [
            "Controls:",
            "Space: Cycle through examples",
            "N: Next example",
            "P: Previous example",
            "C: Clear highlight",
            "",
            "The highlighted sector shows with a bright yellow overlay",
            "This can be used to indicate target areas or show hits",
            "",
            "In the actual game, sectors are highlighted when darts hit them",
        ]

        y_offset = 128 * scale + 120
        for instruction in instructions:
            text_surface = font_small.render(instruction, False, (200, 200, 200))
            screen.blit(text_surface, (50, y_offset))
            y_offset += 25

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    demonstrate_highlighting()
