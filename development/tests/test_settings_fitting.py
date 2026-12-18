"""Numerical models, rendered fit semantics, transparent corners and Qt settings."""
from pathlib import Path
import tempfile, unittest, warnings
from unittest.mock import patch
from desktop.paths import prepare_runtime
prepare_runtime()
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QDialog
from desktop import scientific_style as style
from desktop.fitting import fit_curve
from desktop.data import InputError
from desktop.plotting import draw_xy
from desktop.ui import MainWindow
from desktop.curve_dialog import CurveDialog

ROOT=Path(__file__).resolve().parents[1]


class SettingsFitTests(unittest.TestCase):
    def setUp(self):
        style.configure(ROOT/'assets/NotoSansCJKsc-Regular.otf')

    def tearDown(self):
        plt.close('all')

    def test_linear_slope_intercept_and_prediction_without_extrapolation(self):
        x=np.array([8.,1.,4.,12.,np.nan]);y=2.75*x-1.5
        before=x.copy()
        grid,predicted,result=fit_curve(x,y,'linear')
        self.assertAlmostEqual(result['parameters']['slope'],2.75,places=12)
        self.assertAlmostEqual(result['parameters']['intercept'],-1.5,places=12)
        self.assertAlmostEqual(result['r_squared'],1.0,places=12)
        self.assertAlmostEqual(result['rmse'],0.0,places=12)
        np.testing.assert_allclose(predicted,2.75*grid-1.5)
        self.assertEqual((grid[0],grid[-1]),(1,12))
        np.testing.assert_array_equal(x,before)

    def test_polynomial2_and_power_models_and_metrics(self):
        x = np.linspace(1.0, 8.0, 25)
        y_poly = 1.5 * x**2 - 3.2 * x + 4.7
        grid, pred, res = fit_curve(x, y_poly, 'polynomial2')
        self.assertAlmostEqual(res['parameters']['a'], 1.5, places=9)
        self.assertAlmostEqual(res['parameters']['b'], -3.2, places=9)
        self.assertAlmostEqual(res['parameters']['c'], 4.7, places=9)
        self.assertAlmostEqual(res['r_squared'], 1.0, places=10)
        self.assertAlmostEqual(res['rmse'], 0.0, places=10)
        np.testing.assert_allclose(pred, 1.5 * grid**2 - 3.2 * grid + 4.7, rtol=1e-9)

        y_pow = 2.4 * np.power(x, 1.35)
        grid_p, pred_p, res_p = fit_curve(x, y_pow, 'power')
        self.assertAlmostEqual(res_p['parameters']['a'], 2.4, places=6)
        self.assertAlmostEqual(res_p['parameters']['b'], 1.35, places=6)
        self.assertAlmostEqual(res_p['r_squared'], 1.0, places=9)
        np.testing.assert_allclose(pred_p, 2.4 * np.power(grid_p, 1.35), rtol=1e-6)

        with self.assertRaises(InputError):
            fit_curve([0.0, 1.0, 2.0], [1.0, 2.0, 3.0], 'power')
        with self.assertRaises(InputError):
            fit_curve([1.0, 2.0, 2.0], [1.0, 2.0, 3.0], 'polynomial2')

    def test_exponential_is_fitted_in_original_y_space_with_large_x_offset(self):
        x=np.linspace(1000000,1000010,40); y=4.2*np.exp(.3*(x-1000000))
        grid,predicted,result=fit_curve(x,y,'exponential')
        self.assertAlmostEqual(result['parameters']['rate'],.3,places=7)
        np.testing.assert_allclose(predicted,4.2*np.exp(.3*(grid-1000000)),rtol=1e-7)
        # The model also supports a negative amplitude.
        _,negative,_=fit_curve(x,-y,'exponential')
        np.testing.assert_allclose(negative,-predicted,rtol=1e-7)

    def test_logarithmic_known_parameters(self):
        x=np.linspace(.1,20,50);y=3.1*np.log(x)+7
        grid,predicted,result=fit_curve(x,y,'logarithmic')
        self.assertAlmostEqual(result['parameters']['slope'],3.1,places=12)
        self.assertAlmostEqual(result['parameters']['intercept'],7,places=12)
        np.testing.assert_allclose(predicted,3.1*np.log(grid)+7)

    def test_invalid_domain_and_degenerate_data_are_rejected(self):
        for x,y,method in [([0,1,2],[1,2,3],'logarithmic'),([1,1,1],[1,2,3],'linear'),
                           ([1,2],[1,2],'exponential'),([1,2,3],[0,0,0],'exponential')]:
            with self.subTest(method=method),self.assertRaises(InputError):fit_curve(x,y,method)

    def test_grouped_dual_fits_keep_raw_points_and_clean_legend_without_slope(self):
        frame=pd.DataFrame({'x':np.tile([1.,2.,3.,4.],2),'a':np.tile([3.,5.,7.,9.],2),
                            'b':np.tile(np.exp([.1,.2,.3,.4]),2),'g':['A']*4+['B']*4})
        before=frame.copy(deep=True);captured=[];state={'type':'automatic'}
        request={'series':[{'x':'x','y':'a','fit':'linear'},{'x':'x','y':'b','axis':'right','fit':'exponential'}],'group':'g'}
        def capture(figure,filename):
            style.apply(figure,'line_scatter');figure.canvas.draw();captured.append(figure)
        with patch.object(Figure,'savefig',capture):draw_xy(frame,request,'line_scatter',ROOT/'work',state)
        left,right=captured[0].axes
        self.assertEqual([len(ax.lines) for ax in (left,right)],[4,4])
        np.testing.assert_allclose(left.lines[0].get_ydata(),[3,5,7,9])
        labels=[text.get_text() for text in left.get_legend().get_texts()]
        self.assertEqual(sum('线性拟合' in label for label in labels),2)
        self.assertTrue(all('k=' not in label for label in labels))
        self.assertEqual(len(state['fits']),4)
        self.assertTrue(all('r_squared' in item and 'rmse' in item for item in state['fits']))
        self.assertTrue(frame.equals(before))
        legend=left.get_legend().get_window_extent(captured[0].canvas.get_renderer())
        self.assertGreaterEqual(legend.y0,0)
        self.assertLessEqual(legend.x1,captured[0].bbox.x1)

    def test_custom_axis_limits_applied_and_validated(self):
        frame = pd.DataFrame({'x': [1., 2., 3., 4.], 'y': [10., 20., 30., 40.]})
        captured = []
        state = {'type': 'automatic'}
        request = {
            'series': [{'x': 'x', 'y': 'y', 'axis': 'left', 'fit': 'none'}],
            'axis_limits': {'x': {'min': 0.0, 'max': 5.0}, 'left': {'min': 5.0, 'max': 50.0}},
        }
        def capture(figure, filename):
            style.apply(figure, 'line')
            captured.append(figure)
        with patch.object(Figure, 'savefig', capture):
            draw_xy(frame, request, 'line', ROOT / 'work', state)
        ax = captured[0].axes[0]
        self.assertEqual(ax.get_xlim(), (0.0, 5.0))
        self.assertEqual(ax.get_ylim(), (5.0, 50.0))

        bad_request = {**request, 'axis_limits': {'x': {'min': 5.0, 'max': 1.0}}}
        with self.assertRaises(InputError):
            draw_xy(frame, bad_request, 'line', ROOT / 'work', state)
        bad_log = {**request, 'log_y': True, 'axis_limits': {'left': {'min': 0.0, 'max': 50.0}}}
        with self.assertRaises(InputError):
            draw_xy(frame, bad_log, 'line', ROOT / 'work', state)

    def test_primary_and_minor_grids_independent_and_fonts_render(self):
        style.configure(ROOT/'assets/NotoSansCJKsc-Regular.otf',{'chinese_font':'SimSun','english_font':'Times New Roman'})
        figure,ax=plt.subplots();ax.plot([1,2,3],[2,4,8]);ax.set_xlabel('Temperature (K)');ax.set_ylabel('电阻（Ω）')
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always')
            metadata=style.apply(figure,'line',major_grid=False,minor_grid=True)
            figure.canvas.draw()
        self.assertFalse(any('Glyph' in str(w.message) for w in captured))
        self.assertFalse(any(g.get_visible() for g in ax.get_xgridlines()))
        self.assertTrue(any(t.gridline.get_visible() for t in ax.xaxis.get_minor_ticks()))
        self.assertEqual(metadata['chinese_font'],'SimSun')
        self.assertEqual(metadata['english_font'],'Times New Roman')
        self.assertEqual(ax.xaxis.label.get_fontfamily()[:2],['Times New Roman','SimSun'])

    def test_simhei_and_cambria_math_fonts_render_without_missing_glyphs(self):
        notes = style.configure(ROOT/'assets/NotoSansCJKsc-Regular.otf',{'chinese_font':'SimHei','english_font':'Cambria Math'})
        self.assertEqual(notes, [])
        figure,ax=plt.subplots();ax.plot([1,2,3],[2,4,8]);ax.set_xlabel('Voltage $V_0$ (mV)');ax.set_ylabel('黑体测试电阻（Ω）')
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always')
            metadata=style.apply(figure,'line',major_grid=True,minor_grid=False)
            figure.canvas.draw()
        self.assertFalse(any('Glyph' in str(w.message) for w in captured))
        self.assertEqual(metadata['chinese_font'],'SimHei')
        self.assertEqual(metadata['english_font'],'Cambria Math')

    def test_popup_has_four_transparent_round_corners(self):
        app=QApplication.instance() or QApplication([]);window=MainWindow()
        try:
            window.show();window.info_button.show_info();app.processEvents()
            popup=window.info_button.popup;image=popup.grab().toImage()
            w,h=image.width(),image.height()
            alpha=[image.pixelColor(x,y).alpha() for x,y in ((0,0),(w-1,0),(0,h-1),(w-1,h-1))]
            self.assertEqual(alpha,[0,0,0,0])
            self.assertEqual(image.pixelColor(w//2,h//2).alpha(),255)
        finally:window.close();window.deleteLater();app.processEvents()

    def test_real_settings_dialog_applies_fonts_grids_and_fitting(self):
        app=QApplication.instance() or QApplication([]);window=MainWindow();errors=[]
        try:
            window.open_sample();window.show();app.processEvents()
            def apply():
                dialog=app.activeModalWidget()
                try:
                    self.assertEqual(dialog.windowTitle(),'设置')
                    from PySide6.QtWidgets import QLineEdit
                    label_editor = dialog.table.cellWidget(0, 2)
                    self.assertIsInstance(label_editor, QLineEdit)
                    self.assertNotIn('|', label_editor.placeholderText())
                    self.assertIn('输入图例名称', label_editor.placeholderText())
                    label_editor.setText('自定义图例')
                    cn_items = [dialog.chinese_font.itemText(i) for i in range(dialog.chinese_font.count())]
                    en_items = [dialog.english_font.itemText(i) for i in range(dialog.english_font.count())]
                    self.assertFalse(any('思源黑体' in t for t in cn_items), cn_items)
                    self.assertFalse(any('新罗马' in t for t in en_items), en_items)
                    dialog.table.cellWidget(0,4).setCurrentIndex(dialog.table.cellWidget(0,4).findData('linear'))
                    dialog.major_grid.setChecked(True);dialog.minor_grid.setChecked(True)
                    dialog.chinese_font.setCurrentIndex(dialog.chinese_font.findData('SimSun'))
                    dialog.english_font.setCurrentIndex(dialog.english_font.findData('Times New Roman'))
                    dialog.accept_plan()
                except Exception as error:errors.append(error);dialog.reject()
            QTimer.singleShot(20,apply);window.edit_curves()
            self.assertFalse(errors,errors)
            self.assertEqual(window.curve_series[0]['label'],'自定义图例')
            self.assertEqual(window.curve_series[0]['fit'],'linear')
            self.assertEqual(window.plot_fonts,{'chinese_font':'SimSun','english_font':'Times New Roman'})
            self.assertTrue(window.major_grid.isChecked() and window.minor_grid.isChecked())
            previous=window.plot_fonts.copy()
            QTimer.singleShot(20,lambda:app.activeModalWidget().reject());window.edit_curves()
            self.assertEqual(window.plot_fonts,previous)
        finally:window.close();window.deleteLater();app.processEvents()

    def test_statistics_only_settings_do_not_require_xy_fields(self):
        app=QApplication.instance() or QApplication([])
        dialog=CurveDialog(pd.DataFrame({'类别':['A','B']}),{'xy_enabled':False})
        try:
            self.assertFalse(dialog.tabs.isTabEnabled(0))
            dialog.minor_grid.setChecked(True);dialog.accept_plan()
            self.assertEqual(dialog.result(),QDialog.Accepted)
            self.assertIsNone(dialog.result_series)
            self.assertTrue(dialog.result_style['minor_grid'])
        finally:dialog.close();dialog.deleteLater();app.processEvents()
