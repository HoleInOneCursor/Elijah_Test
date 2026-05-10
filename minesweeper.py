"""A small playable Minesweeper game built with pygame."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import random
import sys

import pygame


ROWS = 9
COLS = 9
MINES = 10
CELL_SIZE = 40
HEADER_HEIGHT = 76
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = HEADER_HEIGHT + ROWS * CELL_SIZE
FPS = 60

BACKGROUND = (35, 39, 47)
HEADER = (28, 31, 38)
GRID_LINE = (110, 116, 129)
CELL_HIDDEN = (91, 99, 114)
CELL_HOVER = (112, 122, 140)
CELL_REVEALED = (190, 196, 207)
CELL_REVEALED_ALT = (178, 185, 198)
MINE_RED = (208, 59, 59)
FLAG_RED = (230, 74, 74)
TEXT = (241, 245, 249)
TEXT_DARK = (20, 24, 33)
BUTTON = (59, 130, 246)
BUTTON_HOVER = (96, 165, 250)
BUTTON_TEXT = (255, 255, 255)
WIN_GREEN = (52, 168, 83)

NUMBER_COLORS = {
    1: (37, 99, 235),
    2: (22, 163, 74),
    3: (220, 38, 38),
    4: (67, 56, 202),
    5: (146, 64, 14),
    6: (8, 145, 178),
    7: (17, 24, 39),
    8: (75, 85, 99),
}


@dataclass
class Cell:
    mine: bool = False
    revealed: bool = False
    flagged: bool = False
    adjacent_mines: int = 0


class Minesweeper:
    """Game rules and board state, independent of drawing code."""

    def __init__(self, rows: int = ROWS, cols: int = COLS, mine_count: int = MINES) -> None:
        self.rows = rows
        self.cols = cols
        self.mine_count = mine_count
        self.reset()

    def reset(self) -> None:
        self.board = [[Cell() for _ in range(self.cols)] for _ in range(self.rows)]
        self.started = False
        self.status = "playing"
        self.revealed_safe_cells = 0

    @property
    def flags_used(self) -> int:
        return sum(cell.flagged for row in self.board for cell in row)

    @property
    def flags_remaining(self) -> int:
        return self.mine_count - self.flags_used

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.rows and 0 <= col < self.cols

    def neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        result = []
        for row_delta in (-1, 0, 1):
            for col_delta in (-1, 0, 1):
                if row_delta == 0 and col_delta == 0:
                    continue
                neighbor_row = row + row_delta
                neighbor_col = col + col_delta
                if self.in_bounds(neighbor_row, neighbor_col):
                    result.append((neighbor_row, neighbor_col))
        return result

    def place_mines(self, safe_row: int, safe_col: int) -> None:
        safe_zone = {(safe_row, safe_col), *self.neighbors(safe_row, safe_col)}
        candidates = [
            (row, col)
            for row in range(self.rows)
            for col in range(self.cols)
            if (row, col) not in safe_zone
        ]

        # Tiny custom boards may not have enough cells outside the first-click area.
        if len(candidates) < self.mine_count:
            candidates = [
                (row, col)
                for row in range(self.rows)
                for col in range(self.cols)
                if (row, col) != (safe_row, safe_col)
            ]

        for row, col in random.sample(candidates, self.mine_count):
            self.board[row][col].mine = True

        for row in range(self.rows):
            for col in range(self.cols):
                self.board[row][col].adjacent_mines = sum(
                    1 for neighbor_row, neighbor_col in self.neighbors(row, col)
                    if self.board[neighbor_row][neighbor_col].mine
                )

        self.started = True

    def toggle_flag(self, row: int, col: int) -> None:
        if not self.in_bounds(row, col) or self.status != "playing":
            return

        cell = self.board[row][col]
        if not cell.revealed:
            cell.flagged = not cell.flagged

    def reveal(self, row: int, col: int) -> None:
        if not self.in_bounds(row, col) or self.status != "playing":
            return

        cell = self.board[row][col]
        if cell.flagged or cell.revealed:
            return

        if not self.started:
            self.place_mines(row, col)

        if cell.mine:
            cell.revealed = True
            self.status = "lost"
            self.reveal_all_mines()
            return

        self.flood_reveal(row, col)
        self.check_win()

    def flood_reveal(self, start_row: int, start_col: int) -> None:
        queue: deque[tuple[int, int]] = deque([(start_row, start_col)])

        while queue:
            row, col = queue.popleft()
            cell = self.board[row][col]
            if cell.revealed or cell.flagged:
                continue

            cell.revealed = True
            self.revealed_safe_cells += 1

            if cell.adjacent_mines != 0:
                continue

            for neighbor_row, neighbor_col in self.neighbors(row, col):
                neighbor = self.board[neighbor_row][neighbor_col]
                if not neighbor.revealed and not neighbor.flagged and not neighbor.mine:
                    queue.append((neighbor_row, neighbor_col))

    def reveal_all_mines(self) -> None:
        for row in self.board:
            for cell in row:
                if cell.mine:
                    cell.revealed = True

    def check_win(self) -> None:
        safe_cell_count = self.rows * self.cols - self.mine_count
        if self.revealed_safe_cells == safe_cell_count:
            self.status = "won"
            for row in self.board:
                for cell in row:
                    if cell.mine:
                        cell.flagged = True


class MinesweeperApp:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Minesweeper")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = Minesweeper()
        self.title_font = pygame.font.Font(None, 30)
        self.button_font = pygame.font.Font(None, 26)
        self.cell_font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 22)
        self.restart_button = pygame.Rect(WINDOW_WIDTH // 2 - 54, 18, 108, 38)

    def run(self) -> None:
        while True:
            mouse_pos = pygame.mouse.get_pos()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_mouse_button(event.button, event.pos)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    self.game.reset()

            self.draw(mouse_pos)
            pygame.display.flip()
            self.clock.tick(FPS)

    def handle_mouse_button(self, button: int, pos: tuple[int, int]) -> None:
        if self.restart_button.collidepoint(pos):
            self.game.reset()
            return

        row_col = self.cell_at(pos)
        if row_col is None:
            return

        row, col = row_col
        if button == 1:
            self.game.reveal(row, col)
        elif button == 3:
            self.game.toggle_flag(row, col)

    def cell_at(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        x, y = pos
        if y < HEADER_HEIGHT:
            return None

        col = x // CELL_SIZE
        row = (y - HEADER_HEIGHT) // CELL_SIZE
        if self.game.in_bounds(row, col):
            return row, col
        return None

    def draw(self, mouse_pos: tuple[int, int]) -> None:
        self.screen.fill(BACKGROUND)
        self.draw_header(mouse_pos)
        self.draw_board(mouse_pos)

    def draw_header(self, mouse_pos: tuple[int, int]) -> None:
        pygame.draw.rect(self.screen, HEADER, (0, 0, WINDOW_WIDTH, HEADER_HEIGHT))

        status_text = {
            "playing": "Find all mines",
            "won": "You won!",
            "lost": "Game over",
        }[self.game.status]
        status_color = WIN_GREEN if self.game.status == "won" else MINE_RED if self.game.status == "lost" else TEXT
        status_surface = self.title_font.render(status_text, True, status_color)
        self.screen.blit(status_surface, (14, 16))

        flags_surface = self.small_font.render(f"Flags: {self.game.flags_remaining}", True, TEXT)
        self.screen.blit(flags_surface, (14, 46))

        button_color = BUTTON_HOVER if self.restart_button.collidepoint(mouse_pos) else BUTTON
        pygame.draw.rect(self.screen, button_color, self.restart_button, border_radius=8)
        label = self.button_font.render("Restart", True, BUTTON_TEXT)
        label_rect = label.get_rect(center=self.restart_button.center)
        self.screen.blit(label, label_rect)

        hint = self.small_font.render("Left: reveal  Right: flag  R: restart", True, TEXT)
        hint_rect = hint.get_rect(right=WINDOW_WIDTH - 14, centery=HEADER_HEIGHT // 2)
        self.screen.blit(hint, hint_rect)

    def draw_board(self, mouse_pos: tuple[int, int]) -> None:
        hovered = self.cell_at(mouse_pos)

        for row in range(self.game.rows):
            for col in range(self.game.cols):
                cell = self.game.board[row][col]
                rect = pygame.Rect(col * CELL_SIZE, HEADER_HEIGHT + row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                self.draw_cell(cell, rect, hovered == (row, col))

    def draw_cell(self, cell: Cell, rect: pygame.Rect, hovered: bool) -> None:
        if cell.revealed:
            color = CELL_REVEALED if ((rect.x // CELL_SIZE) + ((rect.y - HEADER_HEIGHT) // CELL_SIZE)) % 2 == 0 else CELL_REVEALED_ALT
        else:
            color = CELL_HOVER if hovered and self.game.status == "playing" else CELL_HIDDEN

        pygame.draw.rect(self.screen, color, rect)
        pygame.draw.rect(self.screen, GRID_LINE, rect, width=1)

        if cell.revealed and cell.mine:
            self.draw_mine(rect)
        elif cell.revealed and cell.adjacent_mines:
            self.draw_number(cell.adjacent_mines, rect)
        elif cell.flagged:
            self.draw_flag(rect)

    def draw_number(self, number: int, rect: pygame.Rect) -> None:
        surface = self.cell_font.render(str(number), True, NUMBER_COLORS[number])
        text_rect = surface.get_rect(center=rect.center)
        self.screen.blit(surface, text_rect)

    def draw_mine(self, rect: pygame.Rect) -> None:
        pygame.draw.circle(self.screen, TEXT_DARK, rect.center, CELL_SIZE // 4)
        pygame.draw.circle(self.screen, MINE_RED, rect.center, CELL_SIZE // 6)

    def draw_flag(self, rect: pygame.Rect) -> None:
        pole_start = (rect.x + CELL_SIZE // 3, rect.y + CELL_SIZE // 4)
        pole_end = (rect.x + CELL_SIZE // 3, rect.y + CELL_SIZE - CELL_SIZE // 5)
        pygame.draw.line(self.screen, TEXT_DARK, pole_start, pole_end, width=3)
        flag_points = [
            pole_start,
            (rect.x + CELL_SIZE - CELL_SIZE // 4, rect.y + CELL_SIZE // 3),
            (rect.x + CELL_SIZE // 3, rect.y + CELL_SIZE // 2),
        ]
        pygame.draw.polygon(self.screen, FLAG_RED, flag_points)
        pygame.draw.line(
            self.screen,
            TEXT_DARK,
            (rect.x + CELL_SIZE // 4, rect.y + CELL_SIZE - CELL_SIZE // 5),
            (rect.x + CELL_SIZE - CELL_SIZE // 4, rect.y + CELL_SIZE - CELL_SIZE // 5),
            width=3,
        )


if __name__ == "__main__":
    MinesweeperApp().run()
