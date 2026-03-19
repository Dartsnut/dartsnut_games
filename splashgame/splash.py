"""
Animated splash effects for the Splash Game.
"""

from typing import List


class AnimatedSplash:
    """Manages animated splash effects that appear one by one."""
    
    def __init__(self, x: int, y: int, color_index: int, splash_grids: List[List[int]], delay: float) -> None:
        self.x = x
        self.y = y
        self.color_index = color_index
        self.splash_grids = splash_grids
        self.delay = delay
        self.time_remaining = delay
        self.active = True
        self.applied = False
    
    def update(self, dt: float) -> bool:
        """Update animation timing. Returns True if splash should be applied."""
        if not self.active:
            return False
        
        self.time_remaining -= dt
        if self.time_remaining <= 0 and not self.applied:
            self.applied = True
            return True
        
        return False
    
    def is_ready(self) -> bool:
        """Check if this splash is ready to be applied."""
        return self.applied
