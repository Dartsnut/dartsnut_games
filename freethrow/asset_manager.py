"""Asset manager for loading Free Throw game assets. Images are used at native size."""

import os
import pygame


def load_all_assets(base_dir):
    """
    Load all game assets from assets/ and return a dict.
    Keys: start_1, game_bg, basket_red, basket_green, basket_blue, basket_yellow,
          net, ball, logo, flying_ball, gorilla, grandma, grandpa, trophy,
          player_1..player_9, panel, player_panel.
    Values: pygame.Surface or None if missing.
    """
    assets_dir = os.path.join(base_dir, "assets")
    out = {}

    # Stage
    for name, path in [("start_1", "start_1.png"), ("game_bg", "game_bg.png")]:
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[name] = pygame.image.load(p).convert_alpha()
        else:
            out[name] = None

    # Basket (0-3 for 1-4 players)
    for name, path in [
        ("basket_red", "basket_red.png"),
        ("basket_green", "basket_green.png"),
        ("basket_blue", "basket_blue.png"),
        ("basket_yellow", "basket_yellow.png"),
    ]:
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[name] = pygame.image.load(p).convert_alpha()
        else:
            out[name] = None

    # Net, ball, logo, flying_ball
    for key, path in [
        ("net", "net.png"),
        ("ball", "ball.png"),
        ("logo", "logo.png"),
        ("flying_ball", "flying_ball.png"),
    ]:
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[key] = pygame.image.load(p).convert_alpha()
        else:
            out[key] = None

    # Enemies
    for key, path in [("gorilla", "gorilla.png"), ("grandma", "grandma.png"), ("grandpa", "grandpa.png")]:
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[key] = pygame.image.load(p).convert_alpha()
        else:
            out[key] = None

    # Trophy
    p = os.path.join(assets_dir, "trophy.png")
    if os.path.exists(p):
        out["trophy"] = pygame.image.load(p).convert_alpha()
    else:
        out["trophy"] = None

    # Players 1-9 (for title selection)
    for i in range(1, 10):
        key = f"player_{i}"
        path = f"player_{i}.png"
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[key] = pygame.image.load(p).convert_alpha()
        else:
            out[key] = None

    # Panel
    for key, path in [("panel", "panel.png"), ("player_panel", "player_panel.png")]:
        p = os.path.join(assets_dir, path)
        if os.path.exists(p):
            out[key] = pygame.image.load(p).convert_alpha()
        else:
            out[key] = None

    return out


def get_basket_images(assets):
    """Return list [red, green, blue, yellow] for basket by var_current_player 0-3."""
    return [
        assets.get("basket_red"),
        assets.get("basket_green"),
        assets.get("basket_blue"),
        assets.get("basket_yellow"),
    ]
