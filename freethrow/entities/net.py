"""Net drawing: follows basket. Net and basket are a group; net offset from basket is constant."""

import pygame

NET_OFFSET_Y = 28  # at scale 1.0: net center = basket_y + NET_OFFSET_Y


def draw_net(surf, net_img, basket_x, basket_y, basket_size, ghost_alpha=0):
    """Draw net in front of basket. Position and size scale with basket_size/100."""
    if net_img is None:
        return
    scale = basket_size / 100.0
    ny = basket_y + NET_OFFSET_Y * scale
    img = net_img
    if ghost_alpha > 0:
        img = img.copy()
        img.set_alpha(max(0, 255 - int(ghost_alpha * 2.55)))
    w, h = img.get_width(), img.get_height()
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    img = pygame.transform.scale(img, (nw, nh))
    dx = basket_x - nw // 2
    dy = ny - nh // 2
    surf.blit(img, (dx, dy))
