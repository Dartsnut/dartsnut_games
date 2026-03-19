"""Main entry point for the minigolf game."""

import os
from game import Game


def main():
    """Main entry point."""
    # Get base directory
    base_dir = os.path.dirname(__file__)
    
    # Get level path
    levels_dir = os.path.join(base_dir, "courses", "japan")
    level_path = os.path.join(levels_dir, "1.json")
    
    # Create and run game
    game = Game(base_dir, level_path)
    game.run()


if __name__ == "__main__":
    main()
