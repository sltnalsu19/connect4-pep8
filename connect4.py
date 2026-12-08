"""Connect 4 - game engine, computer player (levels 1-3) and text interface.

Run the text version: python connect4.py
Run the graphical one: python connect4_gui.py
Compare pruning: python connect4.py --benchmark
"""
import math
import random
import sys
import time

ROWS, COLS = 6, 7
WIN_LENGTH = 4  # discs in a row needed to win
EMPTY, RED, BLUE = 0, 1, 2

# Columns 4,3,5,2,6,1,7 (1-based) -> centre first.
# Makes alpha-beta prune more.
COLUMN_ORDER = [3, 2, 4, 1, 5, 0, 6]

# (row step, col step). Row 0 is the TOP row, so "up-right" means row - 1.
DIRECTIONS = [
    (0, 1),   # horizontal
    (1, 0),   # vertical
    (-1, 1),  # diagonal / (bottom-left -> top-right)
    (1, 1),   # diagonal \ (top-left -> bottom-right)
]


def other(piece):
    """Return the opponent of `piece`."""
    return BLUE if piece == RED else RED


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
class Board:
    """6x7 grid. grid[row][col], row 0 = top.

    heights[col] = number of discs in the column.
    """

    def __init__(self):
        """Create an empty board."""
        self.grid = [[EMPTY] * COLS for _ in range(ROWS)]
        self.heights = [0] * COLS
        self.moves = 0  # discs on the board (for draw check)

    def can_play(self, col):
        """Return True if `col` exists and is not full."""
        return 0 <= col < COLS and self.heights[col] < ROWS

    def valid_moves(self):
        """Return playable columns, centre first."""
        return [c for c in COLUMN_ORDER if self.heights[c] < ROWS]

    def drop(self, col, piece):
        """Drop a disc; it lands on the lowest empty cell. Returns its row."""
        if not self.can_play(col):
            raise ValueError(f"column {col + 1} cannot be played")
        row = ROWS - 1 - self.heights[col]
        self.grid[row][col] = piece
        self.heights[col] += 1
        self.moves += 1
        return row

    def undo(self, col):
        """Remove the top disc of a column (used by the search)."""
        self.heights[col] -= 1
        self.grid[ROWS - 1 - self.heights[col]][col] = EMPTY
        self.moves -= 1

    def is_full(self):
        """Return True when every cell is taken."""
        return self.moves == ROWS * COLS  # 42 - no need to scan cells

    def _run(self, row, col, dr, dc, piece):
        """Count consecutive `piece` discs next to (row, col) in ONE direction.

        The bounds test stops the loop at the edge, so we never leave
        the grid.
        """
        n = 0
        row, col = row + dr, col + dc
        while (0 <= row < ROWS and 0 <= col < COLS
               and self.grid[row][col] == piece):
            n += 1
            row, col = row + dr, col + dc
        return n

    def check_win(self, row, col):
        """Did the disc at (row, col) complete four in a row?

        Only lines through the last disc can be new, so only those are
        checked. Each line is counted both ways (+d and -d), so a disc
        placed in the MIDDLE of a line is found too.
        """
        piece = self.grid[row][col]
        for dr, dc in DIRECTIONS:
            forward = self._run(row, col, dr, dc, piece)
            backward = self._run(row, col, -dr, -dc, piece)
            if 1 + forward + backward >= WIN_LENGTH:
                return True
        return False

    def winning_cells(self, row, col):
        """Cells of the winning line through (row, col), or []."""
        piece = self.grid[row][col]
        for dr, dc in DIRECTIONS:
            fwd = self._run(row, col, dr, dc, piece)
            back = self._run(row, col, -dr, -dc, piece)
            if 1 + fwd + back >= WIN_LENGTH:
                return [(row + k * dr, col + k * dc)
                        for k in range(-back, fwd + 1)]
        return []


class Game:
    """Turn handling on top of Board."""

    def __init__(self, first=RED):
        """Start a new game; `first` moves first."""
        self.board = Board()
        self.current = first
        self.winner = None
        self.draw = False
        self.win_cells = []

    @property
    def over(self):
        """Return True once someone won or the board is full."""
        return self.winner is not None or self.draw

    def play(self, col):
        """Drop the current player's disc and update the game state."""
        if self.over:
            raise ValueError("the game is over")
        row = self.board.drop(col, self.current)  # raises if column is full
        if self.board.check_win(row, col):  # 1) win first ...
            self.winner = self.current
            self.win_cells = self.board.winning_cells(row, col)
        elif self.board.is_full():  # 2) ... draw only afterwards
            self.draw = True
        else:
            self.current = other(self.current)
        return row


