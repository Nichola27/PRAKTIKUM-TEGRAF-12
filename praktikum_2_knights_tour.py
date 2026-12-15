"""Desktop entry point and optional CLI for the Knight's Tour solver."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Sequence

# Re-export the core functions for compatibility with existing coursework tests.
from knights_tour_solver import (  # noqa: F401
    BOARD_SIZE,
    Position,
    format_coordinate,
    get_knight_moves,
    is_valid_move,
    parse_coordinate,
    solve_knights_tour,
)
from knights_tour_validation import validate_solution  # noqa: F401
from knights_tour_visualization import display_board  # noqa: F401


def _run_cli(start: Position, closed: bool, show_plot: bool) -> None:
    print(f"Searching for {'closed' if closed else 'open'} tour from {format_coordinate(start)}...")
    started_at = time.perf_counter()
    route = solve_knights_tour(start=start, closed=closed)
    elapsed = time.perf_counter() - started_at

    print(f"\nTour type       : {'Closed Tour' if closed else 'Open Tour'}")
    print(f"Start position : {format_coordinate(start)}")
    print(f"Execution time : {elapsed:.3f} seconds")
    if route is None:
        print("Status         : No solution found.")
        return

    valid = validate_solution(route, closed=closed)
    print(f"End position   : {format_coordinate(route[-1])}")
    print(f"Visited squares: {len(route)} of 64")
    print(f"Validation     : {'VALID' if valid else 'FAILED'}")
    print("Route:")
    for offset in range(0, len(route), 8):
        segment = route[offset : offset + 8]
        continuation = " ->" if offset + len(segment) < len(route) else ""
        print("  " + " -> ".join(format_coordinate(position) for position in segment) + continuation)
    if closed:
        print(f"  (return to {format_coordinate(start)})")
    if valid and show_plot:
        display_board(route, closed=closed)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Knight's Tour desktop application")
    parser.add_argument("--cli", action="store_true", help="run one command-line search")
    parser.add_argument("--start", help="start square such as A1 or H8")
    parser.add_argument("--closed", action="store_true", help="find a closed tour")
    parser.add_argument("--no-plot", action="store_true", help="skip the optional Matplotlib preview")
    args = parser.parse_args(argv)

    cli_mode = args.cli or args.start is not None or args.closed or args.no_plot
    if cli_mode:
        try:
            start = parse_coordinate(args.start) if args.start else (0, 0)
        except ValueError as error:
            parser.error(str(error))
        _run_cli(start, closed=args.closed, show_plot=not args.no_plot)
        return 0

    try:
        from knights_tour_gui import launch_gui
    except ImportError as error:
        print(f"Cannot start the desktop application: {error}", file=sys.stderr)
        print("Install dependencies with: python -m pip install -r requirements.txt", file=sys.stderr)
        return 1
    return launch_gui()


if __name__ == "__main__":
    sys.exit(main())
