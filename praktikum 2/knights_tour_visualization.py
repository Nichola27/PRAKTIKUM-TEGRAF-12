"""Optional Matplotlib renderer for terminal use and quick route previews."""

from __future__ import annotations

from collections.abc import Sequence

from knights_tour_solver import BOARD_SIZE, Position
from knights_tour_validation import validate_solution


def display_board(route: Sequence[Position], closed: bool = False) -> bool:
    """Draw a validated route with Matplotlib; return False if unavailable."""
    if not validate_solution(route, closed=closed):
        raise ValueError("Route is invalid and cannot be visualized.")
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
    except ImportError:
        print("Matplotlib is not installed. Run: python -m pip install -r requirements.txt")
        return False

    figure, axis = plt.subplots(figsize=(9, 9))
    light = "#f0d9b5"
    dark = "#b58863"
    for row in range(BOARD_SIZE):
        for column in range(BOARD_SIZE):
            color = light if (row + column) % 2 == 0 else dark
            axis.add_patch(Rectangle((column - 0.5, row - 0.5), 1, 1, color=color))

    for first, second in zip(route, route[1:]):
        axis.add_patch(
            FancyArrowPatch(
                (first[1], first[0]),
                (second[1], second[0]),
                arrowstyle="-|>",
                mutation_scale=9,
                linewidth=1.25,
                color="#263238",
                alpha=0.78,
                shrinkA=10,
                shrinkB=10,
                zorder=2,
            )
        )
    if closed:
        last, first = route[-1], route[0]
        axis.add_patch(
            FancyArrowPatch(
                (last[1], last[0]),
                (first[1], first[0]),
                arrowstyle="-|>",
                mutation_scale=10,
                linewidth=1.8,
                linestyle="--",
                color="#7b1fa2",
                connectionstyle="arc3,rad=0.3",
                shrinkA=10,
                shrinkB=10,
                zorder=3,
            )
        )

    for number, (row, column) in enumerate(route, start=1):
        axis.text(column, row, str(number), ha="center", va="center", fontsize=9,
                  color="#17202a", fontweight="bold", zorder=4)

    start_row, start_column = route[0]
    axis.add_patch(Circle((start_column - 0.31, start_row + 0.31), 0.14, color="#16803c", zorder=5))
    axis.text(start_column - 0.31, start_row + 0.31, "♞", ha="center", va="center",
              color="white", fontsize=10, zorder=6)
    end_row, end_column = route[-1]
    axis.scatter([end_column + 0.31], [end_row + 0.31], marker="*", s=100, color="#c62828", zorder=5)

    axis.set_xlim(-0.5, 7.5)
    axis.set_ylim(-0.5, 7.5)
    axis.set_aspect("equal")
    axis.set_xticks(range(BOARD_SIZE), list("ABCDEFGH"))
    axis.set_yticks(range(BOARD_SIZE), [str(rank) for rank in range(1, 9)])
    axis.tick_params(length=0, labelsize=11)
    axis.set_title("Closed Knight's Tour" if closed else "Open Knight's Tour", fontsize=15, pad=16)
    for spine in axis.spines.values():
        spine.set_visible(False)
    figure.tight_layout()
    plt.show()
    return True
