"""A small playable Minesweeper game built with pygame."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import os
import random
from typing import Iterable

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame


ROWS = 16
COLS = 16
MINES = 40
CELL_SIZE = 32
HEADER_HEIGHT = 96
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = HEADER_HEIGHT + ROWS * CELL_SIZE
FPS = 60

BACKGROUND = (29, 34, 43)
PANEL = (42, 49, 63)
GRID_LINE = (80, 88, 105)
HIDDEN = (88, 104, 125)
HIDDEN_HOVER = (103, 121, 145)
REVEALED = (183, 190, 201)
REVEALED_ALT = (170, 178, 190)
MINE_RED = (210, 64, 76)
FLAG_RED = (231, 76, 60)
FLAG_POLE = (45, 52, 64)
TEXT = (238, 241, 245)
TEXT_DARK = (37, 43, 53)
BUTTON = (79, 126, 201)
BUTTON_HOVER = (96, 145, 222)
BUTTON_TEXT = (255, 255, 255)

NUMBER_COLORS = {
    1: (25, 86, 196),
    2: (41, 140, 76),
    3: (196, 54, 54),
    4: (84, 52, 166),
    5: (132, 60, 34),
    6: (32, 134, 145),
    7: (34, 34, 34),
    8: (94, 94, 94),
}


class GameStatus:
    """String constants for the current game state."""

    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


@dataclass
class Cell:
    """State tracked for each square on the board."""

    has_mine: bool = False
    is_revealed: bool = False
    is_flagged: bool = False
    neighbor_mines: int = 0


class MinesweeperBoard:
    """Minesweeper rules and board state independent of pygame drawing."""

    def __init__(
        self,
        rows: int = ROWS,
        cols: int = COLS,
        mine_count: int = MINES,
        rng: random.Random | None = None,
        mine_positions: Iterable[tuple[int, int]] | None = None,
    ) -> None:
        if rows <= 0 or cols <= 0:
            raise ValueError("rows and cols must be positive")
        if mine_count < 0:
            raise ValueError("mine_count cannot be negative")
        if mine_positions is None and mine_count >= rows * cols:
            raise ValueError("mine_count must be smaller than the number of cells")

        self.rows = rows
        self.cols = cols
        self.mine_count = mine_count
        self._rng = rng or random.Random()
        self.cells: list[list[Cell]] = []
        self.status = GameStatus.PLAYING
        self.revealed_safe_cells = 0
        self.reset(mine_positions=mine_positions)

    @property
    def flag_count(self) -> int:
        return sum(cell.is_flagged for row in self.cells for cell in row)

    @property
    def safe_cell_count(self) -> int:
        return self.rows * self.cols - self.mine_count

    def reset(self, mine_positions: Iterable[tuple[int, int]] | None = None) -> None:
        self.cells = [[Cell() for _ in range(self.cols)] for _ in range(self.rows)]
        self.status = GameStatus.PLAYING
        self.revealed_safe_cells = 0
        self._place_mines(mine_positions)
        self._compute_neighbor_counts()

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.rows and 0 <= col < self.cols

    def neighbors(self, row: int, col: int) -> Iterable[tuple[int, int]]:
        for row_delta in (-1, 0, 1):
            for col_delta in (-1, 0, 1):
                if row_delta == 0 and col_delta == 0:
                    continue
                next_row = row + row_delta
                next_col = col + col_delta
                if self.in_bounds(next_row, next_col):
                    yield next_row, next_col

    def toggle_flag(self, row: int, col: int) -> None:
        if self.status != GameStatus.PLAYING or not self.in_bounds(row, col):
            return

        cell = self.cells[row][col]
        if not cell.is_revealed:
            cell.is_flagged = not cell.is_flagged

    def reveal(self, row: int, col: int) -> list[tuple[int, int]]:
        """Reveal a cell and return the coordinates newly revealed."""
        if self.status != GameStatus.PLAYING or not self.in_bounds(row, col):
            return []

        cell = self.cells[row][col]
        if cell.is_revealed or cell.is_flagged:
            return []

        if cell.has_mine:
            cell.is_revealed = True
            self.status = GameStatus.LOST
            self._reveal_all_mines()
            return [(row, col)]

        if cell.neighbor_mines == 0:
            revealed = self._flood_reveal(row, col)
        else:
            cell.is_revealed = True
            self.revealed_safe_cells += 1
            revealed = [(row, col)]

        self._check_win()
        return revealed

    def _place_mines(
        self, mine_positions: Iterable[tuple[int, int]] | None = None
    ) -> None:
        if mine_positions is None:
            positions = self._rng.sample(
                [(row, col) for row in range(self.rows) for col in range(self.cols)],
                self.mine_count,
            )
        else:
            positions = list(mine_positions)
            if len(set(positions)) != len(positions):
                raise ValueError("mine_positions cannot contain duplicates")
            self.mine_count = len(positions)

        for row, col in positions:
            if not self.in_bounds(row, col):
                raise ValueError("mine position out of bounds")
            self.cells[row][col].has_mine = True

    def _compute_neighbor_counts(self) -> None:
        for row in range(self.rows):
            for col in range(self.cols):
                self.cells[row][col].neighbor_mines = sum(
                    self.cells[neighbor_row][neighbor_col].has_mine
                    for neighbor_row, neighbor_col in self.neighbors(row, col)
                )

    def _flood_reveal(self, start_row: int, start_col: int) -> list[tuple[int, int]]:
        revealed: list[tuple[int, int]] = []
        queue: deque[tuple[int, int]] = deque([(start_row, start_col)])

        while queue:
            row, col = queue.popleft()
            cell = self.cells[row][col]
            if cell.is_revealed or cell.is_flagged or cell.has_mine:
                continue

            cell.is_revealed = True
            self.revealed_safe_cells += 1
            revealed.append((row, col))

            if cell.neighbor_mines != 0:
                continue

            for neighbor_row, neighbor_col in self.neighbors(row, col):
                neighbor = self.cells[neighbor_row][neighbor_col]
                if not neighbor.is_revealed and not neighbor.is_flagged:
                    queue.append((neighbor_row, neighbor_col))

        return revealed

    def _reveal_all_mines(self) -> None:
        for row in self.cells:
            for cell in row:
                if cell.has_mine:
                    cell.is_revealed = True

    def _check_win(self) -> None:
        if self.revealed_safe_cells == self.safe_cell_count:
            self.status = GameStatus.WON
            for row in self.cells:
                for cell in row:
                    if cell.has_mine:
                        cell.is_flagged = True


class MinesweeperGame:
    """Pygame UI for the Minesweeper board."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Minesweeper")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.board = MinesweeperBoard()
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)
        self.large_font = pygame.font.Font(None, 38)
        self.restart_rect = pygame.Rect(0, 0, 142, 42)
        self.restart_rect.center = (WINDOW_WIDTH // 2, 48)
        self.running = True

    def run(self) -> None:
        while self.running:
            self._handle_events()
            self._draw()
            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.board.reset()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse(event.pos, event.button)

    def _handle_mouse(self, pos: tuple[int, int], button: int) -> None:
        if self.restart_rect.collidepoint(pos):
            self.board.reset()
            return

        row_col = self._cell_from_pos(pos)
        if row_col is None:
            return

        row, col = row_col
        if button == 1:
            self.board.reveal(row, col)
        elif button == 3:
            self.board.toggle_flag(row, col)

    def _cell_from_pos(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        x, y = pos
        if y < HEADER_HEIGHT:
            return None

        col = x // CELL_SIZE
        row = (y - HEADER_HEIGHT) // CELL_SIZE
        if self.board.in_bounds(row, col):
            return row, col
        return None

    def _draw(self) -> None:
        self.screen.fill(BACKGROUND)
        self._draw_header()
        self._draw_board()

    def _draw_header(self) -> None:
        pygame.draw.rect(self.screen, PANEL, (0, 0, WINDOW_WIDTH, HEADER_HEIGHT))

        title = self.large_font.render("Minesweeper", True, TEXT)
        title_rect = title.get_rect(midleft=(18, 31))
        self.screen.blit(title, title_rect)

        remaining = max(0, self.board.mine_count - self.board.flag_count)
        mines_text = self.font.render(f"Mines: {remaining}", True, TEXT)
        self.screen.blit(mines_text, (18, 58))

        if self.board.status == GameStatus.WON:
            message = "You win!"
            color = (116, 210, 132)
        elif self.board.status == GameStatus.LOST:
            message = "Game over"
            color = (255, 128, 128)
        else:
            message = "Left-click reveal | Right-click flag | R restart"
            color = TEXT

        status = self.small_font.render(message, True, color)
        status_rect = status.get_rect(midright=(WINDOW_WIDTH - 18, 69))
        self.screen.blit(status, status_rect)

        mouse_pos = pygame.mouse.get_pos()
        button_color = BUTTON_HOVER if self.restart_rect.collidepoint(mouse_pos) else BUTTON
        pygame.draw.rect(self.screen, button_color, self.restart_rect, border_radius=8)
        pygame.draw.rect(self.screen, (35, 67, 120), self.restart_rect, 2, border_radius=8)
        restart = self.font.render("Restart", True, BUTTON_TEXT)
        self.screen.blit(restart, restart.get_rect(center=self.restart_rect.center))

    def _draw_board(self) -> None:
        mouse_row_col = self._cell_from_pos(pygame.mouse.get_pos())

        for row in range(self.board.rows):
            for col in range(self.board.cols):
                rect = pygame.Rect(
                    col * CELL_SIZE,
                    HEADER_HEIGHT + row * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                cell = self.board.cells[row][col]
                is_hovered = mouse_row_col == (row, col)
                self._draw_cell(rect, cell, row, col, is_hovered)

    def _draw_cell(
        self, rect: pygame.Rect, cell: Cell, row: int, col: int, is_hovered: bool
    ) -> None:
        if cell.is_revealed:
            base = REVEALED if (row + col) % 2 == 0 else REVEALED_ALT
            pygame.draw.rect(self.screen, base, rect)
            if cell.has_mine:
                self._draw_mine(rect)
            elif cell.neighbor_mines > 0:
                number_color = NUMBER_COLORS[cell.neighbor_mines]
                number = self.font.render(str(cell.neighbor_mines), True, number_color)
                self.screen.blit(number, number.get_rect(center=rect.center))
        else:
            color = HIDDEN_HOVER if is_hovered and self.board.status == GameStatus.PLAYING else HIDDEN
            pygame.draw.rect(self.screen, color, rect)
            if cell.is_flagged:
                self._draw_flag(rect)

        pygame.draw.rect(self.screen, GRID_LINE, rect, 1)

    def _draw_mine(self, rect: pygame.Rect) -> None:
        center = rect.center
        pygame.draw.circle(self.screen, MINE_RED, center, CELL_SIZE // 4)
        pygame.draw.circle(self.screen, (80, 24, 31), center, CELL_SIZE // 4, 2)

    def _draw_flag(self, rect: pygame.Rect) -> None:
        pole_start = (rect.left + 11, rect.top + 8)
        pole_end = (rect.left + 11, rect.bottom - 7)
        pygame.draw.line(self.screen, FLAG_POLE, pole_start, pole_end, 3)
        pygame.draw.polygon(
            self.screen,
            FLAG_RED,
            [
                (rect.left + 12, rect.top + 8),
                (rect.left + 24, rect.top + 13),
                (rect.left + 12, rect.top + 19),
            ],
        )
        pygame.draw.line(
            self.screen,
            FLAG_POLE,
            (rect.left + 7, rect.bottom - 7),
            (rect.left + 21, rect.bottom - 7),
            3,
        )


def main() -> None:
    MinesweeperGame().run()


if __name__ == "__main__":
    main()
