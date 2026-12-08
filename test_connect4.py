"""Run with: python -m unittest -v test_connect4"""
import unittest

from connect4 import (BLUE, RED, ROWS, COLS, WIN_SCORE, Board, Game,
                      best_move, compare_pruning, easy_move, medium_move)

DRAW_SEQUENCE = [
    4, 3, 6, 0, 1, 4, 5, 5, 1, 1, 5, 0, 1, 6, 0, 1, 5, 5, 1, 0, 4, 6,
    3, 2, 6, 6, 0, 4, 6, 5, 2, 0, 4, 2, 4, 2, 2, 2, 3, 3, 3, 3,
]


def board_from(*rows):
    """Build a Board from 6 strings of 7 chars: '.', 'R', 'B' (top first)."""
    b = Board()
    symbol = {".": 0, "R": RED, "B": BLUE}
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            b.grid[r][c] = symbol[ch]
            if ch != ".":
                b.heights[c] += 1
                b.moves += 1
    return b


def put(board, cells, piece):
    for r, c in cells:
        board.grid[r][c] = piece


class WinTests(unittest.TestCase):
    def test_horizontal(self):
        g = Game()
        for col in [0, 0, 1, 1, 2, 2, 3]:
            g.play(col)
        self.assertEqual(g.winner, RED)

    def test_vertical(self):
        g = Game()
        for col in [0, 1, 0, 1, 0, 1, 0]:
            g.play(col)
        self.assertEqual(g.winner, RED)

    def test_diagonal_up_right(self):
        b = Board()
        put(b, [(5, 0), (4, 1), (3, 2), (2, 3)], RED)
        self.assertTrue(b.check_win(2, 3))

    def test_diagonal_down_right(self):
        b = Board()
        put(b, [(1, 1), (2, 2), (3, 3), (4, 4)], BLUE)
        self.assertTrue(b.check_win(1, 1))
        self.assertTrue(b.check_win(4, 4))

    def test_last_disc_in_the_middle_of_the_line(self):
        b = Board()
        put(b, [(5, 0), (5, 1), (5, 3)], RED)
        put(b, [(5, 2)], RED)  # fills the gap
        self.assertTrue(b.check_win(5, 2))

    def test_three_at_the_edge_is_not_a_win(self):
        b = Board()
        put(b, [(5, 4), (5, 5), (5, 6)], RED)
        # no wrap-around, no index error
        self.assertFalse(b.check_win(5, 6))

    def test_draw_detected_by_move_count(self):
        g = Game()
        for col in DRAW_SEQUENCE:
            self.assertFalse(g.over)
            g.play(col)
        self.assertTrue(g.draw)
        self.assertIsNone(g.winner)
        self.assertEqual(g.board.moves, ROWS * COLS)

    def test_full_column_and_finished_game_are_rejected(self):
        g = Game()
        for _ in range(ROWS):
            g.board.drop(0, RED)
        with self.assertRaises(ValueError):
            g.play(0)
        with self.assertRaises(ValueError):
            g.play(99)

    def test_disc_falls_to_lowest_empty_cell_and_undo_restores(self):
        b = Board()
        self.assertEqual(b.drop(2, RED), ROWS - 1)
        self.assertEqual(b.drop(2, BLUE), ROWS - 2)
        b.undo(2)
        self.assertEqual(b.heights[2], 1)
        self.assertEqual(b.moves, 1)


class ComputerTests(unittest.TestCase):
    def test_easy_returns_legal_column(self):
        b = board_from("BBBRRR.", "RRRBBB.", "BBBRRR.",
                       "RRRBBB.", "BBBRRR.", "RRRBBB.")
        self.assertEqual(easy_move(b), 6)  # the only column left

    def test_medium_takes_winning_move(self):
        b = board_from(".......", ".......", ".......",
                       ".......", "RR.....", "BBB.R..")
        self.assertEqual(medium_move(b, BLUE), 3)

    def test_medium_blocks_opponent(self):
        b = board_from(".......", ".......", ".......",
                       ".......", ".......", "RRR.B.B")
        self.assertEqual(medium_move(b, BLUE), 3)

    def test_medium_prefers_centre_on_empty_board(self):
        self.assertEqual(medium_move(Board(), RED), 3)

    def test_hard_takes_win_and_blocks(self):
        win = board_from(".......", ".......", ".......",
                         ".......", "RR.....", "BBB.R..")
        self.assertEqual(best_move(win, BLUE, 4)[0], 3)
        block = board_from(".......", ".......", ".......",
                           ".......", ".......", "RRR.B.B")
        self.assertEqual(best_move(block, BLUE, 4)[0], 3)

    def test_hard_scores_immediate_win_highest(self):
        # BLUE has three stacked in column 0: playing there wins at once,
        # and the win is scored WIN_SCORE + depth (the "faster = better"
        # bonus).
        b = board_from(".......", ".......", ".......",
                       "B......", "B......", "B..R.R.")
        col, scores, _ = best_move(b, BLUE, 4)
        self.assertEqual(col, 0)
        self.assertEqual(scores[0], WIN_SCORE + 4)

    def test_pruning_same_move_fewer_positions(self):
        b = Board()
        for col in [3, 3, 4, 2]:
            b.drop(col, RED if b.moves % 2 == 0 else BLUE)
        result = compare_pruning(b, RED, depth=4)
        self.assertEqual(result[True][0], result[False][0])
        self.assertLess(result[True][1], result[False][1])

    def test_search_leaves_board_unchanged(self):
        b = Board()
        b.drop(3, RED)
        before = ([row[:] for row in b.grid], b.heights[:], b.moves)
        best_move(b, BLUE, 4)
        after = ([row[:] for row in b.grid], b.heights[:], b.moves)
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
