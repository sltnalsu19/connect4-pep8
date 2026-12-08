"""Connect 4 - graphical interface (tkinter, no extra installs).

Run: python connect4_gui.py
"""
import tkinter as tk

from connect4 import BLUE, COLS, RED, ROWS, ComputerPlayer, Game, other

FONT = "Helvetica"

# --- geometry (set by set_size() so the whole board fits on any screen) ----
CELL = 0
RADIUS = 0
PAD = 0
HEADROOM = 0
BOARD_W = 0
BOARD_H = 0
CANVAS_W = 0
CANVAS_H = 0
HOVER_Y = 0


def set_size(cell):
    global CELL, RADIUS, PAD, HEADROOM
    global BOARD_W, BOARD_H, CANVAS_W, CANVAS_H, HOVER_Y
    CELL = cell
    RADIUS = int(cell * 0.42)
    PAD = int(cell * 0.40)
    HEADROOM = int(cell * 1.15)
    BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
    CANVAS_W = BOARD_W + 2 * PAD
    CANVAS_H = HEADROOM + BOARD_H + PAD
    HOVER_Y = HEADROOM // 2 + 4


def fit_cell(root):
    """Largest cell size such that canvas + header + buttons fit the screen."""
    spare = 280  # score bar, status, buttons, title bar, taskbar
    by_height = (root.winfo_screenheight() - spare) / (1.15 + ROWS + 0.40)
    by_width = (root.winfo_screenwidth() - 80) / (COLS + 0.80)
    return int(max(44, min(90, by_height, by_width)))


# --- colours ---------------------------------------------------------------
BG = "#14162b"
BG_TOP, BG_BOTTOM = (20, 22, 48), (44, 24, 70)
BOARD, BOARD_EDGE, BOARD_SHADOW = "#2a3050", "#4b537d", "#090a16"
HOLE, HOLE_RIM = "#0d0f20", "#1c2040"
TEXT, MUTED = "#e8eaf6", "#8c92b8"
DISC = {
    RED: {"base": "#e63946", "dark": "#9d1423",
          "light": "#ff8a94", "text": "#ff6b76"},
    BLUE: {"base": "#2f80ed", "dark": "#15479e",
           "light": "#8cc0ff", "text": "#63a6ff"},
}


def cx(col):
    return PAD + col * CELL + CELL // 2


def cy(row):
    return HEADROOM + row * CELL + CELL // 2


def blend(c1, c2, t):
    return "#%02x%02x%02x" % tuple(
        int(a + (b - a) * t) for a, b in zip(c1, c2))


class FlatButton(tk.Label):
    """Label that behaves like a button (same look on Windows/macOS/Linux)."""

    def __init__(self, master, text, command,
                 bg="#2d3354", hover="#414a7a", width=24):
        super().__init__(master, text=text, bg=bg, fg=TEXT,
                         font=(FONT, 13, "bold"), padx=16, pady=10,
                         width=width, cursor="hand2")
        self._bg, self._hover = bg, hover
        self.bind("<Enter>", lambda e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))
        self.bind("<Button-1>", lambda e: command())


