import importlib.util
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PYSIDE_AVAILABLE = importlib.util.find_spec("PySide6") is not None
if PYSIDE_AVAILABLE:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QBoxLayout

    from knights_tour_gui import KnightTourWindow
    from knights_tour_validation import validate_solution


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is required for desktop GUI tests")
class KnightTourGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = KnightTourWindow()
        self.window.show()
        self.application.processEvents()

    def tearDown(self):
        if self.window._worker is not None and self.window._worker.isRunning():
            self.window._worker.wait(3000)
        self.window.close()
        self.application.processEvents()

    def test_layout_renders_at_wide_and_compact_sizes(self):
        self.window.resize(1420, 920)
        self.application.processEvents()
        self.assertEqual(self.window.workspace_layout.direction(), QBoxLayout.Direction.LeftToRight)
        wide_image = self.window.grab().toImage()
        self.assertFalse(wide_image.isNull())
        self.assertGreater(self.window.board.width(), 400)

        self.window.resize(1000, 760)
        self.application.processEvents()
        self.assertEqual(self.window.workspace_layout.direction(), QBoxLayout.Direction.TopToBottom)
        compact_image = self.window.grab().toImage()
        self.assertFalse(compact_image.isNull())
        self.assertGreater(self.window.board.width(), 300)
        self.assertGreater(self.window.board.height(), 300)

    def test_board_click_updates_start_selector(self):
        target = self.window.board._center((4, 3))
        QTest.mouseClick(self.window.board, Qt.MouseButton.LeftButton,
                         pos=target.toPoint())
        self.application.processEvents()
        self.assertEqual(self.window.position_combo.currentText(), "D5")
        self.assertEqual(self.window._start, (4, 3))

    def test_worker_animation_pause_full_route_and_reset(self):
        self.window.speed_combo.setCurrentIndex(2)
        self.window.start_tour()
        for _ in range(1000):
            self.application.processEvents()
            if not self.window._searching:
                break
            QTest.qWait(5)
        self.assertIsNotNone(self.window._route)
        self.assertTrue(validate_solution(self.window._route, closed=False))
        self.assertTrue(self.window.pause_button.isEnabled())

        self.window.toggle_pause()
        self.assertTrue(self.window._paused)
        self.assertEqual(self.window.pause_button.text(), "Resume")
        self.window.toggle_pause()
        self.assertFalse(self.window._paused)
        self.window.show_full_route()
        self.assertEqual(self.window._revealed_count, 64)
        self.assertTrue(validate_solution(self.window._route, closed=False))

        self.window.reset_tour()
        self.assertIsNone(self.window._route)
        self.assertEqual(self.window._revealed_count, 0)

    def test_closed_tour_uses_and_displays_a_closed_solver_route(self):
        self.window.closed_button.click()
        self.window.start_tour()
        for _ in range(1000):
            self.application.processEvents()
            if not self.window._searching:
                break
            QTest.qWait(5)
        self.assertIsNotNone(self.window._route)
        self.assertTrue(validate_solution(self.window._route, closed=True))
        self.window.show_full_route()
        self.assertTrue(self.window.board.closed)
        self.assertEqual(self.window._revealed_count, 64)

if __name__ == "__main__":
    unittest.main()
