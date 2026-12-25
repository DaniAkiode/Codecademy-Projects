"""Snake. Run with: python snake.py

Arrow keys / WASD: move    P or Space: pause    R or Enter: restart    Esc: quit
"""

import random
from collections import deque
from pathlib import Path

COLS, ROWS = 24, 20
CELL = 26
START_DELAY = 130  # ms per move; lower is faster
MIN_DELAY = 60
SPEEDUP = 2  # ms shaved off per food eaten
HIGH_SCORE_FILE = Path.home() / ".snake_highscore"

BG, GRID = "#14181f", "#1b212b"
BODY, HEAD, FOOD, TEXT = "#4cc38a", "#a6f0c6", "#ff6b57", "#e8ecf1"

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
KEYS = {
    "up": UP, "down": DOWN, "left": LEFT, "right": RIGHT,
    "w": UP, "s": DOWN, "a": LEFT, "d": RIGHT,
}


class Game:
    """The rules only: no drawing, so it can be tested without a window."""

    def __init__(self, cols=COLS, rows=ROWS):
        self.cols, self.rows = cols, rows
        x, y = cols // 2, rows // 2
        self.snake = deque([(x, y), (x - 1, y), (x - 2, y)])  # head first
        self.direction = RIGHT
        self.turns = deque()  # queued so quick double-turns aren't lost
        self.score = 0
        self.over = self.won = False
        self.food = self._place_food()

    def _place_food(self):
        taken = set(self.snake)
        free = [(x, y) for x in range(self.cols) for y in range(self.rows)
                if (x, y) not in taken]
        return random.choice(free) if free else None

    def turn(self, new):
        last = self.turns[-1] if self.turns else self.direction
        is_reverse = new == (-last[0], -last[1])
        if new != last and not is_reverse and len(self.turns) < 2:
            self.turns.append(new)

    def step(self):
        if self.over:
            return
        if self.turns:
            self.direction = self.turns.popleft()
        head = (self.snake[0][0] + self.direction[0],
                self.snake[0][1] + self.direction[1])
        eating = head == self.food

        # The tail moves away this turn unless we're growing.
        if not eating:
            self.snake.pop()

        in_bounds = 0 <= head[0] < self.cols and 0 <= head[1] < self.rows
        if not in_bounds or head in self.snake:
            self.over = True
            return

        self.snake.appendleft(head)
        if eating:
            self.score += 1
            self.food = self._place_food()
            if self.food is None:
                self.over = self.won = True


def load_high_score():
    try:
        return int(HIGH_SCORE_FILE.read_text())
    except (OSError, ValueError):
        return 0


def save_high_score(score):
    try:
        HIGH_SCORE_FILE.write_text(str(score))
    except OSError:
        pass  # not worth crashing over


class App:
    def __init__(self, root):
        import tkinter as tk

        self.root = root
        root.title("Snake")
        root.resizable(False, False)
        root.configure(bg=BG)
        self.label = tk.Label(root, bg=BG, fg=TEXT, font=("Helvetica", 14, "bold"), pady=8)
        self.label.pack()
        self.canvas = tk.Canvas(root, width=COLS * CELL, height=ROWS * CELL,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=12, pady=(0, 12))
        root.bind("<Key>", self.on_key)

        self.high = load_high_score()
        self.timer = None
        self.new_game()

    def new_game(self):
        if self.timer:
            self.root.after_cancel(self.timer)
        self.game = Game()
        self.started = self.paused = False
        self.draw()
        self.tick()

    def on_key(self, event):
        key = event.keysym.lower()
        if key == "escape":
            self.root.destroy()
        elif key == "r" or (key == "return" and self.game.over):
            self.new_game()
        elif key in ("p", "space") and self.started and not self.game.over:
            self.paused = not self.paused
            self.draw()
        elif key in KEYS and not self.paused:
            self.started = True
            self.game.turn(KEYS[key])

    def tick(self):
        if self.started and not self.paused:
            self.game.step()
            if self.game.score > self.high:
                self.high = self.game.score
                save_high_score(self.high)
            self.draw()
        if self.game.over:
            self.timer = None
            return
        delay = max(MIN_DELAY, START_DELAY - SPEEDUP * self.game.score)
        self.timer = self.root.after(delay, self.tick)

    def draw(self):
        c, g = self.canvas, self.game
        c.delete("all")
        for x in range(COLS):
            for y in range(ROWS):
                if (x + y) % 2:
                    c.create_rectangle(x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL,
                                       fill=GRID, width=0)
        if g.food:
            x, y = g.food
            c.create_oval(x * CELL + 4, y * CELL + 4, (x + 1) * CELL - 4, (y + 1) * CELL - 4,
                          fill=FOOD, width=0)
        for i, (x, y) in enumerate(g.snake):
            c.create_rectangle(x * CELL + 1, y * CELL + 1, (x + 1) * CELL - 1, (y + 1) * CELL - 1,
                               fill=BODY if i else HEAD, width=0)

        self.label.config(text=f"Score {g.score}     Best {self.high}")
        if g.over:
            self.message("You win!" if g.won else "Game over", "Press Enter to play again")
        elif self.paused:
            self.message("Paused", "Press P to continue")
        elif not self.started:
            self.message("Snake", "Press an arrow key or WASD to start")

    def message(self, title, subtitle):
        cx, cy = COLS * CELL // 2, ROWS * CELL // 2
        self.canvas.create_rectangle(cx - 190, cy - 55, cx + 190, cy + 50, fill=BG, outline=BODY)
        self.canvas.create_text(cx, cy - 18, text=title, fill=TEXT, font=("Helvetica", 24, "bold"))
        self.canvas.create_text(cx, cy + 20, text=subtitle, fill=TEXT, font=("Helvetica", 12))


if __name__ == "__main__":
    import tkinter as tk

    window = tk.Tk()
    App(window)
    window.mainloop()