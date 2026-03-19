import random
import sys

sys.path.append(".")

from constants import COLORS
from rectangle import Rectangle


class Stage:
    def __init__(self):
        self.rectangles = []
        self.rectangle_cache = []
        self.disappearing_rectangles = []
        self.setLevel(1)

    def setLevel(self, level):
        self.level = level
        count = level + 3
        midpoint = (random.randint(42, 86), random.randint(42, 86))
        self.rectangles = [
            Rectangle(0, 0, midpoint[0], midpoint[1], COLORS[0]),
            Rectangle(midpoint[0], 0, 128 - midpoint[0], midpoint[1], COLORS[1]),
            Rectangle(0, midpoint[1], midpoint[0], 128 - midpoint[1], COLORS[2]),
            Rectangle(
                midpoint[0],
                midpoint[1],
                128 - midpoint[0],
                128 - midpoint[1],
                COLORS[3],
            ),
        ]
        for _ in range(0, count - 4):
            biggest_rect = max(self.rectangles, key=lambda x: x.area())
            self.rectangles.remove(biggest_rect)
            random_point = biggest_rect.random_point()
            if random.random() < 0.5:
                self.rectangles.append(
                    Rectangle(
                        biggest_rect.rect.x,
                        biggest_rect.rect.y,
                        biggest_rect.rect.width,
                        random_point[1] - biggest_rect.rect.top,
                        COLORS[len(self.rectangles) % len(COLORS)],
                    )
                )
                self.rectangles.append(
                    Rectangle(
                        biggest_rect.rect.x,
                        random_point[1],
                        biggest_rect.rect.width,
                        biggest_rect.rect.bottom - random_point[1],
                        COLORS[(len(self.rectangles) + 1) % len(COLORS)],
                    )
                )
            else:
                self.rectangles.append(
                    Rectangle(
                        biggest_rect.rect.x,
                        biggest_rect.rect.y,
                        random_point[0] - biggest_rect.rect.left,
                        biggest_rect.rect.height,
                        COLORS[len(self.rectangles) % len(COLORS)],
                    )
                )
                self.rectangles.append(
                    Rectangle(
                        random_point[0],
                        biggest_rect.rect.y,
                        biggest_rect.rect.right - random_point[0],
                        biggest_rect.rect.height,
                        COLORS[(len(self.rectangles) + 1) % len(COLORS)],
                    )
                )
        indexes = list(range(1, count + 1))
        random.shuffle(indexes)
        for i in range(0, count):
            self.rectangles[i].set_index(indexes[i])
            self.rectangles[i].color = COLORS[i % len(COLORS)]
        self.rectangle_cache = self.rectangles.copy()

    def update(self):
        # Update active rectangles
        for rectangle in self.rectangles:
            rectangle.update()
        # Update disappearing rectangles; remove safely after completion
        for rectangle in list(self.disappearing_rectangles):
            rectangle.update()
            if rectangle.disappearing_progress >= 1.0:
                self.disappearing_rectangles.remove(rectangle)

    def draw(self, surface):
        for rectangle in self.rectangles:
            rectangle.draw(surface)
        for rectangle in self.disappearing_rectangles:
            rectangle.draw(surface)

    def remove_rectangle(self, rectangle):
        self.rectangles.remove(rectangle)
        rectangle.is_disappearing = True
        self.disappearing_rectangles.append(rectangle)

    def clear_stage(self):
        # Move all current rectangles to disappearing list without mutating during iteration
        if not self.rectangles:
            return
        to_clear = list(self.rectangles)
        # Clear active list in one step
        self.rectangles = []
        for rectangle in to_clear:
            if not rectangle.is_disappearing:
                rectangle.is_disappearing = True
                # Ensure disappear animation starts now
                if hasattr(rectangle, "_disappear_start_ms"):
                    rectangle._disappear_start_ms = None
                rectangle.disappearing_progress = getattr(rectangle, "disappearing_progress", 0.0)
            if rectangle not in self.disappearing_rectangles:
                self.disappearing_rectangles.append(rectangle)

    def clear_animation_complete(self):
        return len(self.disappearing_rectangles) == 0

    def repopulate_for_player(self, player):
        """Repopulate stage with rectangles based on player's progress"""
        for rectangle in self.rectangle_cache:
            if rectangle.index >= player.target_index:
                rect = Rectangle(
                    rectangle.rect.x,
                    rectangle.rect.y,
                    rectangle.rect.width,
                    rectangle.rect.height,
                    rectangle.color,
                )
                rect.set_index(rectangle.index)
                self.rectangles.append(rect)