# ---------------------------------------------------------------------------
# Computer player
# ---------------------------------------------------------------------------
WIN_SCORE = 1_000_000
CENTER_WEIGHT = 3
THREE_SCORE = 5
TWO_SCORE = 2
BLOCK_SCORE = -4
CENTER_COL = COLS // 2


def easy_move(board):
    """Level 1: random legal column."""
    return random.choice(board.valid_moves())


def medium_move(board, me):
    """Level 2: win if possible, else block, else prefer the centre."""
    moves = board.valid_moves()
    for piece in (me, other(me)):  # my win first, then block
        for col in moves:
            row = board.drop(col, piece)
            won = board.check_win(row, col)
            board.undo(col)
            if won:
                return col
    closest = min(abs(c - CENTER_COL) for c in moves)
    return random.choice([c for c in moves if abs(c - CENTER_COL) == closest])


def score_window(window, me):
    """Heuristic value of four cells."""
    opp = other(me)
    mine = window.count(me)
    theirs = window.count(opp)
    empty = window.count(EMPTY)
    if mine == 3 and empty == 1:
        return THREE_SCORE
    if mine == 2 and empty == 2:
        return TWO_SCORE
    if theirs == 3 and empty == 1:
        return BLOCK_SCORE
    return 0


def iter_windows(grid):
    """Yield every run of WIN_LENGTH cells in all four directions."""
    last = WIN_LENGTH - 1
    for row in range(ROWS):
        for col in range(COLS):
            for d_row, d_col in DIRECTIONS:
                end_row, end_col = row + last * d_row, col + last * d_col
                if 0 <= end_row < ROWS and 0 <= end_col < COLS:
                    yield [grid[row + i * d_row][col + i * d_col]
                           for i in range(WIN_LENGTH)]


def evaluate(board, me):
    """Static evaluation from `me`'s point of view."""
    opp = other(me)
    centre = [board.grid[r][CENTER_COL] for r in range(ROWS)]
    score = CENTER_WEIGHT * (centre.count(me) - centre.count(opp))
    for window in iter_windows(board.grid):
        score += score_window(window, me)
    return score


class Stats:
    """Counter of positions visited by the search."""

    def __init__(self):
        """Start counting from zero."""
        self.nodes = 0  # positions visited


def minimax(board, depth, alpha, beta, maximizing, me, prune, stats):
    """Minimax with optional alpha-beta pruning.

    `me` maximises, the opponent minimises. A win found with more depth
    left is worth more (WIN_SCORE + depth), so faster wins are preferred.
    """
    stats.nodes += 1
    if board.is_full():
        return 0  # draw
    if depth == 0:
        return evaluate(board, me)
    if maximizing:
        return max_value(board, depth, alpha, beta, me, prune, stats)
    return min_value(board, depth, alpha, beta, me, prune, stats)


def max_value(board, depth, alpha, beta, me, prune, stats):
    """Best score `me` can reach; tries every column, centre first."""
    value = -math.inf
    for col in board.valid_moves():
        row = board.drop(col, me)
        if board.check_win(row, col):
            score = WIN_SCORE + depth
        else:
            score = minimax(board, depth - 1, alpha, beta, False, me,
                            prune, stats)
        board.undo(col)
        value = max(value, score)
        alpha = max(alpha, value)
        if prune and alpha >= beta:  # opponent will avoid this branch
            break
    return value


def min_value(board, depth, alpha, beta, me, prune, stats):
    """Worst score for `me`: the opponent picks the best reply."""
    value = math.inf
    for col in board.valid_moves():
        row = board.drop(col, other(me))
        if board.check_win(row, col):
            score = -(WIN_SCORE + depth)
        else:
            score = minimax(board, depth - 1, alpha, beta, True, me,
                            prune, stats)
        board.undo(col)
        value = min(value, score)
        beta = min(beta, value)
        if prune and alpha >= beta:  # we already have a better option
            break
    return value


