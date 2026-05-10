from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import random
import sys

import pygame


ROWS = 16
COLS = 16
MINES = 40
CELL_SIZE = 32
TOP_BAR_HEIGHT = 72
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = ROWS * CELL_SIZE + TOP_BAR_HEIGHT
FPS = 60

BACKGROUND = (28, 31, 36)
TOP_BAR = (40, 44, 52)
GRID_LINE = (86, 92, 102)
HIDDEN_CELL = (94, 104, 118)
HIDDEN_CELL_HOVER = (112, 124, 140)
REVEALED_CELL = (185, 190, 197)
REVEALED_EMPTY = (205, 209, 214)
MINE_CELL = (192, 57, 43)
FLAG_COLOR = (230, 74, 95)
TEXT_COLOR = (235, 238, 242)
BUTTON_COLOR = (64, 132, 214)
BUTTON_HOVER = (86, 153, 232)
BUTTON_TEXT = (255, 255, 255)
WIN_COLOR = (70, 180, 110)
LOSS_COLOR = (226, 88, 76)

NUMBER_COLORS = {
    1: (35, 97, 190),
    2: (50, 130, 65),
    3: (200, 55, 45),
    4: (95, 62, 170),
    5: (135, 75, 25),
    6: (40, 145, 150),
    7: (30, 30, 30),
    8: (100, 100, 100),
}


@dataclass
class Cell:
    is_mine: bool = False
    is_revealed: bool = False
    is_flagged: bool = False
    neighbor_mines: int = 0


class MinesweeperGame:
    def __init__(self, rows: int = ROWS, cols: int = COLS, mine_count: int = MINES) -> None:
        self.rows = rows
        self.cols = cols
        self.mine_count = min(mine_count, rows * cols - 1)
        self.grid: list[list[Cell]] = []
        self.mines_placed = False
        self.game_over = False
        self.won = False
        self.reset()

    def reset(self) -> None:
        self.grid = [[Cell() for _ in range(self.cols)] for _ in range(self.rows)]
        self.mines_placed = False
        self.game_over = False
        self.won = False

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.rows and 0 <= col < self.cols

    def neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        result = []
        for row_offset in (-1, 0, 1):
            for col_offset in (-1, 0, 1):
                if row_offset == 0 and col_offset == 0:
                    continue
                neighbor_row = row + row_offset
                neighbor_col = col + col_offset
                if self.in_bounds(neighbor_row, neighbor_col):
                    result.append((neighbor_row, neighbor_col))
        return result

    def place_mines(self, safe_row: int, safe_col: int) -> None:
        safe_cells = {(safe_row, safe_col), *self.neighbors(safe_row, safe_col)}
        candidates = [
            (row, col)
            for row in range(self.rows)
            for col in range(self.cols)
            if (row, col) not in safe_cells
        ]

        if len(candidates) < self.mine_count:
            candidates = [
                (row, col)
                for row in range(self.rows)
                for col in range(self.cols)
                if (row, col) != (safe_row, safe_col)
            ]

        for row, col in random.sample(candidates, self.mine_count):
            self.grid[row][col].is_mine = True

        self.calculate_neighbor_counts()
        self.mines_placed = True

    def calculate_neighbor_counts(self) -> None:
        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.grid[row][col]
                cell.neighbor_mines = sum(
                    1 for neighbor_row, neighbor_col in self.neighbors(row, col)
                    if self.grid[neighbor_row][neighbor_col].is_mine
                )

    def reveal(self, row: int, col: int) -> None:
        if self.game_over or not self.in_bounds(row, col):
            return

        cell = self.grid[row][col]
        if cell.is_flagged or cell.is_revealed:
            return

        if not self.mines_placed:
            self.place_mines(row, col)

        if cell.is_mine:
            cell.is_revealed = True
            self.game_over = True
            self.won = False
            self.reveal_all_mines()
            return

        self.flood_reveal(row, col)
        self.check_win()

    def flood_reveal(self, start_row: int, start_col: int) -> None:
        queue: deque[tuple[int, int]] = deque([(start_row, start_col)])

        while queue:
            row, col = queue.popleft()
            cell = self.grid[row][col]

            if cell.is_revealed or cell.is_flagged:
                continue

            cell.is_revealed = True

            if cell.neighbor_mines != 0:
                continue

            for neighbor_row, neighbor_col in self.neighbors(row, col):
                neighbor = self.grid[neighbor_row][neighbor_col]
                if not neighbor.is_revealed and not neighbor.is_flagged and not neighbor.is_mine:
                    queue.append((neighbor_row, neighbor_col))

    def toggle_flag(self, row: int, col: int) -> None:
        if self.game_over or not self.in_bounds(row, col):
            return

        cell = self.grid[row][col]
        if not cell.is_revealed:
            cell.is_flagged = not cell.is_flagged
            self.check_win()

    def reveal_all_mines(self) -> None:
        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.grid[row][col]
                if cell.is_mine:
                    cell.is_revealed = True

    def check_win(self) -> None:
        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.grid[row][col]
                if not cell.is_mine and not cell.is_revealed:
                    return

        self.game_over = True
        self.won = True
        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.grid[row][col]
                if cell.is_mine:
                    cell.is_flagged = True

    @property
    def flags_used(self) -> int:
        return sum(cell.is_flagged for row in self.grid for cell in row)


