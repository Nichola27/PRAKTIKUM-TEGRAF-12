"""PySide6 desktop interface for the Knight's Tour solver."""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from knights_tour_solver import Position, format_coordinate, parse_coordinate, solve_knights_tour
from knights_tour_validation import validate_solution

APP_DIR = Path(__file__).resolve().parent
KNIGHT_SVG = APP_DIR / "horse-black-head-shape-of-a-chess-piece-svgrepo-com.svg"


STYLESHEET = """
QMainWindow {
    background: #101820;
    color: #F3F0E9;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 10pt;
}
QWidget {
    color: #F3F0E9;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 10pt;
}
QFrame#Sidebar {
    background: #17232E;
    border-right: 1px solid #2A3945;
}
QFrame#BoardPanel, QFrame#InfoPanel, QFrame#SectionCard {
    background: #1A2732;
    border: 1px solid #2A3A47;
    border-radius: 16px;
}
QLabel#AppTitle { color: #F5EAD7; font-size: 21pt; font-weight: 700; }
QLabel#Eyebrow { color: #C7A66A; font-size: 8pt; font-weight: 700; letter-spacing: 1px; }
QLabel#SectionTitle { color: #F3F0E9; font-size: 12pt; font-weight: 650; }
QLabel#Subtle { color: #98A6B1; }
QLabel#MetricLabel { color: #98A6B1; font-size: 8pt; font-weight: 600; }
QLabel#MetricValue { color: #F8F3EA; font-size: 15pt; font-weight: 700; }
QLabel#StatusValue { color: #E7C886; font-size: 10pt; font-weight: 700; }
QPushButton, QComboBox {
    background: #22323E;
    color: #E9EDF0;
    border: 1px solid #354956;
    border-radius: 9px;
    padding: 10px 12px;
    min-height: 20px;
}
QPushButton:hover, QComboBox:hover { background: #2A3D49; border-color: #617786; }
QPushButton:pressed { background: #17232E; }
QPushButton:disabled { color: #65747E; background: #1A2732; border-color: #293640; }
QPushButton#PrimaryButton {
    color: #17212A;
    background: #D4B16E;
    border: 1px solid #E5C783;
    font-weight: 700;
    padding: 12px;
}
QPushButton#PrimaryButton:hover { background: #E1C17F; }
QPushButton#TourChoice { text-align: left; padding: 10px 9px; font-weight: 600; }
QPushButton#TourChoice:checked {
    color: #F6E6C7;
    background: #3A3428;
    border: 1px solid #C7A66A;
}
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox QAbstractItemView {
    background: #22323E; color: #E9EDF0; selection-background-color: #3B5362;
    border: 1px solid #455B68; outline: 0;
}
QFrame#MetricCard {
    background: #202F3A;
    border: 1px solid #2E414D;
    border-radius: 12px;
}
"""


