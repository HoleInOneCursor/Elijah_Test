# Pygame Minesweeper

A small, playable Minesweeper game built with pygame.

## Features

- Left-click to reveal cells.
- Right-click to place or remove flags.
- Empty cells flood-fill to reveal connected safe areas.
- First click is safe.
- Win and loss states.
- Restart button, plus `R` as a keyboard shortcut.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python minesweeper.py
```

## Controls

- **Left click:** reveal a cell
- **Right click:** toggle a flag
- **Restart button:** start a new game
- **R:** start a new game
