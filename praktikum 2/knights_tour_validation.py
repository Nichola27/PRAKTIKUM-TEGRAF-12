"""Independent validation for complete Knight's Tour routes."""

from __future__ import annotations

from collections.abc import Sequence

from knights_tour_solver import BOARD_SIZE, Position


def validate_solution(route: Sequence[Position] | None, closed: bool = False) -> bool:
    """Return whether ``route`` is a complete, legal 8x8 Knight's Tour."""
    if route is None or len(route) != BOARD_SIZE * BOARD_SIZE:
        return False
    if any(
        not isinstance(position, tuple)
        or len(position) != 2
        or any(not isinstance(value, int) or isinstance(value, bool) for value in position)
        or not (0 <= position[0] < BOARD_SIZE and 0 <= position[1] < BOARD_SIZE)
        for position in route
    ):
        return False
    if len(set(route)) != BOARD_SIZE * BOARD_SIZE:
        return False
    if any(
        (abs(first[0] - second[0]), abs(first[1] - second[1])) not in ((1, 2), (2, 1))
        for first, second in zip(route, route[1:])
    ):
        return False
    if closed and (
        abs(route[-1][0] - route[0][0]),
        abs(route[-1][1] - route[0][1]),
    ) not in ((1, 2), (2, 1)):
        return False
    return True
