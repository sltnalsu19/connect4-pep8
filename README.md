# Connect 4 (PEP 8 refactor)

A Connect 4 game in Python with a text interface, a graphical interface
and a computer opponent. This repository shows the same game before and
after a PEP 8 clean-up.

## Files

| File | Description |
| --- | --- |
| `connect4_original.py` | The original code, unchanged |
| `connect4.py` | The refactored, PEP 8 compliant code |
| `lint_before.txt` | Linter output for the original file |
| `lint_after.txt` | Linter output for the refactored file (empty) |
| `REFLECTION.md` | Written reflection on the refactoring |
| `connect4_gui.py` | Graphical interface (tkinter), uses `connect4.py` |
| `test_connect4.py` | Unit tests for the game and the computer player |

## Features

- Two players on one computer, or play against the computer.
- Three computer levels: Easy (random), Medium (wins and blocks) and
  Hard (minimax search with alpha-beta pruning).
- Text interface and graphical interface.

## Requirements

Python 3.8 or newer. No extra packages are needed, because `tkinter`
comes with Python.

## How to run

Open a terminal in the project folder and run one of these commands:

```
python3 connect4.py          # text version
python3 connect4_gui.py      # graphical version
python3 connect4.py --benchmark   # compare search with and without pruning
python3 -m unittest -v test_connect4   # run the tests
```

In the text version, type a column number from 1 to 7 and press Enter.
Type `q` to quit.

## Checking the style

```
pip install flake8
flake8 connect4.py
```

The command prints nothing when the code follows PEP 8.