class MinesweeperApp:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Minesweeper")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = MinesweeperGame()
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 18)
        self.large_font = pygame.font.SysFont("arial", 28, bold=True)
        self.restart_rect = pygame.Rect(WINDOW_WIDTH - 132, 16, 116, 40)

    def run(self) -> None:
        while True:
            self.handle_events()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.handle_mouse_down(event.pos, event.button)

    def handle_mouse_down(self, pos: tuple[int, int], button: int) -> None:
        if self.restart_rect.collidepoint(pos):
            self.game.reset()
            return

        row_col = self.cell_at_position(pos)
        if row_col is None:
            return

        row, col = row_col
        if button == 1:
            self.game.reveal(row, col)
        elif button == 3:
            self.game.toggle_flag(row, col)

    def cell_at_position(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        x, y = pos
        if y < TOP_BAR_HEIGHT:
            return None

        col = x // CELL_SIZE
        row = (y - TOP_BAR_HEIGHT) // CELL_SIZE
        if self.game.in_bounds(row, col):
            return row, col
        return None

    def draw(self) -> None:
        self.screen.fill(BACKGROUND)
        self.draw_top_bar()
        self.draw_grid()

    def draw_top_bar(self) -> None:
        pygame.draw.rect(self.screen, TOP_BAR, (0, 0, WINDOW_WIDTH, TOP_BAR_HEIGHT))

        remaining = max(self.game.mine_count - self.game.flags_used, 0)
        info_surface = self.small_font.render(f"Mines: {remaining}", True, TEXT_COLOR)
        self.screen.blit(info_surface, (16, 16))

        if self.game.won:
            status = "You win!"
            status_color = WIN_COLOR
        elif self.game.game_over:
            status = "Game over"
            status_color = LOSS_COLOR
        else:
            status = "Left-click reveal | Right-click flag"
            status_color = TEXT_COLOR

        status_surface = self.small_font.render(status, True, status_color)
        status_rect = status_surface.get_rect(center=(WINDOW_WIDTH // 2, TOP_BAR_HEIGHT // 2))
        self.screen.blit(status_surface, status_rect)

        mouse_pos = pygame.mouse.get_pos()
        button_color = BUTTON_HOVER if self.restart_rect.collidepoint(mouse_pos) else BUTTON_COLOR
        pygame.draw.rect(self.screen, button_color, self.restart_rect, border_radius=8)
        pygame.draw.rect(self.screen, (24, 78, 140), self.restart_rect, width=2, border_radius=8)
        button_surface = self.small_font.render("Restart", True, BUTTON_TEXT)
        button_rect = button_surface.get_rect(center=self.restart_rect.center)
        self.screen.blit(button_surface, button_rect)

    def draw_grid(self) -> None:
        hovered_cell = self.cell_at_position(pygame.mouse.get_pos())

        for row in range(self.game.rows):
            for col in range(self.game.cols):
                cell = self.game.grid[row][col]
                rect = pygame.Rect(
                    col * CELL_SIZE,
                    TOP_BAR_HEIGHT + row * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                self.draw_cell(rect, cell, hovered_cell == (row, col))

    def draw_cell(self, rect: pygame.Rect, cell: Cell, is_hovered: bool) -> None:
        if cell.is_revealed:
            color = MINE_CELL if cell.is_mine else (
                REVEALED_EMPTY if cell.neighbor_mines == 0 else REVEALED_CELL
            )
        else:
            color = HIDDEN_CELL_HOVER if is_hovered else HIDDEN_CELL

        pygame.draw.rect(self.screen, color, rect)
        pygame.draw.rect(self.screen, GRID_LINE, rect, width=1)

        if cell.is_revealed and cell.is_mine:
            self.draw_centered_text("*", rect, TEXT_COLOR, self.large_font)
        elif cell.is_revealed and cell.neighbor_mines > 0:
            number_color = NUMBER_COLORS[cell.neighbor_mines]
            self.draw_centered_text(str(cell.neighbor_mines), rect, number_color, self.font)
        elif cell.is_flagged:
            self.draw_centered_text("F", rect, FLAG_COLOR, self.font)

    def draw_centered_text(
        self,
        text: str,
        rect: pygame.Rect,
        color: tuple[int, int, int],
        font: pygame.font.Font,
    ) -> None:
        surface = font.render(text, True, color)
        text_rect = surface.get_rect(center=rect.center)
        self.screen.blit(surface, text_rect)


def main() -> None:
    MinesweeperApp().run()


if __name__ == "__main__":
    main()
