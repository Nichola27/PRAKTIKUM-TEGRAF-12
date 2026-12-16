import unittest

from praktikum_2_knights_tour import (
    format_coordinate,
    get_knight_moves,
    is_valid_move,
    parse_coordinate,
    solve_knights_tour,
    validate_solution,
)


class CoordinateTests(unittest.TestCase):
    def test_coordinate_round_trip(self):
        for coordinate in ("A1", "d4", "H8"):
            with self.subTest(coordinate=coordinate):
                self.assertEqual(format_coordinate(parse_coordinate(coordinate)), coordinate.upper())

    def test_invalid_coordinates_raise_value_error(self):
        for coordinate in ("", "A0", "A9", "I1", "A10", "11", "AA"):
            with self.subTest(coordinate=coordinate):
                with self.assertRaises(ValueError):
                    parse_coordinate(coordinate)


class KnightMoveTests(unittest.TestCase):
    def test_corner_has_two_moves(self):
        self.assertEqual(set(get_knight_moves((0, 0))), {(1, 2), (2, 1)})

    def test_move_validation_checks_geometry_bounds_and_visits(self):
        self.assertTrue(is_valid_move((0, 0), (1, 2)))
        self.assertFalse(is_valid_move((0, 0), (1, 1)))
        self.assertFalse(is_valid_move((0, 0), (-1, 2)))
        self.assertFalse(is_valid_move((0, 0), (1, 2), visited={(1, 2)}))


class TourValidationTests(unittest.TestCase):
    @staticmethod
    def sample_open_tour():
        return solve_knights_tour((0, 0), closed=False)

    def test_rejects_incomplete_duplicate_and_illegal_routes(self):
        route = self.sample_open_tour()
        self.assertIsNotNone(route)
        self.assertFalse(validate_solution(route[:-1]))
        repeated = route.copy()
        repeated[-1] = repeated[0]
        self.assertFalse(validate_solution(repeated))
        illegal = route.copy()
        illegal[1] = (0, 1)
        self.assertFalse(validate_solution(illegal))

    def test_closed_validation_requires_closing_move(self):
        route = self.sample_open_tour()
        self.assertIsNotNone(route)
        self.assertFalse(validate_solution(route, closed=True))


class SolverTests(unittest.TestCase):
    def test_open_tours_from_several_starting_squares(self):
        for start in ((0, 0), (3, 3), (7, 7)):
            with self.subTest(start=start):
                route = solve_knights_tour(start, closed=False)
                self.assertIsNotNone(route)
                self.assertEqual(route[0], start)
                self.assertEqual(len(route), 64)
                self.assertTrue(validate_solution(route, closed=False))

    def test_closed_tours_from_several_starting_squares(self):
        for start in ((0, 0), (0, 1), (3, 3)):
            with self.subTest(start=start):
                route = solve_knights_tour(start, closed=True)
                self.assertIsNotNone(route)
                self.assertEqual(route[0], start)
                self.assertEqual(len(route), 64)
                self.assertTrue(validate_solution(route, closed=True))

    def test_invalid_start_is_rejected(self):
        with self.assertRaises(ValueError):
            solve_knights_tour((8, 0))


if __name__ == "__main__":
    unittest.main()
