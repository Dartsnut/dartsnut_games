
This is a game designed for Dartsnut boards. Which has a impact sensitive screen with 128x128 pixels, and a regular screen with 64x32 pixels. It also has four direction keys and a b buttons.
The main idea of the game is for two players to compete against each other on how fast one can hit all the colored rectangles on screen.

# Rules
1. When trying to hit rectangles, player must hit in orders of the rectangle index as displayed in center of each rectangle
2. On each stage, a random rectangle layout will be generated, given rules:
    1. stage 1 will have 4 rectangles, stage 2 will have 5, all the way up to stage 9 with 10 rectangles
    2. we generate rectangles by selecting a random point in the center of the screen, with x range in (32, 96), y range in (32, 96), then use this point (named c) to generate four rectangles (topleft, c), (topright, c), (c, bottomleft), (c, bottomright)
    3. for extra rectangles, we find the biggest rectangle currently on screen, and split it in half either vertical or horiztonal. repeat this process untill we have required numbers of rectangles
3. Each player will compete on the same layout in any given stage
4. Each player have extactly three hit chances in any given turn. Anytime when screen reads a dart hit, it will count as a hit for player, i.e. doesn't matter if player hit the correct rectangle or not
5. When a turn is over, game will stop timer for current player, wait for next player to hit "A" button, load correct layout for next player (with correct position, index and progress or next player), then wait for three seconds until timer starts again.
6. When any stage starts, it will wait for player 1 to press "A" button, and wait for three seconds until timer starts.
7. Stage will be consider complete when both players cleared all their rectangels. A stage winner (player with less time consumed) will be displayed for ten seconds and then next stage displayed.
8. Stage winner gets 1 point, which will be displayed in the regular screen at all times during the game play.
9. When Stage 9 completes. Game is complete and the final winner (player with most points) gets displayed on the screen. Player can hit "A" to go back to main screen.

# Class structure
1. player class, contains player's current point, target index of rectangle for current stage, and timer for current stage
2. rectangle class, contains coordinates for drawing itself, its index and color
3. stage class, contains the current level, and a list of 4 to 10 rectangles depending on the stage level.
4. game class, contains a stage, a list of players, and current player and current game state

# animation and rendering
1. each class should handle their own rendering and animation