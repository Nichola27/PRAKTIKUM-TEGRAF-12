"""Backtracking + Warnsdorff solver for the 8x8 Knight's Tour."""

from __future__ import annotations

from typing import Iterable

BOARD_SIZE = 8
Position = tuple[int, int]  # row, column; A1 is (0, 0)

KNIGHT_OFFSETS: tuple[Position, ...] = (
    (2, 1), (1, 2), (-1, 2), (-2, 1),
    (-2, -1), (-1, -2), (1, -2), (2, -1),
)


def get_knight_moves(position: Position, size: int = BOARD_SIZE) -> list[Position]:
    """Return every on-board square reachable from ``position`` in one move."""
    row, column = position
    return [
        (row + dr, column + dc)
        for dr, dc in KNIGHT_OFFSETS
        if 0 <= row + dr < size and 0 <= column + dc < size
    ]


def is_valid_move(
    current: Position,
    candidate: Position,
    visited: Iterable[Position] = (),
    size: int = BOARD_SIZE,
) -> bool:
    """Check board bounds, knight geometry, and whether a square is unvisited."""
    row, column = candidate
    if not (0 <= row < size and 0 <= column < size) or candidate in visited:
        return False
    dr = abs(current[0] - row)
    dc = abs(current[1] - column)
    return (dr, dc) in ((1, 2), (2, 1))


def parse_coordinate(value: str) -> Position:
    """Parse algebraic chess notation (A1 through H8) into a board position."""
    if not isinstance(value, str):
        raise ValueError("Coordinate must be text, for example A1.")
    cleaned = value.strip().upper()
    if (
        len(cleaned) != 2
        or cleaned[0] not in "ABCDEFGH"
        or cleaned[1] not in "12345678"
    ):
        raise ValueError("Invalid coordinate. Use a square from A1 through H8.")
    return int(cleaned[1]) - 1, ord(cleaned[0]) - ord("A")


def format_coordinate(position: Position) -> str:
    """Convert a board position to algebraic chess notation."""
    row, column = position
    if not (0 <= row < BOARD_SIZE and 0 <= column < BOARD_SIZE):
        raise ValueError("Position is outside the 8x8 board.")
    return f"{chr(ord('A') + column)}{row + 1}"


def _position_index(position: Position) -> int:
    return position[0] * BOARD_SIZE + position[1]


def solve_knights_tour(
    start: Position = (0, 0),
    closed: bool = False,
) -> list[Position] | None:
    """Find an open or closed tour using Warnsdorff-ordered backtracking.

    Residual-graph degree and connectivity checks prune only branches that
    cannot form the required Hamilton path. Closed tours are accepted only if
    the final square can move back to the selected start square.
    """
    if (
        not isinstance(start, tuple)
        or len(start) != 2
        or any(not isinstance(value, int) or isinstance(value, bool) for value in start)
        or not (0 <= start[0] < BOARD_SIZE and 0 <= start[1] < BOARD_SIZE)
    ):
        raise ValueError("Start must be a (row, column) position on the 8x8 board.")

    square_count = BOARD_SIZE * BOARD_SIZE
    full_mask = (1 << square_count) - 1
    neighbors = [0] * square_count
    for row in range(BOARD_SIZE):
        for column in range(BOARD_SIZE):
            index = _position_index((row, column))
            for destination in get_knight_moves((row, column)):
                neighbors[index] |= 1 << _position_index(destination)

    start_index = _position_index(start)
    start_bit = 1 << start_index
    route = [start]
    dead_states: set[tuple[int, int]] = set()

    def remaining_graph_is_feasible(current_index: int, visited_mask: int) -> bool:
        unvisited = full_mask ^ visited_mask
        if not unvisited:
            return not closed or bool(neighbors[current_index] & start_bit)

        current_bit = 1 << current_index
        if not (neighbors[current_index] & unvisited):
            return False

        # For a closed tour, unused squares are internal vertices between the
        # current square and the start, so each needs two possible edges.
        graph_nodes = unvisited | current_bit
        if closed:
            graph_nodes |= start_bit
            if not (neighbors[start_index] & unvisited):
                return False
            minimum_degree = 2
        else:
            minimum_degree = 1

        pending = unvisited
        while pending:
            bit = pending & -pending
            index = bit.bit_length() - 1
            pending ^= bit
            if (neighbors[index] & graph_nodes).bit_count() < minimum_degree:
                return False

        reached = current_bit
        frontier = current_bit
        while frontier:
            bit = frontier & -frontier
            frontier ^= bit
            index = bit.bit_length() - 1
            newly_reached = neighbors[index] & graph_nodes & ~reached
            reached |= newly_reached
            frontier |= newly_reached
        return reached == graph_nodes

    def search(current_index: int, visited_mask: int) -> bool:
        if len(route) == square_count:
            return not closed or bool(neighbors[current_index] & start_bit)

        state = (current_index, visited_mask)
        if state in dead_states or not remaining_graph_is_feasible(current_index, visited_mask):
            dead_states.add(state)
            return False

        remaining = full_mask ^ visited_mask
        candidates = [
            index
            for index in range(square_count)
            if (remaining & (1 << index)) and (neighbors[current_index] & (1 << index))
        ]

        def priority(index: int) -> tuple[int, int, int]:
            bit = 1 << index
            onward = (neighbors[index] & remaining & ~bit).bit_count()
            preserve_closing_square = int(
                closed and len(route) < square_count - 1 and bool(neighbors[index] & start_bit)
            )
            return onward, preserve_closing_square, index

        candidates.sort(key=priority)
        for next_index in candidates:
            if closed and len(route) == square_count - 1 and not (neighbors[next_index] & start_bit):
                continue
            next_position = (next_index // BOARD_SIZE, next_index % BOARD_SIZE)
            if not is_valid_move(route[-1], next_position, set(route)):
                continue
            route.append(next_position)
            if search(next_index, visited_mask | (1 << next_index)):
                return True
            route.pop()

        dead_states.add(state)
        return False

    return route.copy() if search(start_index, start_bit) else None
