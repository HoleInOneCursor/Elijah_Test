# Pygame Minesweeper

A playable Minesweeper game built with Python and pygame.

## Features

- Left-click a cell to reveal it.
- Right-click a hidden cell to add or remove a flag.
- Empty cells automatically flood fill to reveal connected safe space.
- Win and loss states are shown in the top bar.
- The first reveal is safe.
- Use the Restart button to start a fresh board at any time.

## Run locally

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the game:

   ```bash
   python minesweeper.py
   ```
