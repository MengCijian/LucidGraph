"""Render checks for scientific semantics, paper export and native artist styling."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from desktop.paths import prepare_runtime
prepare_runtime()
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from PIL import Image
import seaborn as sns
from desktop import scientific_style as style
from desktop.plotting import draw_xy, draw_waterfall3d
from desktop.chart_types import validate_choices
from desktop.data import InputError

ROOT = Path(__file__).resolve().parents[1]


class ScientificStyleTests(unittest.TestCase):
    def setUp(self):
        style.configure(ROOT / 'assets/NotoSansCJKsc-Regular.otf')

    def tearDown(self):
        plt.close('all')

    def test_point_line_preserves_both_branches_and_paper_size(self):
        frame = pd.DataFrame({'温度（°C）': [25, 50, 100, 100, 50, 25],
                              '电阻（Ω）': [10000, 1000, 100, 110, 500, 9000],
                              '过程': ['升温']*3 + ['降温']*3})
        original = frame.copy(deep=True)
        save = Figure.savefig
        captured = []
        def render(figure, filename):
            style.apply(figure, 'line_scatter', synthetic=True)
            captured.append(figure)
            save(figure, filename, dpi=600)
            save(figure, Path(filename).with_suffix('.svg'))
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as directory:
            with patch.object(Figure, 'savefig', render):
                draw_xy(frame, {'x':'温度（°C）','y':'电阻（Ω）','group':'过程','log_y':True},
                        'line_scatter', Path(directory), {'type':'automatic'}, synthetic=True)
            with Image.open(Path(directory)/'XY_LineScatter.png') as image:
                self.assertEqual(image.size, (2125, 1653))
                self.assertAlmostEqual(image.info['dpi'][0], 600, delta=.1)
            svg = ET.parse(Path(directory)/'XY_LineScatter.svg').getroot()
            self.assertAlmostEqual(float(svg.attrib['width'][:-2]), 90/25.4*72, places=4)
        ax = captured[0].axes[0]
        self.assertEqual(ax.get_yscale(), 'log')
        self.assertEqual(ax.get_xlabel(), '温度（°C）')
        self.assertEqual(ax.get_title(), '')
        self.assertEqual([line.get_marker() for line in ax.lines], ['s','o'])
        self.assertTrue(all(line.is_dashed() for line in ax.lines))
        np.testing.assert_array_equal(ax.lines[1].get_xdata(), [100,50,25])
        for spine in ax.spines.values():
            self.assertTrue(spine.get_visible())
            self.assertEqual(spine.get_linewidth(), .8)
        self.assertFalse(any(line.get_visible() for line in ax.get_xgridlines()+ax.get_ygridlines()))
        self.assertFalse(ax.get_legend().get_frame_on())
        self.assertFalse(any("模拟数据" in t.get_text() or "非实验测量" in t.get_text() for t in captured[0].texts))
        self.assertTrue(frame.equals(original))

    def test_heatmap_retains_coefficients_colorbar_and_legible_annotations(self):
        figure, ax = plt.subplots()
        matrix = np.array([[1,-.75],[-.75,1]])
        sns.heatmap(matrix, annot=True, ax=ax)
        figure.suptitle('Correlation of first differences', y=1.01)
        mesh = ax.collections[0]
        original = mesh.get_array().copy()
        style.apply(figure, 'heatmap')
        np.testing.assert_array_equal(mesh.get_array(), original)
        self.assertEqual(mesh.get_clim(), (-1,1))
        self.assertEqual(mesh.colorbar.mappable, mesh)
        self.assertEqual([text.get_color() for text in ax.texts], ['white']*4)
        self.assertTrue(mesh.colorbar.outline.get_visible())
        self.assertTrue(figure._suptitle.get_visible())
        self.assertIn('first differences', figure._suptitle.get_text())
        figure.canvas.draw()

    def test_native_histogram_bars_legend_and_date_locator(self):
        figure, (ax, dates) = plt.subplots(1,2)
        ax.hist([1,1,2,3,4], label='测量组')
        ax.legend()
        times = pd.date_range('2026-01-01', periods=5)
        dates.plot(times, range(5))
        locator = dates.xaxis.get_major_locator()
        bar_heights = [bar.get_height() for bar in ax.patches]
        style.apply(figure, 'distribution')
        self.assertEqual([bar.get_height() for bar in ax.patches], bar_heights)
        np.testing.assert_array_equal(ax.get_legend().legend_handles[0].get_facecolor(), ax.patches[0].get_facecolor())
        self.assertIs(dates.xaxis.get_major_locator(), locator)
        self.assertEqual(dates.yaxis.get_major_ticks()[0]._tickdir, 'in')
        figure.canvas.draw()

    def test_removed_type_and_nonpositive_log_are_rejected(self):
        frame = pd.DataFrame({'x':[1,2,3,4,5], 'y':[0,2,3,4,5], 'g':['A','A','B','B','B']})
        with self.assertRaises(InputError):
            validate_choices(frame, ['violin'])
        with self.assertRaises(InputError):
            validate_choices(frame, ['category'])
        with self.assertRaises(InputError):
            draw_xy(frame, {'x':'x','y':'y','log_y':True}, 'line_scatter', ROOT/'work', {'type':'automatic'})

    def test_waterfall3d_renders_grouped_and_wide_series(self):
        frame = pd.DataFrame({
            '温度': [25.0, 50.0, 75.0, 100.0, 100.0, 75.0, 50.0, 25.0],
            '电阻': [10000.0, 1000.0, 200.0, 100.0, 110.0, 260.0, 1200.0, 9500.0],
            '过程': ['升温'] * 4 + ['降温'] * 4,
        })
        save = Figure.savefig
        captured = []

        def render(figure, filename):
            style.apply(figure, 'waterfall3d', synthetic=True, major_grid=True)
            captured.append(figure)
            save(figure, filename, dpi=600)
            save(figure, Path(filename).with_suffix('.svg'))

        with tempfile.TemporaryDirectory(dir=ROOT / 'work') as directory:
            with patch.object(Figure, 'savefig', render):
                draw_waterfall3d(
                    frame,
                    {'x': '温度', 'y': '电阻', 'group': '过程', 'log_y': True, 'major_grid': True,
                     'axis_limits': {'x': {'min': 20.0, 'max': 110.0}}},
                    Path(directory),
                    {'type': 'automatic'},
                    synthetic=True,
                )
            with Image.open(Path(directory) / 'XY_Waterfall3D.png') as image:
                self.assertAlmostEqual(image.info['dpi'][0], 600, delta=0.1)
                self.assertEqual(image.size, (int(115 / 25.4 * 600), int(85 / 25.4 * 600)))
            svg = ET.parse(Path(directory) / 'XY_Waterfall3D.svg').getroot()
            self.assertAlmostEqual(float(svg.attrib['width'][:-2]), 115 / 25.4 * 72, places=3)
        ax = captured[0].axes[0]
        self.assertEqual(ax.name, '3d')
        self.assertEqual(len(ax.lines), 2)
        self.assertEqual(ax.get_xlim(), (20.0, 110.0))
        self.assertFalse(any("模拟数据" in t.get_text() for t in captured[0].texts))

        # 验证带单位分组标签会被自动提取到轴标题、刻度仅保留纯数值，且前方曲线具备适度透明度
        unit_frame = pd.DataFrame({
            '波数 (cm⁻¹)': [100.0, 300.0, 500.0] * 3,
            '强度 (a.u.)': [10.0, 80.0, 20.0, 12.0, 70.0, 25.0, 15.0, 60.0, 30.0],
            '温度': ['300 K'] * 3 + ['400 K'] * 3 + ['500 K'] * 3,
        })
        captured.clear()
        with tempfile.TemporaryDirectory(dir=ROOT / 'work') as directory:
            with patch.object(Figure, 'savefig', render):
                draw_waterfall3d(
                    unit_frame,
                    {'x': '波数 (cm⁻¹)', 'y': '强度 (a.u.)', 'group': '温度', 'major_grid': True},
                    Path(directory),
                    {'type': 'automatic'},
                )
        ax3 = captured[0].axes[0]
        self.assertIn('(K)', ax3.get_ylabel())
        self.assertEqual([t.get_text() for t in ax3.get_yticklabels()], ['300', '400', '500'])
        # 绘制顺序从后向前，最后一条 line 对应最前方曲线，应具有 < 0.85 的透明度
        front_alpha = ax3.lines[-1].get_color()[3]
        back_alpha = ax3.lines[0].get_color()[3]
        self.assertLess(front_alpha, back_alpha)
        self.assertLess(front_alpha, 0.85)
