import time


class Player:
    def __init__(self, player_id, stage=None):
        self.player_id = player_id
        self.points = 0
        self.target_index = 1
        self.stage_timer = 0
        self.hit_count = 0
        self.stage_start_time = 0
        self.turn_start_time = 0
        self.total_stage_time = 0
        # Cumulative timing helpers
        self.cumulative_time_at_stage_start = 0
        self.stage_times = []  # list of per-stage elapsed times
        self.stage = stage

    def start_stage(self):
        """Reset player state for a new stage"""
        self.target_index = 1
        self.stage_timer = 0
        self.hit_count = 0
        self.stage_start_time = time.time()
        # Do NOT reset total_stage_time here; it should be cumulative across stages
        # Remember the cumulative time at the start of this stage to compute per-stage time on completion
        self.cumulative_time_at_stage_start = self.total_stage_time

    def finalize_stage(self):
        """Record per-stage elapsed time into history."""
        elapsed = max(0.0, self.total_stage_time - self.cumulative_time_at_stage_start)
        self.stage_times.append(elapsed)

    def start_turn(self):
        """Reset turn-specific state"""
        self.hit_count = 0
        self.turn_start_time = time.time()

    def hit_rectangle(self, rectangle_index):
        """Handle rectangle hit - returns True if hit was valid"""
        self.hit_count += 1
        print(f"Player hit count: {self.hit_count}")

        if rectangle_index == self.target_index:
            self.target_index += 1
            return True
        return False

    def is_stage_complete(self):
        """Check if player has hit all rectangles in current stage"""
        return self.target_index > (self.stage.level + 3) if self.stage else False

    def get_stage_time(self):
        """Get total time spent on current stage"""
        # Calculate total time including current turn
        current_turn_time = (
            time.time() - self.turn_start_time if self.turn_start_time > 0 else 0
        )
        total_time = self.total_stage_time + current_turn_time
        return total_time

    def end_turn(self):
        """Called when turn ends to accumulate total stage time"""
        if self.turn_start_time > 0:
            turn_duration = time.time() - self.turn_start_time
            self.total_stage_time += turn_duration
            print(
                f"DEBUG: Player {self.player_id} end_turn - turn_duration: {turn_duration:.2f}, new total_stage_time: {self.total_stage_time:.2f}"
            )
            self.turn_start_time = 0
