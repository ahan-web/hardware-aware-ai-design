import unittest

from src.pooling import matrices, pool


class Pooling(unittest.TestCase):
    def test_queries_stay_at_every_position(self):
        grid = [range(i, i+6) for i in (0, 6, 12)]
        self.assertEqual(pool(grid), [1, 4, 7, 10, 13, 16])
        self.assertEqual(matrices(grid, grid, grid), ((18, 18), (18, 6)))

    def test_no_crossing_row_boundary(self):
        grid = [range(5)] * 3
        with self.assertRaisesRegex(ValueError, "incomplete"):
            matrices(grid, grid, grid)

    def test_key_value_mismatch(self):
        grid = [range(6)] * 3
        with self.assertRaisesRegex(ValueError, "reference count"):
            matrices(grid, grid, grid[:-1])
        with self.assertRaisesRegex(ValueError, "same rectangular"):
            matrices(grid, grid, [range(3)] * 6)
