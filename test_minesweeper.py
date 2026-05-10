import unittest

from minesweeper import GameStatus, MinesweeperBoard


class MinesweeperBoardTest(unittest.TestCase):
    def test_revealing_a_mine_loses_and_reveals_mines(self) -> None:
        board = MinesweeperBoard(rows=2, cols=2, mine_positions={(0, 0)})

        revealed = board.reveal(0, 0)

        self.assertEqual(revealed, [(0, 0)])
        self.assertEqual(board.status, GameStatus.LOST)
        self.assertTrue(board.cells[0][0].is_revealed)

    def test_flagged_cell_cannot_be_revealed_until_unflagged(self) -> None:
        board = MinesweeperBoard(rows=2, cols=2, mine_positions={(0, 0)})

        board.toggle_flag(0, 0)
        revealed = board.reveal(0, 0)

        self.assertEqual(revealed, [])
        self.assertEqual(board.status, GameStatus.PLAYING)
        self.assertFalse(board.cells[0][0].is_revealed)

        board.toggle_flag(0, 0)
        board.reveal(0, 0)

        self.assertEqual(board.status, GameStatus.LOST)

    def test_flood_fill_reveals_empty_region_and_border_numbers(self) -> None:
        board = MinesweeperBoard(rows=4, cols=4, mine_positions={(3, 3)})

        revealed = set(board.reveal(0, 0))

        self.assertIn((0, 0), revealed)
        self.assertIn((2, 2), revealed)
        self.assertNotIn((3, 3), revealed)
        self.assertFalse(board.cells[3][3].is_revealed)
        self.assertEqual(board.status, GameStatus.WON)

    def test_revealing_all_safe_cells_wins(self) -> None:
        board = MinesweeperBoard(rows=2, cols=2, mine_positions={(0, 0)})

        board.reveal(1, 1)
        board.reveal(0, 1)
        board.reveal(1, 0)

        self.assertEqual(board.status, GameStatus.WON)
        self.assertTrue(board.cells[0][0].is_flagged)


if __name__ == "__main__":
    unittest.main()