def best_move(board, me, depth=4, prune=True, stats=None):
    """Level 3: returns (column, {column: score}, stats)."""
    stats = stats or Stats()
    alpha, best_col, best_score = -math.inf, None, -math.inf
    scores = {}
    for col in board.valid_moves():
        row = board.drop(col, me)
        if board.check_win(row, col):
            score = WIN_SCORE + depth
        else:
            score = minimax(board, depth - 1, alpha if prune else -math.inf,
                            math.inf, False, me, prune, stats)
        board.undo(col)
        scores[col] = score  # with pruning: bound, not exact
        if score > best_score:  # strict '>' keeps the centre-most
            best_score, best_col = score, col
        if prune:
            alpha = max(alpha, best_score)
    return best_col, scores, stats


class ComputerPlayer:
    """Computer opponent with three difficulty levels."""

    LEVELS = {1: "Easy", 2: "Medium", 3: "Hard"}

    def __init__(self, level=3, piece=BLUE, depth=4):
        """Set difficulty `level`, own `piece` and search `depth`."""
        self.level, self.piece, self.depth = level, piece, depth
        self.last_scores = {}

    def choose(self, board):
        """Return the column this player wants to play."""
        if self.level == 1:
            return easy_move(board)
        if self.level == 2:
            return medium_move(board, self.piece)
        col, self.last_scores, _ = best_move(board, self.piece, self.depth)
        return col


def compare_pruning(board, me, depth=4):
    """Positions visited with and without alpha-beta for the same position."""
    results = {}
    for prune in (True, False):
        start = time.perf_counter()
        col, _, stats = best_move(board, me, depth, prune)
        results[prune] = (col, stats.nodes, time.perf_counter() - start)
    return results


# ---------------------------------------------------------------------------
# Text interface
# ---------------------------------------------------------------------------
SYMBOLS = {
    EMPTY: ".",
    RED: "\033[91m\u25cf\033[0m",
    BLUE: "\033[94m\u25cf\033[0m",
}


def render(board):
    """Return the board as text, with column numbers underneath."""
    lines = [" ".join(SYMBOLS[cell] for cell in row) for row in board.grid]
    lines.append(" ".join(str(c + 1) for c in range(COLS)))
    return "\n".join(lines)


def ask(prompt, valid):
    """Keep asking until the answer is in `valid`; bad input never crashes."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in valid:
            return answer
        print("  Invalid input, try again.")


def choose_opponent():
    """Ask for the game mode; return a ComputerPlayer or None."""
    mode = ask("1) Two players  2) Play vs computer : ", {"1", "2"})
    if mode == "1":
        return None
    level = int(ask("Level  1) Easy  2) Medium  3) Hard : ",
                    {"1", "2", "3"}))
    return ComputerPlayer(level, BLUE)


def get_player_move(game, name):
    """Ask a human for a column (0-based); return None to quit."""
    valid = {str(c + 1) for c in range(COLS) if game.board.can_play(c)}
    answer = ask(f"{name}, column 1-{COLS} (q = quit): ", valid | {"q"})
    return None if answer == "q" else int(answer) - 1


def get_computer_move(computer, game, debug):
    """Let the computer choose a column and announce it."""
    col = computer.choose(game.board)
    print(f"Computer plays column {col + 1}")
    if debug and computer.last_scores:
        print("  scores:", dict(sorted(computer.last_scores.items())))
    return col


def text_game(debug=False):
    """Play one game in the terminal."""
    computer = choose_opponent()
    names = {RED: "Red", BLUE: "Blue"}
    game = Game()
    while not game.over:
        print("\n" + render(game.board))
        if computer and game.current == computer.piece:
            col = get_computer_move(computer, game, debug)
        else:
            col = get_player_move(game, names[game.current])
            if col is None:
                return
        game.play(col)
    print("\n" + render(game.board))
    print("Draw!" if game.draw else f"{names[game.winner]} wins!")


BENCHMARK_POSITIONS = (
    ("empty board", []),
    ("after 6 moves", [3, 3, 4, 2, 4, 4]),
)


def benchmark():
    """Print positions visited with and without pruning."""
    for label, setup in BENCHMARK_POSITIONS:
        board = Game().board
        piece = RED
        for col in setup:
            board.drop(col, piece)
            piece = other(piece)
        print(f"\n{label}, depth 4:")
        for prune, (col, nodes, secs) in compare_pruning(board, piece).items():
            print(f"  pruning={prune!s:5} column {col + 1} "
                  f"positions={nodes:>8}  {secs:.2f}s")


if __name__ == "__main__":
    try:
        if "--benchmark" in sys.argv:
            benchmark()
        else:
            text_game(debug="--debug" in sys.argv)
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")
