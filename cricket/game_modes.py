class GameMode:
    """Base class for different dart game modes"""

    def __init__(self):
        self.name = "Base Mode"
        self.target_score = 0

    def get_initial_scores(self):
        """Get initial scores for players"""
        return [self.target_score, self.target_score]

    def process_shot(self, score, player_scores, player):
        """Process a shot and return updated scores"""
        player_scores[player] -= score
        return player_scores

    def check_win_condition(self, player_scores, player):
        """Check if a player has won"""
        return player_scores[player] <= 0

    def get_display_text(self, player_scores, player):
        """Get text to display for current player"""
        return str(player_scores[player])


class CricketMode(GameMode):
    """Cricket game mode - hit 20, 19, 18, 17, 16, 15, and bullseye three times each"""

    def __init__(self):
        self.name = "Cricket"
        self.target_score = 0
        # Cricket targets: 20, 19, 18, 17, 16, 15, 25 (bullseye)
        self.cricket_targets = [20, 19, 18, 17, 16, 15, 25]
        self.hits_needed = 3

    def get_initial_scores(self):
        """Cricket doesn't use traditional scoring"""
        return [0, 0]

    def get_initial_hits(self):
        """Get initial hit counts for cricket targets"""
        return {target: 0 for target in self.cricket_targets}

    def process_shot(self, score, player_scores, player, player_hits):
        """Process cricket shot - track hits on targets"""
        # Handle bullseye scoring (25 = outer bull = 1 mark, 50 = inner bull = 2 marks)
        if score == 25:  # Outer bull
            base_number = 25
            marks = 1
        elif score == 50:  # Inner bull
            base_number = 25
            marks = 2
        elif score in self.cricket_targets:
            base_number = score
            marks = 1
        elif score in [t * 2 for t in self.cricket_targets]:  # Doubles
            base_number = score // 2
            marks = 2
        elif score in [t * 3 for t in self.cricket_targets]:  # Triples
            base_number = score // 3
            marks = 3
        else:
            return player_scores  # Not a cricket target

        # Add marks to the target
        if base_number not in player_hits[player]:
            player_hits[player][base_number] = 0
        player_hits[player][base_number] += marks

        # Award points only if:
        # 1. Player has MORE than 3 marks (i.e., 4th hit and beyond)
        # 2. Opponent has not closed this number yet
        if (
            player_hits[player][base_number] > self.hits_needed
            and player_hits[1 - player].get(base_number, 0) < self.hits_needed
        ):
            player_scores[player] += base_number

        return player_scores

    def check_win_condition(self, player_scores, player, player_hits, opponent_hits):
        """Check if player has won cricket (closed all numbers and has equal or higher score)"""
        try:
            # Check if current player has closed all numbers
            all_closed = all(
                player_hits.get(target, 0) >= self.hits_needed
                for target in self.cricket_targets
            )

            if all_closed:
                # Player has closed all numbers - check if they have equal or higher score
                return player_scores[player] >= player_scores[1 - player]

            return False
        except Exception:
            return False

    def get_display_text(self, player_scores, player, player_hits):
        """Get cricket display text showing hits and points"""
        hits_text = ""
        for target in self.cricket_targets:
            hits = player_hits[player][target]
            if hits >= self.hits_needed:
                hits_text += f"{target}:{hits} "
            else:
                hits_text += f"{target}:{hits}/{self.hits_needed} "
        return f"{hits_text} Pts:{player_scores[player]}"
