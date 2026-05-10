import random
from collections import deque
from dataclasses import dataclass

import pygame


CELL_SIZE = 32
ROWS = 16
COLS = 16
MINES = 40
HEADER_HEIGHT = 72
WIDTH = COLS * CELL_SIZE
HEIGHT = HEADER_HEIGHT + ROWS * CELL_SIZE
FPS = 60

BG_COLOR = (34, 40, 49)
HEADER_COLOR = (31, 36, 43)
GRID_LINE = (95, 104, 119)
CELL_HIDDEN = (74, 85, 104)
CELL_HIDDEN_HOVER = (88, 101, 123)
CELL_REVEALED = (189, 195, 199)
CELL_REVEALED_ALT = (178, 185, 190)
MINE_COLOR = (36, 40, 47)
MINE_HIT_COLOR = (214, 48, 49)
FLAG_COLOR = (214, 48, 49)
TEXT_COLOR = (236, 240, 241)
BUTTON_COLOR = (52, 152, 219)
BUTTON_HOVER = (74, 163, 223)
BUTTON_TEXT = (255, 255, 255)

NUMBER_COLORS = {
    1: (25, 118, 210),
    2: (46, 125, 50),
    3: (198, 40, 40),
    4: (81, 45, 168),
    5: (121, 85, 72),
    6: (0, 131, 143),
    7: (33, 33, 33),
    8: (97, 97, 97),
}


@dataclass(frozen=True)
class Cell:
    row: int
    col: int


class MinesweeperGame:
    def __init__(self, rows=ROWS, cols=COLS, mines=MINES):
        if mines >= rows * cols:
            raise ValueError("Mine count must be lower than the number of cells.")
        self.rows = rows
        self.cols = cols
        self.mines = mines
        self.reset()

    def reset(self):
        self.board = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.revealed = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        self.flagged = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        self.generated = False
        self.game_over = False
        self.won = False
        self.hit_mine = None

    def in_bounds(self, row, col):
        return 0 <= row < self.rows and 0 <= col < self.cols

    def neighbors(self, row, col):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr = row + dr
                nc = col + dc
                if self.in_bounds(nr, nc):
                    yield nr, nc

    def generate_board(self, first_row, first_col):
        safe_cells = {Cell(first_row, first_col)}
        safe_cells.update(Cell(row, col) for row, col in self.neighbors(first_row, first_col))
        candidates = [
            Cell(row, col)
            for row in range(self.rows)
            for col in range(self.cols)
            if Cell(row, col) not in safe_cells
        ]
        mine_cells = random.sample(candidates, self.mines)

        for cell in mine_cells:
            self.board[cell.row][cell.col] = -1

        for row in range(self.rows):
            for col in range(self.cols):
                if self.board[row][col] == -1:
                    continue
                self.board[row][col] = sum(
                    1 for nr, nc in self.neighbors(row, col) if self.board[nr][nc] == -1
                )

        self.generated = True

    def toggle_flag(self, row, col):
        if self.game_over or not self.in_bounds(row, col) or self.revealed[row][col]:
            return
        self.flagged[row][col] = not self.flagged[row][col]

    def reveal(self, row, col):
        if self.game_over or not self.in_bounds(row, col) or self.flagged[row][col]:
            return

        if not self.generated:
            self.generate_board(row, col)

        if self.board[row][col] == -1:
            self.revealed[row][col] = True
            self.hit_mine = Cell(row, col)
            self.lose()
            return

        self.flood_reveal(row, col)
        self.check_win()

    def flood_reveal(self, row, col):
        queue = deque([Cell(row, col)])

        while queue:
            cell = queue.popleft()
            if not self.in_bounds(cell.row, cell.col):
                continue
            if self.revealed[cell.row][cell.col] or self.flagged[cell.row][cell.col]:
                continue

            self.revealed[cell.row][cell.col] = True

            if self.board[cell.row][cell.col] != 0:
                continue

            for nr, nc in self.neighbors(cell.row, cell.col):
                if not self.revealed[nr][nc] and not self.flagged[nr][nc]:
                    queue.append(Cell(nr, nc))

    def lose(self):
        self.game_over = True
        self.won = False
        for row in range(self.rows):
            for col in range(self.cols):
                if self.board[row][col] == -1:
                    self.revealed[row][col] = True

    def check_win(self):
        hidden_safe_cells = 0
        for row in range(self.rows):
            for col in range(self.cols):
                if self.board[row][col] != -1 and not self.revealed[row][col]:
                    hidden_safe_cells += 1

        if hidden_safe_cells == 0:
            self.game_over = True
            self.won = True
            for row in range(self.rows):
                for col in range(self.cols):
                    if self.board[row][col] == -1:
                        self.flagged[row][col] = True

    def flags_remaining(self):
        placed_flags = sum(1 for row in self.flagged for is_flagged in row if is_flagged)
        return self.mines - placed_flags


class MinesweeperApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Minesweeper")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = MinesweeperGame()
        self.font = pygame.font.SysFont("arial", 22)
        self.large_font = pygame.font.SysFont("arial", 30, bold=True)
        self.small_font = pygame.font.SysFont("arial", 16)
        self.restart_button = pygame.Rect(WIDTH // 2 - 58, 16, 116, 40)

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    self.game.reset()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_mouse(event.pos, event.button)

            self.draw(mouse_pos)
            pygame.display.flip()

        pygame.quit()

    def handle_mouse(self, pos, button):
        if self.restart_button.collidepoint(pos):
            if button == 1:
                self.game.reset()
            return

        cell = self.cell_from_pos(pos)
        if cell is None:
            return

        if button == 1:
            self.game.reveal(cell.row, cell.col)
        elif button == 3:
            self.game.toggle_flag(cell.row, cell.col)

    def cell_from_pos(self, pos):
        x, y = pos
        if y < HEADER_HEIGHT:
            return None
        col = x // CELL_SIZE
        row = (y - HEADER_HEIGHT) // CELL_SIZE
        if not self.game.in_bounds(row, col):
            return None
        return Cell(row, col)

    def draw(self, mouse_pos):
        self.screen.fill(BG_COLOR)
        self.draw_header(mouse_pos)
        self.draw_grid(mouse_pos)

    def draw_header(self, mouse_pos):
        pygame.draw.rect(self.screen, HEADER_COLOR, (0, 0, WIDTH, HEADER_HEIGHT))

        flags_text = self.font.render(f"Flags: {self.game.flags_remaining()}", True, TEXT_COLOR)
        self.screen.blit(flags_text, (16, 24))

        if self.game.game_over:
            message = "You win!" if self.game.won else "Game over"
        else:
            message = "Find all mines"
        message_surface = self.font.render(message, True, TEXT_COLOR)
        message_rect = message_surface.get_rect(right=WIDTH - 16, centery=HEADER_HEIGHT // 2)
        self.screen.blit(message_surface, message_rect)

        button_color = BUTTON_HOVER if self.restart_button.collidepoint(mouse_pos) else BUTTON_COLOR
        pygame.draw.rect(self.screen, button_color, self.restart_button, border_radius=8)
        label = self.font.render("Restart", True, BUTTON_TEXT)
        label_rect = label.get_rect(center=self.restart_button.center)
        self.screen.blit(label, label_rect)

    def draw_grid(self, mouse_pos):
        hovered = self.cell_from_pos(mouse_pos)

        for row in range(self.game.rows):
            for col in range(self.game.cols):
                rect = pygame.Rect(
                    col * CELL_SIZE,
                    HEADER_HEIGHT + row * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                is_hovered = hovered == Cell(row, col) and not self.game.revealed[row][col]
                self.draw_cell(row, col, rect, is_hovered)

    def draw_cell(self, row, col, rect, is_hovered):
        if self.game.revealed[row][col]:
            color = CELL_REVEALED if (row + col) % 2 == 0 else CELL_REVEALED_ALT
            pygame.draw.rect(self.screen, color, rect)
            self.draw_revealed_content(row, col, rect)
        else:
            color = CELL_HIDDEN_HOVER if is_hovered else CELL_HIDDEN
            pygame.draw.rect(self.screen, color, rect)
            if self.game.flagged[row][col]:
                self.draw_flag(rect)

        pygame.draw.rect(self.screen, GRID_LINE, rect, width=1)

    def draw_revealed_content(self, row, col, rect):
        value = self.game.board[row][col]
        if value == -1:
            mine_color = MINE_HIT_COLOR if self.game.hit_mine == Cell(row, col) else MINE_COLOR
            pygame.draw.circle(self.screen, mine_color, rect.center, CELL_SIZE // 4)
            return

        if value > 0:
            number = self.large_font.render(str(value), True, NUMBER_COLORS[value])
            number_rect = number.get_rect(center=rect.center)
            self.screen.blit(number, number_rect)

    def draw_flag(self, rect):
        pole_x = rect.left + CELL_SIZE // 3
        pole_top = rect.top + 7
        pole_bottom = rect.bottom - 7
        pygame.draw.line(self.screen, TEXT_COLOR, (pole_x, pole_top), (pole_x, pole_bottom), 2)
        flag_points = [
            (pole_x, pole_top),
            (rect.right - 8, pole_top + 5),
            (pole_x, pole_top + 13),
        ]
        pygame.draw.polygon(self.screen, FLAG_COLOR, flag_points)
        pygame.draw.line(self.screen, TEXT_COLOR, (pole_x - 5, pole_bottom), (pole_x + 10, pole_bottom), 2)


if __name__ == "__main__":
    MinesweeperApp().run()
