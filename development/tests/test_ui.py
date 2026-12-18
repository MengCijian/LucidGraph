"""Check LucidGraph widgets, screen sizing, and actual worker errors."""
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QProcess, QRect
from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from desktop.ui import MainWindow, _format_fit_line, fitted_window_rect
ROOT = Path(__file__).resolve().parents[1]

class WindowTests(unittest.TestCase):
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
    def test_sheet_selection_and_field_selection(self):
        self.window.load_file(str(ROOT / "tests" / "fixtures" / "04_多工作表.xlsx"))
        self.assertEqual(self.window.frame.shape, (120, 3))
        self.window.sheet_combo.setCurrentText("混合数据")
        self.assertEqual(self.window.frame.shape, (120, 5))
        self.window.toggle_columns()
        self.window.generate()
        self.assertFalse(self.window.is_running())
        self.assertIn("至少选择", self.window.status_label.text())
    def test_name_and_removed_controls(self):
        self.assertEqual(self.window.windowTitle(), "LucidGraph")
        self.assertFalse(hasattr(self.window, "cancel_button"))
        self.assertFalse(hasattr(self.window, "cancel"))
        texts = [w.text() for kind in (QLabel, QPushButton) for w in self.window.findChildren(kind)]
        for removed in ("取消任务", "免安装", "便携", "使用流程", "操作步骤", "AutoViz", "AutoDesktop"):
            self.assertFalse(any(removed in text for text in texts), removed)
        empty_texts = [w.text() for kind in (QLabel, QPushButton) for w in self.window.empty_page.findChildren(kind)]
        self.assertFalse(any("示例" in text for text in empty_texts), empty_texts)
        self.assertTrue(self.window.sample_button.isEnabled())

    def test_fit_summary_formatting_and_reload_preserves_state(self):
        line = _format_fit_line({
            "method": "linear", "curve": "电阻", "points": 10,
            "parameters": {"slope": 2.5, "intercept": -1.5}, "r_squared": 0.9987, "rmse": 0.042,
        })
        self.assertIn("y = 2.5·x - 1.5", line)
        self.assertIn("R² = 0.9987", line)
        self.assertIn("RMSE = 0.042", line)

        self.window.open_sample()
        self.window.curve_limits = {"x": {"min": 20.0, "max": 110.0}}
        self.window.chart_types["scatter"].setChecked(True)
        self.window.reload_current_file()
        self.assertEqual(self.window.x_combo.currentData(), "温度（°C）")
        self.assertEqual(self.window.y_combo.currentData(), "电阻（Ω）")
        self.assertEqual(self.window.group_combo.currentData(), "过程")
        self.assertTrue(self.window.log_y.isChecked())
        self.assertTrue(self.window.chart_types["scatter"].isChecked())
        self.assertEqual(self.window.curve_limits, {"x": {"min": 20.0, "max": 110.0}})
    def test_screen_fraction_and_center(self):
        screen = self.window.screen().availableGeometry()
        self.assertAlmostEqual(self.window.width() / screen.width(), 0.8, delta=0.01)
        self.assertAlmostEqual(self.window.height() / screen.height(), 0.8, delta=0.01)
        expected = fitted_window_rect(QRect(-1920, 80, 1920, 1040))
        self.assertEqual((expected.width(), expected.height()), (1536, 832))
        self.assertEqual(expected.center(), QRect(-1920, 80, 1920, 1040).center())
    def test_real_worker_error_uses_exact_caption(self):
        self.window.load_file(str(ROOT / "tests" / "fixtures" / "06_constant.csv"))
        self.window.generate()
        self.assertTrue(self.window.process.waitForFinished(20000))
        self.app.processEvents()
        self.assertEqual(self.window.status_label.text(), "当前任务出错！")
        self.assertEqual(self.window.chart_image.text(), "当前任务出错！")
        self.assertIn("错误详情", self.window.log.toPlainText())
        self.assertTrue(self.window.run_button.isEnabled())
        self.assertFalse(self.window.export_button.isEnabled())
    def test_abrupt_exit_uses_same_caption(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "work") as directory:
            self.window.job_dir = Path(directory)
            self.window.finished(12, None)
            self.assertEqual(self.window.status_label.text(), "当前任务出错！")
    def test_close_reaps_owned_worker(self):
        self.window.load_file(str(ROOT / "tests" / "fixtures" / "01_numeric.csv"))
        self.window.generate()
        deadline = time.monotonic() + 10
        while self.window.process.state() == QProcess.Starting and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertTrue(self.window.is_running())
        self.window.close()
        self.app.processEvents()
        self.assertFalse(self.window.is_running())
if __name__ == "__main__":
    unittest.main()