class TourSolverThread(QThread):
    """Run the search off the GUI thread and return the solver's real route."""

    completed = Signal(object, float, str)

    def __init__(self, start: Position, closed: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.start_position = start
        self.closed = closed

    def run(self) -> None:
        started_at = time.perf_counter()
        try:
            route = solve_knights_tour(self.start_position, closed=self.closed)
            elapsed = time.perf_counter() - started_at
            if route is not None and not validate_solution(route, closed=self.closed):
                self.completed.emit(None, elapsed, "Solver returned a route that failed validation.")
            else:
                self.completed.emit(route, elapsed, "")
        except Exception as error:  # keep worker failures visible to the UI
            self.completed.emit(None, time.perf_counter() - started_at, str(error))


class ChessboardWidget(QWidget):
    """Responsive custom-painted board with route, selection, and knight animation."""

    square_clicked = Signal(object)

    LIGHT = QColor("#F0E2C9")
    DARK = QColor("#A87652")
    INK = QColor("#25323A")
    GOLD = QColor("#D5B46D")
    GREEN = QColor("#4F936F")
    RED = QColor("#CE725D")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.start_position: Position = (0, 0)
        self.route: list[Position] = []
        self.closed = False
        self.visible_count = 0
        self.animation_progress = 0.0
        self.interactive = True
        self._board_rect = QRectF()
        self._cell_size = 0.0
        self._knight = QSvgRenderer(str(KNIGHT_SVG)) if KNIGHT_SVG.exists() else None

    def sizeHint(self):  # noqa: N802 - Qt API name
        from PySide6.QtCore import QSize

        return QSize(680, 680)

    def set_start_position(self, position: Position) -> None:
        self.start_position = position
        self.update()

    def set_route(
        self,
        route: list[Position] | None,
        closed: bool,
        visible_count: int = 0,
        animation_progress: float = 0.0,
    ) -> None:
        self.route = route or []
        self.closed = closed
        self.visible_count = visible_count
        self.animation_progress = animation_progress
        self.update()

    def set_animation_state(self, visible_count: int, progress: float) -> None:
        self.visible_count = visible_count
        self.animation_progress = progress
        self.update()

    def set_interactive(self, enabled: bool) -> None:
        self.interactive = enabled
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _square_rect(self, position: Position) -> QRectF:
        row, column = position
        return QRectF(
            self._board_rect.left() + column * self._cell_size,
            self._board_rect.top() + (7 - row) * self._cell_size,
            self._cell_size,
            self._cell_size,
        )

    def _center(self, position: Position) -> QPointF:
        return self._square_rect(position).center()

    def _visible_route(self) -> list[Position]:
        return self.route[: max(0, min(self.visible_count, len(self.route)))]

    def _knight_position(self) -> tuple[float, float]:
        if not self.route or self.visible_count <= 0:
            return float(self.start_position[0]), float(self.start_position[1])
        index = min(self.visible_count - 1, len(self.route) - 1)
        source = self.route[index]
        if self.animation_progress > 0 and index + 1 < len(self.route):
            target = self.route[index + 1]
            amount = min(1.0, self.animation_progress)
            row = source[0] + (target[0] - source[0]) * amount
            column = source[1] + (target[1] - source[1]) * amount
            return row, column
        return float(source[0]), float(source[1])

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt API name
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.fillRect(self.rect(), Qt.GlobalColor.transparent)

        margin = max(24.0, min(self.width(), self.height()) * 0.055)
        available_width = max(1.0, self.width() - 2 * margin - 18)
        available_height = max(1.0, self.height() - 2 * margin - 18)
        board_size = min(available_width, available_height)
        left = (self.width() - board_size) / 2 + 6
        top = (self.height() - board_size) / 2 - 3
        self._cell_size = board_size / 8
        self._board_rect = QRectF(left, top, board_size, board_size)

        # A soft shadow separates the board from the charcoal application panels.
        shadow = QRectF(self._board_rect).adjusted(2, 5, 2, 5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 55))
        painter.drawRoundedRect(shadow, 10, 10)

        for row in range(8):
            for column in range(8):
                position = (row, column)
                square = self._square_rect(position)
                painter.fillRect(square, self.LIGHT if (row + column) % 2 == 0 else self.DARK)

        route_visible = self._visible_route()
        start = self.route[0] if self.route else self.start_position
        complete = bool(self.route) and self.visible_count >= len(self.route)
        end = self.route[-1] if complete else None

        # Warm, translucent overlays and outlines make the route endpoints easy to find.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.GOLD.red(), self.GOLD.green(), self.GOLD.blue(), 62))
        painter.drawRect(self._square_rect(start))
        if end is not None:
            painter.setBrush(QColor(self.RED.red(), self.RED.green(), self.RED.blue(), 48))
            painter.drawRect(self._square_rect(end))

        for number, position in enumerate(route_visible, start=1):
            square = self._square_rect(position)
            number_rect = QRectF(square.left() + 5, square.top() + 4, square.width() * 0.42, square.height() * 0.28)
            painter.setPen(QColor(37, 50, 58, 185))
            number_font = QFont("Segoe UI", max(7, round(self._cell_size * 0.105)), QFont.Weight.DemiBold)
            painter.setFont(number_font)
            painter.drawText(number_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, str(number))

        route_pen = QPen(QColor("#283843"), max(2.0, self._cell_size * 0.025), Qt.PenStyle.SolidLine)
        route_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        route_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(route_pen)
        for source, target in zip(route_visible, route_visible[1:]):
            painter.drawLine(self._center(source), self._center(target))
            self._draw_arrow(painter, source, target, self._cell_size)

        if self.animation_progress > 0 and self.visible_count < len(self.route):
            source = self.route[self.visible_count - 1]
            target = self.route[self.visible_count]
            row, column = self._knight_position()
            partial = QPointF(
                self._board_rect.left() + (column + 0.5) * self._cell_size,
                self._board_rect.top() + (7 - row + 0.5) * self._cell_size,
            )
            painter.setPen(route_pen)
            painter.drawLine(self._center(source), partial)

        if complete and self.closed:
            close_pen = QPen(QColor("#D5B46D"), max(2.5, self._cell_size * 0.032), Qt.PenStyle.DashLine)
            close_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(close_pen)
            painter.drawLine(self._center(self.route[-1]), self._center(self.route[0]))

        # Start/end rings are painted above route lines, while the knight remains topmost.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(self.GREEN, max(2.0, self._cell_size * 0.032)))
        painter.drawRoundedRect(self._square_rect(start).adjusted(2, 2, -2, -2), 4, 4)
        if end is not None:
            painter.setPen(QPen(self.RED, max(2.0, self._cell_size * 0.032)))
            painter.drawRoundedRect(self._square_rect(end).adjusted(5, 5, -5, -5), 6, 6)

        knight_row, knight_column = self._knight_position()
        self._draw_knight(painter, knight_row, knight_column)

        painter.setPen(QColor("#A8B4BC"))
        coord_font = QFont("Segoe UI", max(8, round(self._cell_size * 0.12)), QFont.Weight.DemiBold)
        painter.setFont(coord_font)
        for column, label in enumerate("ABCDEFGH"):
            x = self._board_rect.left() + (column + 0.5) * self._cell_size
            painter.drawText(QRectF(x - self._cell_size / 2, self._board_rect.bottom() + 5,
                                    self._cell_size, 15), Qt.AlignmentFlag.AlignHCenter, label)
        for row in range(8):
            y = self._board_rect.top() + (7 - row + 0.5) * self._cell_size
            painter.drawText(QRectF(self._board_rect.left() - 18, y - 8, 15, 16),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, str(row + 1))

        painter.setPen(QPen(QColor("#D2B779"), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(self._board_rect, 7, 7)
        painter.end()

    def _draw_arrow(self, painter: QPainter, source: Position, target: Position, size: float) -> None:
        start = self._center(source)
        end = self._center(target)
        dx, dy = end.x() - start.x(), end.y() - start.y()
        length = math.hypot(dx, dy)
        if not length:
            return
        ux, uy = dx / length, dy / length
        tip = QPointF(start.x() + dx * 0.69, start.y() + dy * 0.69)
        base = QPointF(tip.x() - ux * size * 0.10, tip.y() - uy * size * 0.10)
        wing = size * 0.055
        polygon = QPolygonF([
            tip,
            QPointF(base.x() - uy * wing, base.y() + ux * wing),
            QPointF(base.x() + uy * wing, base.y() - ux * wing),
        ])
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#283843"))
        painter.drawPolygon(polygon)
        painter.restore()

    def _draw_knight(self, painter: QPainter, row: float, column: float) -> None:
        center = QPointF(
            self._board_rect.left() + (column + 0.5) * self._cell_size,
            self._board_rect.top() + (7 - row + 0.5) * self._cell_size,
        )
        radius = self._cell_size * 0.31
        painter.setPen(QPen(QColor("#D1B779"), max(1.5, self._cell_size * 0.025)))
        painter.setBrush(QColor("#F8F2E8"))
        painter.drawEllipse(center, radius, radius)
        if self._knight is not None and self._knight.isValid():
            icon_rect = QRectF(center.x() - radius * 0.69, center.y() - radius * 0.69,
                               radius * 1.38, radius * 1.38)
            self._knight.render(painter, icon_rect)
        else:
            painter.setPen(QColor("#25323A"))
            painter.setFont(QFont("DejaVu Sans", max(15, round(radius * 1.1))))
            painter.drawText(QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2),
                             Qt.AlignmentFlag.AlignCenter, "♞")

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt API name
        if self.interactive and event.button() == Qt.MouseButton.LeftButton and self._cell_size > 0:
            point = event.position()
            if self._board_rect.contains(point):
                column = int((point.x() - self._board_rect.left()) / self._cell_size)
                visual_row = int((point.y() - self._board_rect.top()) / self._cell_size)
                position = (7 - visual_row, column)
                if 0 <= position[0] < 8 and 0 <= position[1] < 8:
                    self.square_clicked.emit(position)
                    event.accept()
                    return
        super().mousePressEvent(event)


class MetricCard(QFrame):
    def __init__(self, title: str, value: str = "—", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("MetricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(3)
        self.title_label = QLabel(title.upper())
        self.title_label.setObjectName("MetricLabel")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("MetricValue")
        self.value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)


class TourInfoPanel(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("InfoPanel")
        self.setMinimumWidth(220)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 18, 16, 18)
        layout.setSpacing(12)
        title = QLabel("Tour Details")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self.move_card = MetricCard("Current move", "0 / 64")
        self.position_card = MetricCard("Knight position", "A1")
        self.visited_card = MetricCard("Visited squares", "0 / 64")
        self.time_card = MetricCard("Execution time", "—")
        self.metrics_grid = QGridLayout()
        self.metrics_grid.setSpacing(9)
        self.metrics_grid.addWidget(self.move_card, 0, 0)
        self.metrics_grid.addWidget(self.position_card, 0, 1)
        self.metrics_grid.addWidget(self.visited_card, 1, 0)
        self.metrics_grid.addWidget(self.time_card, 1, 1)
        layout.addLayout(self.metrics_grid)

        self.type_label = QLabel("OPEN TOUR")
        self.type_label.setObjectName("Eyebrow")
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("StatusValue")
        self.validation_label = QLabel("Validation: —")
        self.validation_label.setObjectName("Subtle")
        layout.addSpacing(2)
        layout.addWidget(self.type_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.validation_label)
        layout.addStretch(1)

    def update_details(
        self,
        *,
        move: int,
        position: str,
        visited: int,
        elapsed: float | None,
        closed: bool,
        status: str,
        validation: str,
    ) -> None:
        self.move_card.set_value(f"{move} / 64")
        self.position_card.set_value(position)
        self.visited_card.set_value(f"{visited} / 64")
        self.time_card.set_value(f"{elapsed:.3f} s" if elapsed is not None else "—")
        self.type_label.setText("CLOSED TOUR" if closed else "OPEN TOUR")
        self.status_label.setText(status)
        self.validation_label.setText(f"Validation: {validation}")


class KnightTourWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Knight's Tour | Graph Algorithms")
        self.setMinimumSize(900, 650)
        self.resize(1420, 920)
        self.setStyleSheet(STYLESHEET)

        self._tour_closed = False
        self._start: Position = (0, 0)
        self._route: list[Position] | None = None
        self._elapsed: float | None = None
        self._revealed_count = 0
        self._animation_progress = 0.0
        self._searching = False
        self._paused = False
        self._worker: TourSolverThread | None = None
        self._close_after_search = False

        self._animation_timer = QTimer(self)
        self._animation_timer.setInterval(16)
        self._animation_timer.timeout.connect(self._advance_animation)
        self._step_clock = QElapsedTimer()

        self._build_ui()
        self._refresh_details("Ready", "—")

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = self._build_sidebar()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(258)
        root_layout.addWidget(self.sidebar)

        workspace = QWidget()
        workspace_layout = QHBoxLayout(workspace)
        workspace_layout.setContentsMargins(22, 20, 22, 20)
        workspace_layout.setSpacing(16)

        self.board_panel = self._build_board_panel()
        self.info_panel = TourInfoPanel()
        self.info_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

        self.workspace_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.workspace_layout.setContentsMargins(0, 0, 0, 0)
        self.workspace_layout.setSpacing(16)
        self.workspace_layout.addWidget(self.board_panel, 1)
        self.workspace_layout.addWidget(self.info_panel)
        workspace_layout.addLayout(self.workspace_layout)
        root_layout.addWidget(workspace, 1)

        self.setCentralWidget(root)
        self._update_responsive_layout()

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 20, 22)
        layout.setSpacing(12)

        brand_mark = QLabel("♞")
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_mark.setStyleSheet(
            "background:#2A3945;color:#D8BC7E;border:1px solid #41515C;"
            "border-radius:14px;font-size:24pt;font-weight:700;"
        )
        brand_mark.setFixedSize(52, 52)
        layout.addWidget(brand_mark, 0, Qt.AlignmentFlag.AlignLeft)

        title = QLabel("Knight's Tour")
        title.setObjectName("AppTitle")
        subtitle = QLabel("GRAPH PATH VISUALIZER")
        subtitle.setObjectName("Eyebrow")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(18)

        type_label = QLabel("TOUR TYPE")
        type_label.setObjectName("Eyebrow")
        layout.addWidget(type_label)
        tour_row = QHBoxLayout()
        tour_row.setSpacing(7)
        self.open_button = QPushButton("Open")
        self.open_button.setObjectName("TourChoice")
        self.open_button.setCheckable(True)
        self.open_button.setChecked(True)
        self.closed_button = QPushButton("Closed")
        self.closed_button.setObjectName("TourChoice")
        self.closed_button.setCheckable(True)
        self.tour_group = QButtonGroup(self)
        self.tour_group.setExclusive(True)
        self.tour_group.addButton(self.open_button, 0)
        self.tour_group.addButton(self.closed_button, 1)
        tour_row.addWidget(self.open_button)
        tour_row.addWidget(self.closed_button)
        layout.addLayout(tour_row)
        self.tour_group.idClicked.connect(self._choose_tour_type)

        layout.addSpacing(7)
        start_label = QLabel("STARTING POSITION")
        start_label.setObjectName("Eyebrow")
        layout.addWidget(start_label)
        self.position_combo = QComboBox()
        self.position_combo.setMaxVisibleItems(10)
        self.position_combo.addItems([f"{file}{rank}" for rank in range(1, 9) for file in "ABCDEFGH"])
        self.position_combo.setCurrentText("A1")
        self.position_combo.currentTextChanged.connect(self._position_selected)
        layout.addWidget(self.position_combo)
        hint = QLabel("Select a square on the board or choose a coordinate here.")
        hint.setObjectName("Subtle")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        layout.addSpacing(8)
        speed_label = QLabel("ANIMATION SPEED")
        speed_label.setObjectName("Eyebrow")
        layout.addWidget(speed_label)
        self.speed_combo = QComboBox()
        self.speed_combo.addItem("Slow · 800 ms per move", 800)
        self.speed_combo.addItem("Normal · 420 ms per move", 420)
        self.speed_combo.addItem("Fast · 160 ms per move", 160)
        self.speed_combo.setCurrentIndex(1)
        layout.addWidget(self.speed_combo)

        layout.addSpacing(12)
        self.start_button = QPushButton("Start tour")
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.clicked.connect(self.start_tour)
        layout.addWidget(self.start_button)

        playback_row = QHBoxLayout()
        playback_row.setSpacing(8)
        self.pause_button = QPushButton("Pause")
        self.pause_button.setEnabled(False)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.reset_button = QPushButton("Reset")
        self.reset_button.clicked.connect(self.reset_tour)
        playback_row.addWidget(self.pause_button, 1)
        playback_row.addWidget(self.reset_button, 1)
        layout.addLayout(playback_row)

        self.full_route_button = QPushButton("Show full route")
        self.full_route_button.setEnabled(False)
        self.full_route_button.clicked.connect(self.show_full_route)
        layout.addWidget(self.full_route_button)

        layout.addStretch(1)
        footer = QLabel("Backtracking  ·  Warnsdorff heuristic")
        footer.setObjectName("Subtle")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        return sidebar

    def _build_board_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("BoardPanel")
        panel.setMinimumWidth(400)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title_column = QVBoxLayout()
        heading = QLabel("Tour Path")
        heading.setObjectName("SectionTitle")
        caption = QLabel("64 squares · no repeats · legal knight moves")
        caption.setObjectName("Subtle")
        title_column.addWidget(heading)
        title_column.addWidget(caption)
        header.addLayout(title_column)
        header.addStretch(1)
        self.board_position_badge = QLabel("A1")
        self.board_position_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.board_position_badge.setStyleSheet(
            "background:#293945;color:#E8D5AD;border:1px solid #495A62;"
            "border-radius:9px;padding:7px 12px;font-weight:700;"
        )
        header.addWidget(self.board_position_badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.board = ChessboardWidget()
        self.board.square_clicked.connect(self._board_square_selected)
        layout.addWidget(self.board, 1)
        return panel

    def _update_responsive_layout(self) -> None:
        if not hasattr(self, "workspace_layout"):
            return
        direction = (
            QBoxLayout.Direction.LeftToRight
            if self.width() >= 1220
            else QBoxLayout.Direction.TopToBottom
        )
        self.workspace_layout.setDirection(direction)
        if direction == QBoxLayout.Direction.LeftToRight:
            self.info_panel.setMinimumHeight(0)
            self.info_panel.setMaximumHeight(16777215)
        else:
            self.info_panel.setMinimumHeight(208)
            self.info_panel.setMaximumHeight(252)

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt API name
        super().resizeEvent(event)
        self._update_responsive_layout()

    def _choose_tour_type(self, selected_id: int) -> None:
        self._tour_closed = selected_id == 1
        if self._route is not None:
            self.reset_tour()
        if self._route is None:
            self._refresh_details("Ready", "—")

    def _position_selected(self, coordinate: str) -> None:
        if self._searching or self._animation_timer.isActive() or self._paused:
            return
        self._start = parse_coordinate(coordinate)
        if self._route is not None:
            self.reset_tour()
        self.board.set_start_position(self._start)
        self.board_position_badge.setText(coordinate)
        if self._route is None:
            self._refresh_details("Ready", "—")

    def _board_square_selected(self, position: Position) -> None:
        if self._searching or self._animation_timer.isActive() or self._paused:
            return
        coordinate = format_coordinate(position)
        self.position_combo.setCurrentText(coordinate)
        self._start = position
        self.board.set_start_position(position)
        self.board_position_badge.setText(coordinate)
        if self._route is None:
            self.info_panel.position_card.set_value(coordinate)

    def start_tour(self) -> None:
        if self._searching:
            return
        self._animation_timer.stop()
        self._paused = False
        self._route = None
        self._elapsed = None
        self._revealed_count = 0
        self._animation_progress = 0.0
        self.board.set_route(None, self._tour_closed, 0, 0.0)
        self.board.set_interactive(False)
        self._searching = True
        self._set_configuration_enabled(False)
        self.pause_button.setEnabled(False)
        self.full_route_button.setEnabled(False)
        self._refresh_details("Searching…", "—")

        self._worker = TourSolverThread(self._start, self._tour_closed, self)
        self._worker.completed.connect(self._solver_completed)
        self._worker.finished.connect(self._solver_thread_finished)
        self._worker.start()

    def _solver_completed(self, route: object, elapsed: float, error: str) -> None:
        self._searching = False
        self._elapsed = elapsed
        if error:
            self._route = None
            self._set_configuration_enabled(True)
            self.board.set_interactive(True)
            self._refresh_details("Solver error", "FAILED")
            self.info_panel.validation_label.setToolTip(error)
            return
        if route is None:
            self._route = None
            self._set_configuration_enabled(True)
            self.board.set_interactive(True)
            self._refresh_details("No solution found", "—")
            return

        self._route = list(route)
        if not validate_solution(self._route, closed=self._tour_closed):
            self._route = None
            self._set_configuration_enabled(True)
            self.board.set_interactive(True)
            self._refresh_details("Validation failed", "FAILED")
            return

        self._revealed_count = 1
        self._animation_progress = 0.0
        self.board.set_route(self._route, self._tour_closed, 1, 0.0)
        self.board.set_interactive(False)
        self._set_configuration_enabled(False, allow_speed=True, allow_reset=True)
        self.pause_button.setEnabled(True)
        self.pause_button.setText("Pause")
        self.full_route_button.setEnabled(True)
        self._refresh_details("Animating", "VALID")
        self._step_clock.start()
        self._animation_timer.start()

    def _solver_thread_finished(self) -> None:
        worker = self.sender()
        if worker is self._worker:
            self._worker = None
        if isinstance(worker, TourSolverThread):
            worker.deleteLater()
        if self._close_after_search:
            self._close_after_search = False
            self.close()

    def _advance_animation(self) -> None:
        if self._route is None:
            self._animation_timer.stop()
            return
        elapsed_ms = max(1, self._step_clock.restart())
        duration_ms = int(self.speed_combo.currentData())
        self._animation_progress += elapsed_ms / duration_ms
        while self._animation_progress >= 1.0 and self._revealed_count < len(self._route):
            self._animation_progress -= 1.0
            self._revealed_count += 1
        if self._revealed_count >= len(self._route):
            self._revealed_count = len(self._route)
            self._animation_progress = 0.0
            self._animation_timer.stop()
            self._paused = False
            self.pause_button.setText("Pause")
            self.pause_button.setEnabled(False)
            self.board.set_interactive(True)
            self._set_configuration_enabled(True)
            self._refresh_details("Complete", "VALID")
        else:
            self._refresh_details("Animating", "VALID")
        self.board.set_animation_state(self._revealed_count, self._animation_progress)

    def toggle_pause(self) -> None:
        if not self._route:
            return
        if self._animation_timer.isActive():
            self._animation_timer.stop()
            self._paused = True
            self.pause_button.setText("Resume")
            self.board.set_interactive(False)
            self._refresh_details("Paused", "VALID")
        elif self._paused and self._revealed_count < len(self._route):
            self._paused = False
            self.pause_button.setText("Pause")
            self.board.set_interactive(False)
            self._step_clock.start()
            self._animation_timer.start()
            self._refresh_details("Animating", "VALID")

    def show_full_route(self) -> None:
        if not self._route:
            return
        self._animation_timer.stop()
        self._paused = False
        self._revealed_count = len(self._route)
        self._animation_progress = 0.0
        self.board.set_animation_state(self._revealed_count, 0.0)
        self.board.set_interactive(True)
        self._set_configuration_enabled(True)
        self.pause_button.setText("Pause")
        self.pause_button.setEnabled(False)
        self.full_route_button.setEnabled(True)
        self._refresh_details("Complete · full route", "VALID")

    def reset_tour(self) -> None:
        if self._searching:
            return
        self._animation_timer.stop()
        self._paused = False
        self._route = None
        self._elapsed = None
        self._revealed_count = 0
        self._animation_progress = 0.0
        self.board.set_route(None, self._tour_closed, 0, 0.0)
        self.board.set_start_position(self._start)
        self.board.set_interactive(True)
        self.pause_button.setText("Pause")
        self.pause_button.setEnabled(False)
        self.full_route_button.setEnabled(False)
        self._set_configuration_enabled(True)
        self._refresh_details("Ready", "—")

    def _set_configuration_enabled(
        self,
        enabled: bool,
        allow_speed: bool = False,
        allow_reset: bool = False,
    ) -> None:
        self.open_button.setEnabled(enabled)
        self.closed_button.setEnabled(enabled)
        self.position_combo.setEnabled(enabled)
        self.speed_combo.setEnabled(enabled or allow_speed)
        self.start_button.setEnabled(enabled)
        self.reset_button.setEnabled(enabled or allow_reset)
        route_complete = self._route is not None and self._revealed_count >= len(self._route)
        self.board.set_interactive(enabled and (self._route is None or route_complete))

    def _refresh_details(self, status: str, validation: str) -> None:
        visible = min(self._revealed_count, len(self._route)) if self._route else 0
        if self._route and visible > 0:
            index = min(visible - 1, len(self._route) - 1)
            position_text = format_coordinate(self._route[index])
            if self._animation_progress > 0 and index + 1 < len(self._route):
                position_text += " → " + format_coordinate(self._route[index + 1])
        else:
            position_text = format_coordinate(self._start)
        current_move = min(64, visible + (1 if self._animation_progress > 0 else 0))
        self.info_panel.update_details(
            move=current_move,
            position=position_text,
            visited=visible,
            elapsed=self._elapsed,
            closed=self._tour_closed,
            status=status,
            validation=validation,
        )
        self.board_position_badge.setText(position_text)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API name
        if self._worker is not None and self._worker.isRunning():
            self._close_after_search = True
            event.ignore()
            return
        self._animation_timer.stop()
        event.accept()


def launch_gui() -> int:
    application = QApplication.instance() or QApplication(sys.argv)
    application.setApplicationName("Knight's Tour")
    application.setStyle("Fusion")
    window = KnightTourWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(launch_gui())
