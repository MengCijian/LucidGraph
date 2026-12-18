"""Tests for multi-format export, canvas sizing, themes, errorbars, log-X, 3D spacing and font mapping."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from desktop.paths import prepare_runtime
prepare_runtime()
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from PIL import Image
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog

from desktop import scientific_style as style
from desktop.curve_dialog import CurveDialog
from desktop.data import InputError
from desktop.engine import run_job
from desktop.plotting import draw_xy
from desktop.style_options import normalize_style
from desktop.ui import MainWindow

ROOT = Path(__file__).resolve().parents[1]


class ExportAndStyleTests(unittest.TestCase):
    def setUp(self):
        style.configure(ROOT / "assets/NotoSansCJKsc-Regular.otf")

    def tearDown(self):
        plt.close("all")

    def test_chinese_font_key_migration_and_no_arial_hijack(self):
        migrated = normalize_style({"chinese_font": "Arial", "english_font": "Times New Roman"})
        self.assertEqual(migrated["chinese_font"], "Noto Sans CJK SC")
        notes = style.configure(
            ROOT / "assets/NotoSansCJKsc-Regular.otf",
            {"chinese_font": "Noto Sans CJK SC", "english_font": "Times New Roman"},
        )
        self.assertEqual(notes, [])
        self.assertEqual(style.FONTS[0], "Times New Roman")
        self.assertNotIn("Arial", style.FONTS)
        self.assertTrue(any("Noto Sans CJK" in name for name in style.FONTS))

    def test_multi_format_export_dpi_transparent_and_svg_editable_text(self):
        source = ROOT / "tests/fixtures/01_numeric.csv"
        with tempfile.TemporaryDirectory(dir=ROOT / "work") as directory:
            job_dir = Path(directory)
            result = run_job(
                {
                    "source": str(source),
                    "chart_types": ["line"],
                    "x": "temperature",
                    "y": "pressure",
                    "export_formats": ["png", "svg", "pdf", "tiff", "eps", "jpg"],
                    "dpi": 300,
                    "svg_fonttype": "none",
                    "transparent": True,
                    "size_preset": "double_col",
                    "frame_style": "open_out",
                    "palette": "npg",
                    "line_style_mode": "solid",
                    "chart_title": "Test Title",
                    "panel_tag": "(a)",
                    "rasterize_data": True,
                },
                job_dir,
            )
            self.assertEqual(result["state"], "success", result.get("message"))
            chart = result["charts"][0]
            for fmt in ("png", "svg", "pdf", "tiff", "eps", "jpg"):
                self.assertIn(fmt, chart["formats"])
                path = job_dir / chart["formats"][fmt]
                self.assertTrue(path.is_file() and path.stat().st_size > 0, fmt)

            with Image.open(job_dir / chart["formats"]["png"]) as png_img:
                self.assertEqual(png_img.mode, "RGBA")
                self.assertEqual(png_img.getpixel((0, 0))[3], 0)
                self.assertAlmostEqual(png_img.info["dpi"][0], 300, delta=0.2)
                self.assertAlmostEqual(png_img.size[0], round(175 / 25.4 * 300), delta=2)

            with Image.open(job_dir / chart["formats"]["tiff"]) as tif_img:
                self.assertEqual(tif_img.info.get("compression"), "tiff_lzw")

            svg_text = (job_dir / chart["formats"]["svg"]).read_text(encoding="utf-8")
            self.assertIn("<text", svg_text)
            self.assertIn("Test Title", svg_text)
            self.assertTrue(any("EPS" in note for note in result["notes"]))

    def test_log_x_errorbars_open_frame_and_custom_curve_style(self):
        frame = pd.DataFrame({
            "freq": [1.0, 10.0, 100.0, 1000.0],
            "amp": [10.0, 25.0, 60.0, 120.0],
            "err": [1.0, 2.0, 4.0, 8.0],
        })
        captured = []

        def capture(figure, filename):
            style.apply(
                figure,
                "line_scatter",
                style_options={
                    "frame_style": "open_out",
                    "palette": "okabe_ito",
                    "line_style_mode": "solid",
                    "legend_loc": "upper left",
                    "legend_frame": True,
                    "chart_title": "Bode Response",
                    "panel_tag": "(b)",
                },
            )
            figure.canvas.draw()
            captured.append(figure)

        request = {
            "log_x": True,
            "log_y": True,
            "series": [
                {
                    "x": "freq",
                    "y": "amp",
                    "yerr": "err",
                    "axis": "left",
                    "fit": "none",
                    "color": "#aa2233",
                    "linestyle": ":",
                }
            ],
            "legend_loc": "upper left",
            "legend_frame": True,
        }
        with patch.object(Figure, "savefig", capture):
            draw_xy(frame, request, "line_scatter", ROOT / "work", {"type": "automatic"})

        fig = captured[0]
        ax = fig.axes[0]
        self.assertEqual(ax.get_xscale(), "log")
        self.assertEqual(ax.get_yscale(), "log")
        self.assertFalse(ax.spines["top"].get_visible())
        self.assertFalse(ax.spines["right"].get_visible())
        self.assertEqual(ax.yaxis.get_major_ticks()[0]._tickdir, "out")
        self.assertEqual(ax.lines[0].get_color(), "#aa2233")
        self.assertEqual(ax.lines[0].get_linestyle(), ":")
        self.assertGreaterEqual(len(ax.containers), 1)
        self.assertTrue(ax.get_legend().get_frame_on())
        self.assertEqual(ax.get_title(), "Bode Response")
        self.assertTrue(any(t.get_text() == "(b)" for t in fig.texts))

        bad_err = frame.copy()
        bad_err.loc[0, "err"] = -1.0
        with self.assertRaises(InputError):
            draw_xy(bad_err, request, "line", ROOT / "work", {"type": "automatic"})

    def test_waterfall3d_compact_labelpad_and_custom_view(self):
        frame = pd.DataFrame({
            "波数": [100.0, 200.0, 300.0] * 3,
            "强度": [10.0, 80.0, 20.0, 15.0, 70.0, 25.0, 20.0, 60.0, 30.0],
            "温度": ["300 K"] * 3 + ["400 K"] * 3 + ["500 K"] * 3,
        })
        captured = []
        opts = {
            "waterfall_elev": 32.0,
            "waterfall_azim": -40.0,
            "waterfall_fill_alpha": 0.35,
            "cmap": "viridis",
        }

        def capture(figure, filename):
            style.apply(figure, "waterfall3d", style_options=opts)
            captured.append(figure)

        with patch.object(Figure, "savefig", capture):
            from desktop.plotting import draw_waterfall3d
            draw_waterfall3d(
                frame,
                {"x": "波数", "y": "强度", "group": "温度", **opts},
                ROOT / "work",
                {"type": "automatic"},
            )
        ax = captured[0].axes[0]
        self.assertAlmostEqual(ax.elev, 32.0)
        self.assertAlmostEqual(ax.azim, -40.0)
        self.assertLessEqual(ax.xaxis.labelpad, 0.0)
        self.assertLessEqual(ax.yaxis.labelpad, 0.0)
        self.assertLessEqual(ax.zaxis.labelpad, 0.0)
        self.assertTrue(any(getattr(c, "_lucidgraph_left_z_spine", False) for c in ax.collections))
        left_spine = next(c for c in ax.collections if getattr(c, "_lucidgraph_left_z_spine", False))
        # 验证左侧竖轴线为柔和淡灰色（灰度亮度 > 0.65，而非纯黑）
        rgba = left_spine.get_color()[0]
        self.assertGreater(float(rgba[0]), 0.65)
        self.assertEqual(len(ax.lines), 3)

    def test_reuse_last_plot_settings_and_equal_column_table(self):
        app = QApplication.instance() or QApplication([])
        window = MainWindow()
        try:
            window.resize(1180, 720)
            window.load_file(str(ROOT / "tests/fixtures/01_numeric.csv"))
            window.show()
            app.processEvents()
            window._fit_data_table()

            # 一般 3 列数据应等列宽分布（列宽差不超过 2 像素）
            widths = [window.table.columnWidth(i) for i in range(window.table.columnCount())]
            self.assertEqual(len(widths), 3)
            self.assertLessEqual(max(widths) - min(widths), 2)

            # 模拟上一幅图的绘图配置并捕获
            window.chart_types["scatter"].setChecked(True)
            window.chart_types["line"].setChecked(False)
            window.log_y.setChecked(True)
            window.curve_labels = {"x": "Temp (K)"}
            window._last_plot_config = window._capture_current_plot_config()

            # 开启沿用时，重新加载同结构文件默认沿用上一幅图设置
            window.plot_style["reuse_last_plot_settings"] = True
            window.load_file(str(ROOT / "tests/fixtures/01_numeric.csv"))
            self.assertEqual(window.selected_chart_types(), ["scatter"])
            self.assertTrue(window.log_y.isChecked())
            self.assertEqual(window.curve_labels, {"x": "Temp (K)"})

            # 关闭沿用时，加载文件恢复默认设置
            window.plot_style["reuse_last_plot_settings"] = False
            window.load_file(str(ROOT / "tests/fixtures/01_numeric.csv"))
            self.assertEqual(window.selected_chart_types(), ["line"])
            self.assertFalse(window.log_y.isChecked())
            self.assertEqual(window.curve_labels, {})
        finally:
            window.close()
            window.deleteLater()
            app.processEvents()

    def test_dialog_presets_and_export_tab_apply_to_window(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QScrollArea
        from desktop.widgets import AnimatedComboBox

        app = QApplication.instance() or QApplication([])
        window = MainWindow()
        errors = []
        try:
            window.open_sample()
            window.show()
            app.processEvents()
            # 主界面不显示“对数Y”复选框，统一收口到「曲线、坐标与拟合」弹窗
            self.assertFalse(window.log_y.isVisible())
            self.assertIsInstance(window.x_combo, AnimatedComboBox)

            def apply_changes():
                dialog = app.activeModalWidget()
                try:
                    self.assertIsInstance(dialog, CurveDialog)
                    self.assertEqual(dialog.tabs.count(), 3)
                    self.assertEqual(dialog.log_left.text(), "左纵轴对数")
                    self.assertTrue(dialog.log_left.isChecked())
                    dialog.log_left.setChecked(False)
                    # 验证「样式与配色」滚动条位于左侧（RightToLeft 容器）
                    style_scrolls = dialog.tabs.widget(1).findChildren(QScrollArea)
                    self.assertTrue(style_scrolls and style_scrolls[0].layoutDirection() == Qt.RightToLeft)
                    self.assertIsInstance(dialog.palette_combo, AnimatedComboBox)
                    dialog.apply_preset("nature_modern")
                    dialog.format_checks["tiff"].setChecked(True)
                    dialog.dpi_combo.setCurrentIndex(dialog.dpi_combo.findData(300))
                    dialog.elev_spin.setValue(30)
                    dialog.accept_plan()
                    self.assertEqual(dialog.result(), QDialog.Accepted)
                except Exception as exc:
                    errors.append(exc)
                    dialog.reject()

            QTimer.singleShot(20, apply_changes)
            window.edit_curves(2)
            self.assertFalse(errors, errors)
            self.assertFalse(window.log_y.isChecked())
            self.assertEqual(window.plot_style["palette"], "npg")
            self.assertEqual(window.plot_style["frame_style"], "open_out")
            self.assertEqual(window.plot_style["dpi"], 300)
            self.assertEqual(window.plot_style["svg_fonttype"], "none")
            self.assertIn("pdf", window.plot_style["export_formats"])
            self.assertIn("tiff", window.plot_style["export_formats"])
            self.assertEqual(window.plot_style["waterfall_elev"], 30.0)
        finally:
            window.close()
            window.deleteLater()
            app.processEvents()
