"""Snake, built with Pygame.

Install:  pip install pygame-ce
Run:      python snake.py

Controls
  Arrow keys / WASD   move
  P                   pause
  Tab                 toggle the AI player
  R or Enter          restart after a game ends
  Esc                 quit
"""

import random
from collections import deque
from pathlib import Path

import pygame

# ---------- Settings ----------
CELL, COLS, ROWS = 25, 24, 20
BAR = 40  # height of the score bar
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + BAR

START_SPEED = 8  # moves per second
MAX_SPEED = 20
FOOD_PER_LEVEL = 4  # speed rises by 1 every this many points
FPS = 60

HIGH_SCORE_FILE = Path(__file__).with_name("snake_highscore.txt")

BACKGROUND = (128, 128, 128)
BAR_COLOUR = (35, 35, 35)
HEAD_COLOUR = (150, 240, 170)
BODY_COLOUR = (255, 255, 0)
FOOD_COLOUR = (220, 70, 70)
TEXT_COLOUR = (255, 165, 0) 

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)

KEYS = {
    pygame.K_UP: UP, pygame.K_w: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}
AI_KEY = pygame.K_TAB


# ---------- Game rules (no Pygame in this class) ----------
class Game:
    def __init__(self, cols=COLS, rows=ROWS):
        self.cols, self.rows = cols, rows
        self.reset()

    def reset(self):
        x, y = self.cols // 2, self.rows // 2
        self.snake = [(x, y), (x - 1, y), (x - 2, y)]  # head first
        self.direction = RIGHT
        self.turns = deque(maxlen=2)  # queued key presses
        self.score = 0
        self.state = "playing"  # "playing", "lost" or "won"
        self.food = self.spawn_food()

    @property
    def speed(self):
        return min(START_SPEED + self.score // FOOD_PER_LEVEL, MAX_SPEED)

    def spawn_food(self):
        """Pick a random free cell, or None if the board is full."""
        taken = set(self.snake)
        free = [(x, y) for x in range(self.cols) for y in range(self.rows)
                if (x, y) not in taken]
        return random.choice(free) if free else None

    def in_bounds(self, cell):
        return 0 <= cell[0] < self.cols and 0 <= cell[1] < self.rows

    def turn(self, new):
        """Queue a turn, ignoring repeats and reversals."""
        last = self.turns[-1] if self.turns else self.direction
        if new != last and new != (-last[0], -last[1]) and len(self.turns) < 2:
            self.turns.append(new)

    def step(self):
        """Advance the snake by one cell."""
        if self.state != "playing":
            return
        if self.turns:
            self.direction = self.turns.popleft()

        x, y = self.snake[0]
        head = (x + self.direction[0], y + self.direction[1])

        # The tail moves out of the way this turn, so it is safe to enter.
        if not self.in_bounds(head) or head in self.snake[:-1]:
            self.state = "lost"
            return

        self.snake.insert(0, head)
        if head == self.food:
            self.score += 1
            self.food = self.spawn_food()
            if self.food is None:
                self.state = "won"
        else:
            self.snake.pop()


# ---------- AI player ----------
def explore(game, start, blocked):
    """Breadth-first search. Maps each reachable cell to the one before it."""
    came_from = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for dx, dy in DIRECTIONS:
            nxt = (cell[0] + dx, cell[1] + dy)
            if nxt not in came_from and nxt not in blocked and game.in_bounds(nxt):
                came_from[nxt] = cell
                queue.append(nxt)
    return came_from


def ai_direction(game):
    """Take the shortest path to the food, or the roomiest move if blocked."""
    head = game.snake[0]
    blocked = set(game.snake[:-1])
    came_from = explore(game, head, blocked)

    if game.food in came_from:
        cell = game.food
        while came_from[cell] != head:
            cell = came_from[cell]
        return (cell[0] - head[0], cell[1] - head[1])

    best, best_space = game.direction, -1
    for dx, dy in DIRECTIONS:
        nxt = (head[0] + dx, head[1] + dy)
        if game.in_bounds(nxt) and nxt not in blocked:
            space = len(explore(game, nxt, blocked))
            if space > best_space:
                best, best_space = (dx, dy), space
    return best


# ---------- High score ----------
def load_high_score():
    try:
        return int(HIGH_SCORE_FILE.read_text())
    except (OSError, ValueError):
        return 0


def save_high_score(score):
    try:
        HIGH_SCORE_FILE.write_text(str(score))
    except OSError:
        pass  # the game still works if the file can't be written


# ---------- Drawing ----------
def draw_cell(screen, cell, colour):
    x, y = cell
    pygame.draw.rect(screen, colour,
                     (x * CELL, y * CELL + BAR, CELL - 1, CELL - 1), border_radius=5)


def draw_message(screen, big, small, title, subtitle):
    shade = pygame.Surface((WIDTH, HEIGHT - BAR), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 170))
    screen.blit(shade, (0, BAR))
    middle = BAR + (HEIGHT - BAR) // 2
    for font, text, y in ((big, title, middle - 25), (small, subtitle, middle + 25)):
        image = font.render(text, True, TEXT_COLOUR)
        screen.blit(image, image.get_rect(center=(WIDTH // 2, y)))


def draw(screen, big, small, game, high_score, ai_on, paused):
    screen.fill(BACKGROUND)
    pygame.draw.rect(screen, BAR_COLOUR, (0, 0, WIDTH, BAR))

    if game.food:
        draw_cell(screen, game.food, FOOD_COLOUR)
    for cell in game.snake[1:]:
        draw_cell(screen, cell, BODY_COLOUR)
    draw_cell(screen, game.snake[0], HEAD_COLOUR)

    left = small.render(f"Score: {game.score}   Best: {high_score}", True, TEXT_COLOUR)
    right = small.render(f"Speed: {game.speed}   AI: {'on' if ai_on else 'off'} (Tab)",
                         True, TEXT_COLOUR)
    screen.blit(left, left.get_rect(midleft=(10, BAR // 2)))
    screen.blit(right, right.get_rect(midright=(WIDTH - 10, BAR // 2)))

    if game.state == "lost":
        draw_message(screen, big, small, "Game Over! Womp Womp", "Press R to play again")
    elif game.state == "won":
        draw_message(screen, big, small, "You win!", "Press R to play again")
    elif paused:
        draw_message(screen, big, small, "Paused", "Press P to continue")
    pygame.display.flip()


# ---------- Main loop ----------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake")
    clock = pygame.time.Clock()
    big, small = pygame.font.Font(None, 64), pygame.font.Font(None, 28)

    game = Game()
    high_score = load_high_score()
    ai_on = ai_used = paused = False
    elapsed = 0  # milliseconds since the last move
    running = True

    while running:
        # 1. Input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == AI_KEY:
                    ai_on = not ai_on
                    game.turns.clear()
                elif game.state != "playing":
                    if event.key in (pygame.K_r, pygame.K_RETURN):
                        game.reset()
                        ai_used = paused = False
                        elapsed = 0
                elif event.key == pygame.K_p:
                    paused = not paused
                elif event.key in KEYS and not ai_on and not paused:
                    game.turn(KEYS[event.key])

        # 2. Update: drawing runs at 60 FPS, the snake moves at its own speed
        elapsed += clock.tick(FPS)
        if game.state != "playing" or paused:
            elapsed = 0
        elif elapsed >= 1000 / game.speed:
            elapsed = 0
            if ai_on:
                ai_used = True
                game.turn(ai_direction(game))
            game.step()
            # Games the AI has played in don't count towards the high score
            if game.score > high_score and not ai_used:
                high_score = game.score
                save_high_score(high_score)

        # 3. Draw
        draw(screen, big, small, game, high_score, ai_on, paused)

    pygame.quit()


if __name__ == "__main__":
    main()