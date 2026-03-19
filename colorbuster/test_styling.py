import pygame
import sys
import random

# Add parent directory to path for imports
sys.path.append("..")
import mock_pixeldarts as pixeldarts

from rectangle import Rectangle
from constants import COLORS, get_font


def test_styling():
    """Test script to demonstrate rectangle styling with borders and sparkles"""
    pygame.init()
    screen = pygame.display.set_mode((400, 300))
    pygame.display.set_caption("ColorBuster Styling Test")
    clock = pygame.time.Clock()

    # Create rectangles with different colors
    rectangles = []
    x, y = 10, 10
    for i, color in enumerate(COLORS[:6]):  # Test first 6 colors
        rect = Rectangle(x, y, 50, 40, color)
        rect.set_index(i + 1)
        rectangles.append(rect)
        x += 60
        if x > 350:
            x = 10
            y += 50

    # Add some larger rectangles to show effects better
    large_rects = []
    for i in range(3):
        color = COLORS[i + 6] if i + 6 < len(COLORS) else COLORS[i]
        rect = Rectangle(10 + i * 120, 200, 100, 60, color)
        rect.set_index(10 + i)
        large_rects.append(rect)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        # Update rectangles
        for rect in rectangles + large_rects:
            rect.update()

        # Draw
        screen.fill((20, 20, 20))  # Dark background

        # Draw rectangles
        for rect in rectangles + large_rects:
            rect.draw(screen)

        # Draw info text
        font = get_font(24)
        info_text = font.render(
            "Border & Sparkle Test - Press ESC to exit", False, (255, 255, 255)
        )
        screen.blit(info_text, (10, 280))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    test_styling()