class App:
    def __init__(self, root):
        self.root = root
        root.title("Connect 4")
        root.configure(bg=BG)
        root.resizable(False, False)
        set_size(fit_cell(root))
        self.gen = 0  # bumps on new game/menu -> cancels old timers
        self.game = None
        self.mode = "pvp"
        self.ai = None
        self.starter = BLUE
        self.busy = False
        self.hover_col = None
        self.pulse_job = None
        self.scores = {RED: 0, BLUE: 0, "draw": 0}
        self._build_menu()
        self._build_game()
        for frame in (self.menu, self.game_frame):
            frame.grid(row=0, column=0, sticky="nsew")
        self.show_menu()

    # ------------------------------------------------------------------ menu
    def _build_menu(self):
        self.menu = tk.Frame(self.root, bg=BG)
        inner = tk.Frame(self.menu, bg=BG, padx=60, pady=40)
        inner.place(relx=0.5, rely=0.5, anchor="center")
        deco = tk.Canvas(inner, width=260, height=90, bg=BG,
                         highlightthickness=0)
        deco.pack()
        for i, piece in enumerate((RED, BLUE, RED, BLUE)):
            self._disc(deco, 35 + i * 63, 45, piece, 26, ())
        tk.Label(inner, text="CONNECT 4", bg=BG, fg=TEXT,
                 font=(FONT, 36, "bold")).pack(pady=(8, 0))
        tk.Label(inner, text="Choose a game mode", bg=BG, fg=MUTED,
                 font=(FONT, 12)).pack(pady=(0, 22))
        FlatButton(inner, "Two players",
                   lambda: self.start("pvp")).pack(pady=5)
        for level, name in ComputerPlayer.LEVELS.items():
            FlatButton(inner, f"vs Computer - {name}",
                       lambda lv=level: self.start("pvc", lv)).pack(pady=5)

    def _center(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
        x = max(0, (self.root.winfo_screenwidth() - w) // 2)
        y = max(0, (self.root.winfo_screenheight() - h) // 3)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def show_menu(self):
        self._cancel_timers()
        self.menu.tkraise()
        self._center()

    # ------------------------------------------------------------------ game
    def _build_game(self):
        self.game_frame = tk.Frame(self.root, bg=BG)
        top = tk.Frame(self.game_frame, bg=BG)
        top.pack(pady=(14, 0))
        self.score_labels = {}
        score_columns = ((RED, DISC[RED]["text"]),
                         ("draw", MUTED),
                         (BLUE, DISC[BLUE]["text"]))
        for key, color in score_columns:
            lbl = tk.Label(top, bg=BG, fg=color, font=(FONT, 13, "bold"),
                           width=14)
            lbl.pack(side="left", padx=4)
            self.score_labels[key] = lbl
        self.status = tk.Label(self.game_frame, bg=BG, fg=TEXT,
                               font=(FONT, 22, "bold"))
        self.status.pack(pady=(8, 0))
        self.canvas = tk.Canvas(self.game_frame, width=CANVAS_W,
                                height=CANVAS_H, highlightthickness=0, bg=BG)
        self.canvas.pack(pady=(4, 0))
        self._draw_background()
        self._draw_board()
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: self._set_hover(None))
        self.canvas.bind("<Button-1>", self.on_click)
        bottom = tk.Frame(self.game_frame, bg=BG)
        bottom.pack(pady=12)
        FlatButton(bottom, "New game", self.new_game,
                   width=14).pack(side="left", padx=6)
        FlatButton(bottom, "Menu", self.show_menu,
                   width=14).pack(side="left", padx=6)

    def _draw_background(self):
        for y in range(CANVAS_H):
            self.canvas.create_line(
                0, y, CANVAS_W, y,
                fill=blend(BG_TOP, BG_BOTTOM, y / CANVAS_H))

    @staticmethod
    def _rounded(canvas, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
               x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
               x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return canvas.create_polygon(pts, smooth=True, **kw)

    def _draw_board(self):
        c = self.canvas
        x1, y1 = PAD - 14, HEADROOM - 14
        x2, y2 = PAD + BOARD_W + 14, HEADROOM + BOARD_H + 14
        self._rounded(c, x1 + 6, y1 + 10, x2 + 6, y2 + 10, 30,
                      fill=BOARD_SHADOW)
        self._rounded(c, x1, y1, x2, y2, 30, fill=BOARD,
                      outline=BOARD_EDGE, width=3)
        for r in range(ROWS):
            for col in range(COLS):
                x, y = cx(col), cy(r)
                c.create_oval(x - RADIUS - 3, y - RADIUS - 3,
                              x + RADIUS + 3, y + RADIUS + 3,
                              fill=HOLE_RIM, outline="")
                c.create_oval(x - RADIUS, y - RADIUS,
                              x + RADIUS, y + RADIUS,
                              fill=HOLE, outline="")

    def _disc(self, canvas, x, y, piece, r, tags):
        col = DISC[piece]
        canvas.create_oval(x - r, y - r, x + r, y + r,
                           fill=col["dark"], outline="", tags=tags)
        canvas.create_oval(x - r + 3, y - r + 3, x + r - 3, y + r - 3,
                           fill=col["base"], outline="", tags=tags)
        canvas.create_oval(x - r * 0.62, y - r * 0.62,
                           x + r * 0.62, y + r * 0.62,
                           fill="", outline=col["dark"], width=2, tags=tags)
        canvas.create_oval(x - r * 0.62, y - r * 0.72,
                           x - r * 0.08, y - r * 0.38,
                           fill=col["light"], outline="", tags=tags)

    # ----------------------------------------------------------------- flow
    def start(self, mode, level=None):
        self.mode = mode
        self.ai = ComputerPlayer(level, BLUE) if mode == "pvc" else None
        self.scores = {RED: 0, BLUE: 0, "draw": 0}
        self.game = None
        self.starter = BLUE  # flipped to RED by new_game()
        self.game_frame.tkraise()
        self._center()
        self.new_game()

    def new_game(self):
        self._cancel_timers()
        if self.game is None or self.game.over:  # alternate who starts
            self.starter = other(self.starter)
        self.game = Game(first=self.starter)
        self.busy = False
        self.hover_col = None
        self.canvas.delete("disc", "win", "hover", "fall", "hint")
        self._update_scores()
        self._update_status()
        if self._computer_turn():
            self._schedule_computer(500)

    def _cancel_timers(self):
        self.gen += 1
        if self.pulse_job:
            self.root.after_cancel(self.pulse_job)
            self.pulse_job = None

    def _later(self, ms, fn):
        gen = self.gen
        return self.root.after(ms, lambda: fn() if gen == self.gen else None)

    def _computer_turn(self):
        return (self.mode == "pvc" and self.game is not None
                and not self.game.over and self.game.current == BLUE)

    def _name(self, piece):
        if self.mode == "pvc":
            return "You" if piece == RED else "Computer"
        return "Red" if piece == RED else "Blue"

    # ---------------------------------------------------------------- input
    def _col_at(self, x):
        col = (x - PAD) // CELL
        return col if 0 <= col < COLS else None

    def _can_input(self):
        return (self.game and not self.busy and not self.game.over
                and not self._computer_turn())

    def on_motion(self, event):
        self._set_hover(self._col_at(event.x) if self._can_input() else None)

    def _set_hover(self, col):
        if col == self.hover_col:
            return
        self.hover_col = col
        self.canvas.delete("hover")
        if col is not None and self.game.board.can_play(col):
            self._disc(self.canvas, cx(col), HOVER_Y, self.game.current,
                       RADIUS, ("hover",))

    def on_click(self, event):
        if self.game and self.game.over and not self.busy:
            self.new_game()  # a click on the board starts the next game
            return
        if not self._can_input():
            return
        col = self._col_at(event.x)
        if col is None:
            return
        if not self.game.board.can_play(col):
            self._set_status("That column is full", "#ffd166")
            self._later(900, self._update_status)
            return
        self.drop(col)

    # ------------------------------------------------------------ move/anim
    def drop(self, col):
        self.busy = True
        self.hover_col = None
        self.canvas.delete("hover")
        piece = self.game.current
        row = ROWS - 1 - self.game.board.heights[col]
        self._animate_fall(col, row, piece, lambda: self._finish_move(col))

    def _animate_fall(self, col, row, piece, done):
        x, target = cx(col), cy(row)
        state = {"y": float(HOVER_Y), "vy": 0.0, "bounced": False}
        self._disc(self.canvas, x, HOVER_Y, piece, RADIUS, ("fall",))

        def step():
            state["vy"] += 1.7 * CELL / 84
            ny = state["y"] + state["vy"]
            if ny >= target:
                self.canvas.move("fall", 0, target - state["y"])
                state["y"] = target
                if not state["bounced"] and state["vy"] > 6:
                    state["vy"] *= -0.28
                    state["bounced"] = True
                    self._later(16, step)
                else:
                    done()
                return
            self.canvas.move("fall", 0, ny - state["y"])
            state["y"] = ny
            self._later(16, step)

        step()

    def _finish_move(self, col):
        self.game.play(col)
        self.canvas.delete("fall")
        self._redraw_discs()
        if self.game.over:
            self.busy = False
            self._end_game()
            return
        self._update_status()
        if self._computer_turn():
            self._schedule_computer(250)
        else:
            self.busy = False
            self._refresh_hover()

    def _schedule_computer(self, delay):
        self.busy = True
        self._set_status("Computer is thinking...", DISC[BLUE]["text"])
        self._later(delay, self._computer_move)

    def _computer_move(self):
        self.root.update_idletasks()
        self.drop(self.ai.choose(self.game.board))

    def _refresh_hover(self):
        x = self.canvas.winfo_pointerx() - self.canvas.winfo_rootx()
        y = self.canvas.winfo_pointery() - self.canvas.winfo_rooty()
        if 0 <= x < CANVAS_W and 0 <= y < CANVAS_H:
            self._set_hover(self._col_at(x))

    def _redraw_discs(self):
        self.canvas.delete("disc")
        for r in range(ROWS):
            for c in range(COLS):
                piece = self.game.board.grid[r][c]
                if piece:
                    self._disc(self.canvas, cx(c), cy(r), piece, RADIUS,
                               ("disc",))

    # ----------------------------------------------------------- end/status
    def _end_game(self):
        g = self.game
        if g.winner:
            self.scores[g.winner] += 1
            verb = "win!" if self._name(g.winner) == "You" else "wins!"
            self._set_status(f"{self._name(g.winner)} {verb}",
                             DISC[g.winner]["text"])
            for r, c in g.win_cells:
                x, y = cx(c), cy(r)
                self.canvas.create_oval(
                    x - RADIUS - 5, y - RADIUS - 5,
                    x + RADIUS + 5, y + RADIUS + 5,
                    outline="#ffffff", width=5, tags=("win",))
            self._pulse(True)
        else:
            self.scores["draw"] += 1
            self._set_status("It's a draw!", TEXT)
        self.canvas.create_text(
            CANVAS_W // 2, HEADROOM // 2, text="Click to play again",
            fill=MUTED, font=(FONT, 16, "bold"), tags=("hint",))
        self._update_scores()

    def _pulse(self, bright):
        color = "#ffffff" if bright else "#ffd166"
        self.canvas.itemconfigure("win", outline=color)
        self.pulse_job = self.root.after(450, lambda: self._pulse(not bright))

    def _update_scores(self):
        labels, scores = self.score_labels, self.scores
        labels[RED].config(text=f"{self._name(RED)}: {scores[RED]}")
        labels[BLUE].config(text=f"{self._name(BLUE)}: {scores[BLUE]}")
        labels["draw"].config(text=f"Draws: {scores['draw']}")

    def _set_status(self, text, color=TEXT):
        self.status.config(text=text, fg=color)

    def _update_status(self):
        if self.game.over:
            return
        piece = self.game.current
        if self.mode == "pvc":
            text = "Your turn" if piece == RED else "Computer's turn"
        else:
            text = f"{self._name(piece)}'s turn"
        self._set_status(text, DISC[piece]["text"])


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
