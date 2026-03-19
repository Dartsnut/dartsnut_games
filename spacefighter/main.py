import pygame
import sys
from game import Game

# Initialize pygame
pygame.init()

# Run the game
if __name__ == "__main__":
    game = Game()
    game.run()

    # Clean up
    pygame.quit()
    sys.exit()
