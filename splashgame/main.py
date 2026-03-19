"""
Main entry point for the Splash Game.
"""
 
import pygame
from game import SplashGame


def main() -> None:
    """Main entry point for the game."""
    try:
        game = SplashGame()
        game.run()
    except KeyboardInterrupt:
        print("Game interrupted by user")
    # except Exception as e:
    #     print(f"Game error: {e}")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()