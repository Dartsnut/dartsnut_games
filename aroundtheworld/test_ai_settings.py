import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from settings_screen import SettingsScreen


def _press(screen, key):
    screen.handle_input(pygame.event.Event(pygame.KEYDOWN, key=key))


def test_ai_option_navigation_and_bounds():
    pygame.init()
    s = SettingsScreen()

    for _ in range(4):
        _press(s, pygame.K_DOWN)
    assert s.selected_option == 4

    assert s.get_ai_level() == 0
    _press(s, pygame.K_LEFT)
    assert s.get_ai_level() == 0

    for _ in range(25):
        _press(s, pygame.K_RIGHT)
    assert s.get_ai_level() == 18

    for _ in range(30):
        _press(s, pygame.K_LEFT)
    assert s.get_ai_level() == 0


def test_ai_setter_clamps_values():
    pygame.init()
    s = SettingsScreen()
    s.set_ai_level(-10)
    assert s.get_ai_level() == 0
    s.set_ai_level(99)
    assert s.get_ai_level() == 18


if __name__ == "__main__":
    test_ai_option_navigation_and_bounds()
    test_ai_setter_clamps_values()
    print("test_ai_settings passed")
