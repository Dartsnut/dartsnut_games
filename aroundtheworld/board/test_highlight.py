#!/usr/bin/env python3
"""
Test script to demonstrate sector highlighting functionality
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


def main():
    """Test the highlighting functionality"""
    pygame.init()

    # Create a larger window for testing
    screen = pygame.display.set_mode((512, 512))
    pygame.display.set_caption("Dartboard Sector Highlighting Test")
    clock = pygame.time.Clock()

    # Create dartboard
    dartboard = Dartboard(128, 128)

    # Scale factor for display
    scale = 4

    # Test different sectors
    test_sectors = [0, 1, 2, 10, 20, 30, 40, 50, 60, 70, 80, 90]
    current_sector = 0
    highlight_duration = 60  # frames (1 second at 60 FPS)
    frame_count = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Manually cycle through sectors
                    current_sector = (current_sector + 1) % len(test_sectors)
                    dartboard.highlight_sector(test_sectors[current_sector])
                elif event.key == pygame.K_c:
                    # Clear highlight
                    dartboard.clear_highlight()
                elif event.key == pygame.K_1:
                    # Highlight sector 1 (double bull)
                    dartboard.highlight_sector(0)
                elif event.key == pygame.K_2:
                    # Highlight sector 2 (single bull)
                    dartboard.highlight_sector(1)
                elif event.key == pygame.K_3:
                    # Highlight a main sector (sector 20, inner single)
                    dartboard.highlight_sector(82)  # Sector 20, inner single
                elif event.key == pygame.K_4:
                    # Highlight a triple ring
                    dartboard.highlight_sector(83)  # Sector 20, triple ring
                elif event.key == pygame.K_5:
                    # Highlight a double ring
                    dartboard.highlight_sector(85)  # Sector 20, double ring

        # Auto-cycle through sectors for demo
        if frame_count % highlight_duration == 0:
            current_sector = (current_sector + 1) % len(test_sectors)
            dartboard.highlight_sector(test_sectors[current_sector])

        frame_count += 1

        # Clear screen
        screen.fill((50, 50, 50))

        # Scale and display dartboard
        scaled_surface = pygame.transform.scale(
            dartboard.surface, (128 * scale, 128 * scale)
        )
        screen.blit(scaled_surface, (50, 50))

        # Display instructions
        font = _get_font(24)
        instructions = [
            "Dartboard Sector Highlighting Demo",
            "",
            "Space: Cycle through test sectors",
            "C: Clear highlight",
            "1: Highlight double bull (50 points)",
            "2: Highlight single bull (25 points)",
            "3: Highlight sector 20 inner single",
            "4: Highlight sector 20 triple ring",
            "5: Highlight sector 20 double ring",
            "",
            f"Currently highlighting sector: {test_sectors[current_sector] if dartboard.highlighted_sector >= 0 else 'None'}",
        ]

        y_offset = 50
        for instruction in instructions:
            text_surface = font.render(instruction, False, (255, 255, 255))
            screen.blit(text_surface, (50, 128 * scale + y_offset))
            y_offset += 25

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
