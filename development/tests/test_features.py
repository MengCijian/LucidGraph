import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt, QEvent, QPointF
from PySide6.QtGui import QEnterEvent, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop.about import ABOUT_TEXT, AUTOVIZ_URL, AUTHOR_URL
from desktop.data import load_table, InputError
from desktop.paths import prepare_runtime, app_root
from desktop.plotting import draw_xy
from desktop.ui import MainWindow

ROOT = Path(__file__).resolve().parents[1]
SOURCE = app_root() / "samples/VO2_热滞回线_模拟.csv"


class FeaturesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def test_example_schema_and_provenance(self):
        frame, _ = load_table(str(SOURCE))
        self.assertEqual(frame.shape, (302, 3))
        self.assertEqual(list(frame.columns), ["温度（°C）", "电阻（Ω）", "过程"])
        self.assertEqual(list(frame["过程"].unique()), ["升温", "降温"])
        self.assertTrue(frame.loc[frame["过程"] == "升温", "温度（°C）"].is_monotonic_increasing)
        self.assertTrue(frame.loc[frame["过程"] == "降温", "温度（°C）"].is_monotonic_decreasing)
        self.assertTrue((frame["电阻（Ω）"] > 0).all())
        meta_path = SOURCE.with_suffix(".json")
        if not meta_path.is_file():
            meta_path = ROOT / "assets" / "vo2_sample.json"
        info = json.loads(meta_path.read_text(encoding="utf-8"))
        self.assertTrue(info["synthetic"])
        self.assertEqual(info["data_sha256"], hashlib.sha256(SOURCE.read_bytes()).hexdigest())

    def test_sample_defaults_and_empty_selection(self):
        self.window.open_sample()
        self.assertEqual(self.window.selected_chart_types(), ["line"])
        self.assertEqual(self.window.x_combo.currentData(), "温度（°C）")
        self.assertEqual(self.window.y_combo.currentData(), "电阻（Ω）")
        self.assertEqual(self.window.group_combo.currentData(), "过程")
        self.assertTrue(self.window.log_y.isChecked())
        self.assertIn("模拟", self.window.preview_note.text())
        self.assertEqual(self.window.status_label.text(), "已加载VO2热滞回线数据！")
        self.window.chart_types["line"].setChecked(False)
        self.window.generate()
        self.assertIsNone(self.window.process)
        self.assertIn("至少勾选一种图表", self.window.status_label.text())

    def test_waterfall_sample_defaults(self):
        self.window.open_waterfall_sample()
        self.assertEqual(self.window.selected_chart_types(), ["waterfall3d"])
        self.assertEqual(self.window.x_combo.currentData(), "波数 (cm⁻¹)")
        self.assertEqual(self.window.y_combo.currentData(), "强度 (a.u.)")
        self.assertEqual(self.window.group_combo.currentData(), "温度 (K)")
        self.assertFalse(self.window.log_y.isChecked())
        self.assertIn("3D瀑布", self.window.status_label.text())

    def test_requested_types_reach_worker(self):
        self.window.open_sample()
        self.assertNotIn("violin", self.window.chart_types)
        self.assertNotIn("category", self.window.chart_types)
        self.assertEqual(self.window.chart_types["waterfall3d"].text(), "3D瀑布图")
        self.assertEqual(self.window.chart_types["line_scatter"].text(), "点线图")
        self.window.chart_types["line_scatter"].setChecked(True)
        self.window.chart_types["waterfall3d"].setChecked(True)
        self.window.generate()
        request = json.loads((self.window.job_dir / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(request["chart_types"], ["line", "line_scatter", "waterfall3d"])
        self.assertEqual((request["x"], request["y"], request["group"]), ("温度（°C）", "电阻（Ω）", "过程"))

    def test_sample_button_cannot_change_running_task(self):
        source = ROOT / "tests/fixtures/01_numeric.csv"
        self.window.load_file(str(source))
        original = self.window.frame.copy(deep=True)
        self.window.generate()
        self.assertTrue(self.window.is_running())
        self.window.open_sample()
        self.assertEqual(self.window.source, str(source.resolve()))
        self.assertTrue(self.window.frame.equals(original))
        self.assertFalse(self.window._sample_demo)

    def test_popup_hover_and_click(self):
        button = self.window.info_button
        local = QPointF(button.rect().center())
        event = QEnterEvent(local, local, QPointF(button.mapToGlobal(button.rect().center())))
        QApplication.sendEvent(button, event)
        self.assertTrue(button.popup.isVisible())
        self.assertEqual(button.popup.browser.toPlainText().replace("\n", ""), ABOUT_TEXT)
        document = button.popup.browser.document()
        self.assertEqual(document.begin().layout().lineCount(), 2)
        self.assertLess(button.popup.height(), 80)
        self.assertLess(button.popup.width(), 300)
        self.assertLessEqual(button.popup.height() - document.size().height(), 18)
        self.assertNotIn("Ctrl", button.popup.browser.toPlainText())
        brand_center = self.window.about_button.mapTo(self.window, self.window.about_button.rect().center()).y()
        icon_center = button.mapTo(self.window, button.rect().center()).y()
        self.assertLessEqual(abs(brand_center - icon_center), 1)
        sidebar = self.window.brand_label.parentWidget()
        sidebar_x = sidebar.mapTo(self.window, sidebar.rect().center()).x()
        title_x = self.window.brand_label.mapTo(self.window, self.window.brand_label.rect().center()).x()
        about_bounds = self.window.about_button.geometry().united(button.geometry())
        about_x = sidebar.mapTo(self.window, about_bounds.center()).x()
        self.assertLessEqual(abs(title_x - sidebar_x), 1)
        self.assertLessEqual(abs(about_x - sidebar_x), 1)
        button.popup.hide()
        QTest.mouseClick(button, Qt.LeftButton)
        self.assertTrue(button.popup.isVisible())

    def test_link_mouse_gestures_require_ctrl(self):
        self.window.info_button.show_info()
        browser = self.window.info_button.popup.browser
        self.app.processEvents()
        with patch("desktop.about.QDesktopServices.openUrl", return_value=True) as launch:
            for label, expected in (("AutoViz", AUTOVIZ_URL), ("@舆雪紅妝", AUTHOR_URL)):
                cursor = browser.document().find(label)
                self.assertFalse(cursor.isNull())
                cursor.setPosition(cursor.selectionStart() + 1)
                point = browser.cursorRect(cursor).center()
                self.assertEqual(browser.anchorAt(point), expected)
                count = launch.call_count
                QTest.mouseClick(browser.viewport(), Qt.LeftButton, Qt.NoModifier, point)
                self.assertEqual(launch.call_count, count)
                QTest.mouseClick(browser.viewport(), Qt.LeftButton, Qt.ControlModifier, point)
                self.assertEqual(launch.call_count, count + 1)
                self.assertEqual(launch.call_args.args[0].toString(), expected)

    def test_xy_axes_branch_order_and_log_scale(self):
        prepare_runtime()
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import font_manager
        import matplotlib.pyplot as plt
        font = ROOT / "assets/NotoSansCJKsc-Regular.otf"
        font_manager.fontManager.addfont(str(font))
        matplotlib.rcParams["font.family"] = [font_manager.FontProperties(fname=str(font)).get_name()]
        frame, _ = load_table(str(SOURCE))
        original = frame.copy(deep=True)
        captured = []
        subplots = plt.subplots
        def capture(*args, **kwargs):
            figure, axes = subplots(*args, **kwargs)
            captured.append(axes)
            return figure, axes
        request = {"x": "温度（°C）", "y": "电阻（Ω）", "group": "过程", "log_y": True}
        with tempfile.TemporaryDirectory(dir=ROOT / "work") as directory:
            with patch("matplotlib.pyplot.subplots", side_effect=capture):
                draw_xy(frame, request, "line", Path(directory), {"type": "automatic"}, synthetic=True)
        axes = captured[0]
        self.assertEqual((axes.get_xlabel(), axes.get_ylabel()), (request["x"], request["y"]))
        self.assertEqual(axes.get_yscale(), "log")
        self.assertEqual([line.get_label() for line in axes.lines], ["升温", "降温"])
        self.assertEqual((axes.lines[0].get_xdata()[0], axes.lines[0].get_xdata()[-1]), (25, 100))
        self.assertEqual((axes.lines[1].get_xdata()[0], axes.lines[1].get_xdata()[-1]), (100, 25))
        self.assertTrue(frame.equals(original))


if __name__ == "__main__":
    unittest.main()
