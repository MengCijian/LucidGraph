"""Actual artist and Qt checks for multiple datasets, twinx and grid semantics."""
from pathlib import Path
import unittest
from unittest.mock import patch
from desktop.paths import prepare_runtime
prepare_runtime()
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialog
from desktop import scientific_style as style
from desktop.curves import series_plan
from desktop.curve_dialog import CurveDialog
from desktop.data import InputError
from desktop.plotting import draw_xy
from desktop.ui import MainWindow

ROOT = Path(__file__).resolve().parents[1]


class MultiCurveTests(unittest.TestCase):
    def setUp(self):
        style.configure(ROOT/'assets/NotoSansCJKsc-Regular.otf')
        self.frame = pd.DataFrame({'X':[1.,2.,3.,4.,5.,6.], 'A':[10.,20.,np.nan,40.,50.,60.],
                                   'B':[1.,2.,3.,4.,5.,6.], 'X2':[1.5,2.5,3.5,4.5,5.5,6.5],
                                   'group':['升温']*3+['降温']*3})

    def tearDown(self):
        plt.close('all')

    def render(self, request, kind='line_scatter'):
        figures = []
        def capture(figure, filename):
            style.apply(figure,kind,major_grid=request.get('major_grid',False))
            figure.canvas.draw()
            figures.append(figure)
        with patch.object(Figure,'savefig',capture):
            draw_xy(self.frame,request,kind,ROOT/'work',{'type':'automatic'})
        return figures[0]

    def test_dual_axes_independent_scales_shared_x_and_primary_grid_only(self):
        before = self.frame.copy(deep=True)
        request = {'series':[{'x':'X','y':'A','axis':'left'},{'x':'X','y':'B','axis':'right'}],
                   'log_y':True,'major_grid':True,'axis_labels':{'left':'Resistance (Ω)','right':'Current (mA)'}}
        figure = self.render(request)
        left,right = figure.axes
        self.assertEqual(left.get_yscale(),'log')
        self.assertEqual(right.get_yscale(),'linear')
        self.assertEqual(left.get_xlim(),right.get_xlim())
        self.assertTrue(left.get_shared_x_axes().joined(left,right))
        np.testing.assert_allclose(right.lines[0].get_ydata(),self.frame.B)
        self.assertNotEqual(left.get_ylim(),right.get_ylim())
        self.assertEqual(right.get_ylabel(),'Current (mA)')
        self.assertTrue(right.yaxis.get_major_ticks()[0].tick2line.get_visible())
        self.assertFalse(right.yaxis.get_major_ticks()[0].tick1line.get_visible())
        self.assertTrue(any(g.get_visible() for g in left.get_ygridlines()))
        self.assertFalse(any(g.get_visible() for g in right.get_ygridlines()))
        self.assertFalse(any(t.gridline.get_visible() for t in left.yaxis.get_minor_ticks()))
        self.assertEqual([t.get_text() for t in left.get_legend().get_texts()],['A [左]','B [右]'])
        bounds = right.yaxis.label.get_window_extent(figure.canvas.get_renderer())
        self.assertLessEqual(bounds.x1, figure.bbox.x1)
        self.assertTrue(self.frame.equals(before))

    def test_independent_x_pairs_preserve_missing_breaks(self):
        figure = self.render({'series':[{'x':'X','y':'A'}, {'x':'X2','y':'B'}]})
        first,second = figure.axes[0].lines
        np.testing.assert_allclose(second.get_xdata(), self.frame.X2)
        self.assertTrue(np.isnan(first.get_ydata()[2]))
        self.assertEqual(len(first.get_xdata()),len(self.frame))

    def test_multi_y_grouping_and_right_log(self):
        figure = self.render({'series':[{'x':'X','y':'A','axis':'left'}, {'x':'X','y':'B','axis':'right'}],
                              'group':'group','log_y_right':True})
        self.assertEqual([len(ax.lines) for ax in figure.axes],[2,2])
        self.assertEqual(figure.axes[1].get_yscale(),'log')
        self.assertIn('A · 升温 [左]',[t.get_text() for t in figure.axes[0].get_legend().get_texts()])
        np.testing.assert_allclose(figure.axes[0].lines[1].get_xdata(),[4,5,6])

    def test_many_curve_legend_stays_inside_export_page(self):
        plans = []
        for index in range(10):
            field = f'Y{index}'
            self.frame[field] = self.frame.B + index
            plans.append({'x':'X','y':field})
        figure = self.render({'series':plans})
        legend = figure.axes[0].get_legend()
        bbox = legend.get_window_extent(figure.canvas.get_renderer())
        self.assertGreaterEqual(bbox.y0,0)
        self.assertLessEqual(bbox.x1,figure.bbox.x1)
        self.assertLess(bbox.y1,figure.axes[0].bbox.y0)
        self.assertEqual(len(legend.get_texts()),10)

    def test_invalid_mappings_and_right_log_zero_are_rejected(self):
        for plans in ([],[{'x':'X','y':'A','axis':'right'}],
                      [{'x':'X','y':'A'},{'x':'X','y':'A'}], [{'x':'X','y':'missing'}]):
            with self.subTest(plans=plans), self.assertRaises(InputError):
                series_plan(self.frame,{'series':plans})
        self.frame['date'] = pd.date_range('2026-01-01',periods=6)
        with self.assertRaises(InputError):
            series_plan(self.frame,{'series':[{'x':'date','y':'A'},{'x':'X','y':'B'}]})
        self.frame.loc[1,'B'] = 0
        with self.assertRaises(InputError):
            self.render({'series':[{'x':'X','y':'A'},{'x':'X','y':'B','axis':'right'}],'log_y_right':True})

    def test_qt_editor_applies_request_and_cancel_preserves_settings(self):
        app = QApplication.instance() or QApplication([])
        window = MainWindow()
        try:
            window.load_file(str(ROOT/'tests/fixtures/01_numeric.csv'))
            window.show(); app.processEvents()
            failures=[]
            def configure():
                dialog = app.activeModalWidget()
                try:
                    self.assertIsInstance(dialog,CurveDialog)
                    dialog.add_curve()
                    dialog.table.cellWidget(1,3).setCurrentIndex(1)
                    dialog.log_right.setChecked(True)
                    dialog.accept_plan()
                    self.assertEqual(dialog.result(),QDialog.Accepted)
                except Exception as error:
                    failures.append(error); dialog.reject()
            QTimer.singleShot(20,configure)
            window.edit_curves()
            self.assertFalse(failures,failures)
            self.assertEqual(len(window.curve_series),2)
            self.assertEqual(window.curve_series[1]['axis'],'right')
            self.assertTrue(window.log_y_right)
            saved=list(window.curve_series)
            QTimer.singleShot(20,lambda:app.activeModalWidget().reject())
            window.edit_curves()
            self.assertEqual(window.curve_series,saved)
            window.major_grid.setChecked(True)
            window.generate()
            import json
            request=json.loads((window.job_dir/'request.json').read_text(encoding='utf-8'))
            self.assertEqual(request['series'],saved)
            self.assertTrue(request['major_grid'])
            self.assertTrue(request['log_y_right'])
            self.assertFalse(window.major_grid.isEnabled())
        finally:
            window.close(); window.deleteLater(); app.processEvents()
