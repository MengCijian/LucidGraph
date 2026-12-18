from pathlib import Path
import json
import os
import shutil
import sys
from datetime import datetime
from uuid import uuid4

from PySide6.QtCore import Qt, QTimer, QProcess, QUrl, QRect, QSize
from PySide6.QtGui import QDesktopServices, QFont, QFontDatabase, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QFileDialog,
    QLineEdit,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QSplitter,
    QScrollArea,
    QPlainTextEdit,
    QMessageBox,
    QProgressBar,
    QDialog,
    QSizePolicy,
    QCheckBox,
    QStackedWidget,
)

from . import __version__
from .data import load_table, sheets
from .paths import app_root, source_root, resource_root, data_root
from .about import InfoButton
from .chart_types import CHART_TYPES, XY_TYPES, availability
from .curves import normalize_axis_limits, series_plan
from .curve_dialog import CurveDialog
from .fitting import FIT_TYPES
from .icons import svg_icon, svg_pixmap
from .style_options import (
    DEFAULT_STYLE,
    EXPORT_FORMAT_LABELS,
    PERSISTED_STYLE_KEYS,
    normalize_style,
)
from .viewer import ImageViewerDialog, PreviewCanvas
from .widgets import AnimatedComboBox as QComboBox

# =============================================================================
# LucidGraph · 瑞士精印绘纸 × 矿石青（Swiss Atelier · Mineral Teal & Warm Paper）
# 四层温润同色系表面：底栏 #EFECE6 / 侧栏与命令栏 #F7F6F2 / 画布 #FFFFFF / 发丝边 #E4E1D8
# =============================================================================
STYLE = """
QMainWindow, QDialog { background: #f2f1ed; }
QWidget { color: #1a1f1d; font-size: 13px; }

/* ── 左侧导航栏（浅暖象牙纸面板 + 细发丝右边界） ── */
QFrame#sidebar {
    background: #f7f6f2;
    border-right: 1px solid #e4e1d8;
}
QFrame#sidebar QLabel#brand {
    color: #141917;
    font-family: 'Georgia', 'Cambria', 'Times New Roman', serif;
    font-size: 24px;
    font-weight: 700;
    letter-spacing: 0.4px;
    padding: 4px 0 2px 0;
}
QFrame#sidebar QLabel#sideGroup {
    color: #7c8681;
    font-size: 11px;
    font-weight: 600;
    padding: 6px 6px 2px 6px;
}
QFrame#sidebar QPushButton#navItem {
    background: transparent;
    color: #4a5450;
    border: 0;
    border-left: 3px solid transparent;
    border-radius: 6px;
    text-align: left;
    padding: 7px 10px;
    font-size: 13px;
    font-weight: 500;
}
QFrame#sidebar QPushButton#navItem:hover {
    background: #eceae3;
    color: #141917;
}
QFrame#sidebar QPushButton#navItem[active="true"] {
    background: #e6f4f1;
    color: #0b695f;
    border-left: 3px solid #0e7c70;
    font-weight: 600;
}
QFrame#sidebar QPushButton#sideAction {
    background: transparent;
    color: #3f4945;
    border: 1px solid transparent;
    border-radius: 7px;
    text-align: left;
    padding: 7px 10px;
    font-size: 12.5px;
    font-weight: 500;
}
QFrame#sidebar QPushButton#sideAction:hover {
    background: #eceae3;
    border-color: #dedad0;
    color: #141917;
}
QFrame#sidebar QPushButton#sideAction:pressed { background: #e2dfd6; }
QFrame#sidebar QPushButton#sideAction:disabled { color: #aeb6b2; background: transparent; }

QFrame#sidebar QPushButton#primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #189e8e, stop:0.55 #0e7c70, stop:1 #095f56);
    border: 1px solid #0d7267;
    border-radius: 8px;
    color: #ffffff;
    font-size: 13.5px;
    font-weight: 600;
    padding: 9px 12px;
    text-align: center;
}
QFrame#sidebar QPushButton#primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1dad9c, stop:0.55 #108a7d, stop:1 #0b6c62);
}
QFrame#sidebar QPushButton#primary:pressed {
    background: #0a6359;
}
QFrame#sidebar QPushButton#primary:disabled {
    background: #e2e0d8;
    border-color: #d6d3c9;
    color: #969e9a;
}
QFrame#sidebar QPushButton#aboutBtn {
    background: transparent;
    border: 0;
    color: #6b7570;
    padding: 3px 0;
    font-size: 12px;
    text-align: center;
}
QFrame#sidebar QPushButton#aboutBtn:hover { color: #0e7c70; }

/* 侧栏数据概览仪表卡 */
QFrame#telemetryCard {
    background: #ffffff;
    border: 1px solid #e4e1d8;
    border-radius: 9px;
}
QLabel#telTitle { color: #7c8681; font-size: 10.5px; font-weight: 600; }
QLabel#telKey { color: #7c8681; font-size: 11px; }
QLabel#telVal {
    color: #1a1f1d;
    font-family: 'Cascadia Mono', Consolas, 'Microsoft YaHei UI';
    font-size: 13.5px;
    font-weight: 600;
}

/* ── 顶部命令栏与弹窗工具栏 ── */
QFrame#commandBar, QFrame#dialogBar {
    background: #f7f6f2;
    border-bottom: 1px solid #e4e1d8;
}
QFrame#dialogFoot {
    background: #ffffff;
    border-top: 1px solid #e4e1d8;
}
QFrame#vSep { background: #dcd8ce; }
QFrame#hSep { background: #e8e5dc; max-height: 1px; }

/* ── 文本层级 ── */
QLabel#muted { color: #7c8681; font-size: 12px; }
QLabel#monoMuted {
    color: #68726d;
    font-family: 'Cascadia Mono', Consolas, 'Microsoft YaHei UI';
    font-size: 11.5px;
}
QLabel#monoPill {
    background: #eceae3;
    color: #3f4945;
    border: 1px solid #dcd8ce;
    border-radius: 10px;
    padding: 2px 9px;
    font-family: 'Cascadia Mono', Consolas, 'Microsoft YaHei UI';
    font-size: 11px;
    font-weight: 600;
}
QLabel#eyebrow {
    color: #0e7c70;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}
QLabel#sectionTitle { color: #2b3330; font-size: 12px; font-weight: 600; }
QLabel#dialogTitle { color: #141917; font-size: 13.5px; font-weight: 600; }
QLabel#fileName { color: #141917; font-size: 13.5px; font-weight: 600; }
QLabel#summaryBadge {
    background: #e6f4f1;
    color: #0b695f;
    border: 1px solid #c5e6df;
    border-radius: 6px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 500;
}
QLabel#errorInline {
    background: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 12px;
}

/* ── 卡片与表面容器 ── */
QWidget#mainSurface { background: #ffffff; }
QFrame#surfaceCard {
    background: #ffffff;
    border: 1px solid #e4e1d8;
    border-radius: 9px;
}
QFrame#panelBox {
    background: #faf9f6;
    border: 1px solid #e4e1d8;
    border-radius: 9px;
}
QFrame#xyBar {
    background: #faf9f6;
    border-bottom: 1px solid #e8e5dc;
}
QFrame#statBar {
    background: #f4f2ec;
    border-bottom: 1px solid #e4e1d8;
}

/* ── 空状态（致敬 IDown 极简轻触发图标） ── */
QWidget#emptyCanvas { background: #ffffff; }
QWidget#emptyCanvas[dragActive="true"] {
    background: #f2fbf9;
}
QPushButton#emptyTrigger {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eef9f7, stop:1 #f8f6f0);
    border: 1px solid #b9dfd8;
    border-radius: 16px;
}
QPushButton#emptyTrigger:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #dff3ef, stop:1 #f1efe7);
    border-color: #0e7c70;
}

/* ── 通用按钮 ── */
QPushButton {
    background: #ffffff;
    color: #2b3330;
    border: 1px solid #d4d0c5;
    border-radius: 6px;
    padding: 5px 11px;
    font-size: 12.5px;
}
QPushButton:hover {
    background: #f4f2ec;
    border-color: #b7b2a4;
    color: #141917;
}
QPushButton:pressed { background: #e9e6dd; }
QPushButton:disabled {
    color: #aeb6b2;
    background: #f7f6f2;
    border-color: #e6e3da;
}
QPushButton#topActionBtn {
    background: #ffffff;
    color: #2f3a36;
    border: 1px solid #d4d0c5;
    border-radius: 7px;
    padding: 0 10px;
    font-size: 12.5px;
    font-weight: 500;
}
QPushButton#topActionBtn:hover {
    background: #f0f8f6;
    border-color: #0e7c70;
    color: #0b695f;
}
QPushButton#topActionBtn:pressed {
    background: #e2f2ee;
}
QPushButton#topActionBtn:checked, QPushButton#topActionBtn[active="true"] {
    background: #e6f4f1;
    border-color: #8fd0c5;
    color: #0b695f;
    font-weight: 600;
}
QPushButton#topActionBtn:disabled {
    background: #f4f3ef;
    border-color: #e4e1d8;
    color: #aeb6b2;
}
QPushButton#cmdBtn {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    color: #3f4945;
    padding: 5px 10px;
    font-size: 12.5px;
    font-weight: 500;
}
QPushButton#cmdBtn:hover {
    background: #eceae3;
    color: #141917;
}
QPushButton#cmdBtn:checked {
    background: #e6f4f1;
    color: #0b695f;
}
QPushButton#cmdBtn:disabled { color: #b5bdb9; background: transparent; }

QPushButton#accentSoft {
    background: #e6f4f1;
    border: 1px solid #bfe3dc;
    border-radius: 6px;
    color: #0b695f;
    padding: 5px 11px;
    font-weight: 600;
}
QPushButton#accentSoft:hover {
    background: #d7eee9;
    border-color: #0e7c70;
}
QPushButton#accentSoft:disabled {
    background: #f4f3ef;
    border-color: #e4e1d8;
    color: #aeb6b2;
}
QPushButton#dialogPrimary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #189e8e, stop:0.55 #0e7c70, stop:1 #095f56);
    border: 1px solid #0d7267;
    border-radius: 6px;
    color: #ffffff;
    font-weight: 600;
    padding: 6px 18px;
    min-width: 78px;
}
QPushButton#dialogPrimary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1dad9c, stop:0.55 #108a7d, stop:1 #0b6c62);
    color: #ffffff;
}
QPushButton#ghostBtn {
    background: transparent;
    border: 1px solid transparent;
    color: #5b6661;
    padding: 4px 8px;
    font-size: 12px;
}
QPushButton#ghostBtn:hover { background: #eceae3; color: #141917; }
QPushButton#errorLinkBtn {
    background: #ffffff;
    border: 1px solid #f5b8b6;
    color: #b91c1c;
    border-radius: 5px;
    padding: 2px 9px;
    font-size: 11.5px;
    font-weight: 600;
}
QPushButton#errorLinkBtn:hover { background: #fee2e2; border-color: #ef4444; }

QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
}
QToolButton:hover { background: #eceae3; border-color: #dcd8ce; }

/* ── 输入控件（AnimatedComboBox 使用自绘矢量外观与动画） ── */
QLineEdit, QSpinBox, QDoubleSpinBox {
    background: #ffffff;
    border: 1px solid #d4d0c5;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 22px;
    font-size: 12.5px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: #0e7c70; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { background: #f7f6f2; color: #9fa8a3; }
QComboBox {
    min-height: 30px;
    font-size: 12.5px;
}
QTableWidget QComboBox {
    min-height: 30px;
    font-size: 12.5px;
}
QTableWidget QLineEdit {
    border: 1px solid #e4e1d8;
    border-radius: 5px;
    margin: 4px 5px;
    padding: 2px 6px;
    background: #ffffff;
}
QTableWidget QLineEdit:focus { border-color: #0e7c70; }

QCheckBox { spacing: 7px; color: #2b3330; font-size: 12.5px; }
QCheckBox:hover { color: #0b695f; }
QCheckBox:disabled { color: #aeb6b2; }
QCheckBox#chartChoice { font-size: 12.5px; padding: 3px 2px; }

/* ── 弹窗 Tab ── */
QTabWidget#mainTabs::pane { border: 0; background: #ffffff; }
QTabWidget#dialogTabs::pane {
    background: #ffffff;
    border: 1px solid #e4e1d8;
    border-radius: 9px;
    top: -1px;
}
QTabWidget#dialogTabs QTabBar::tab {
    padding: 8px 18px;
    color: #6b7570;
    border-bottom: 2px solid transparent;
    font-size: 13px;
    font-weight: 500;
}
QTabWidget#dialogTabs QTabBar::tab:hover { color: #141917; }
QTabWidget#dialogTabs QTabBar::tab:selected {
    color: #0e7c70;
    border-bottom: 2px solid #0e7c70;
    font-weight: 600;
}

/* ── 表格与列表（低噪声边界 + 等宽质感） ── */
QTableWidget {
    background: #ffffff;
    gridline-color: #f0eee8;
    border: 1px solid #e4e1d8;
    border-radius: 8px;
    alternate-background-color: #fbfaf7;
    selection-background-color: #e6f4f1;
    selection-color: #141917;
    font-size: 12.5px;
}
QHeaderView::section {
    background: #f7f6f2;
    color: #5b6661;
    font-weight: 600;
    font-size: 11.5px;
    padding: 7px 9px;
    border: 0;
    border-right: 1px solid #eceae3;
    border-bottom: 1px solid #e4e1d8;
}
QListWidget {
    border: 1px solid #e4e1d8;
    border-radius: 8px;
    background: #ffffff;
    outline: 0;
    font-size: 12.5px;
}
QListWidget::item { padding: 8px 10px; border-bottom: 1px solid #f3f1eb; color: #36403c; }
QListWidget::item:hover { background: #f7f6f2; }
QListWidget::item:selected {
    background: #e6f4f1;
    color: #0b695f;
    font-weight: 600;
}

QPlainTextEdit {
    border: 1px solid #e4e1d8;
    background: #faf9f6;
    border-radius: 8px;
    padding: 10px;
    font-family: 'Cascadia Mono', Consolas, 'Microsoft YaHei UI';
    font-size: 12px;
    color: #2b3330;
}

/* ── 底部超薄状态栏（致敬 IDown .statusbar） ── */
QFrame#statusBarFrame {
    background: #efece6;
    border-top: 1px solid #e0ddd3;
}
QFrame#statusBarFrame[state="error"] {
    background: #fef2f2;
    border-top: 1px solid #fecaca;
}
QFrame#statusBarFrame[state="success"] {
    background: #effaf6;
    border-top: 1px solid #bfe6d8;
}
QLabel#statusText {
    color: #5b6661;
    font-size: 12px;
}
QLabel#statusText[state="error"] { color: #b91c1c; font-weight: 600; }
QLabel#statusText[state="success"] { color: #0f7b55; font-weight: 500; }

QProgressBar { border: 0; border-radius: 2px; background: #dedad0; max-height: 4px; min-height: 4px; }
QProgressBar::chunk { background: #0e7c70; border-radius: 2px; }
QScrollArea { border: 0; background: transparent; }
QSplitter::handle { background: #e8e5dc; }
QSplitter::handle:hover { background: #9bd3ca; }

/* ── 极简滚动条 ── */
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #d4d0c5; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #a9a497; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px; }
QScrollBar::handle:horizontal { background: #d4d0c5; border-radius: 4px; min-width: 28px; }
QScrollBar::handle:horizontal:hover { background: #a9a497; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
"""


def fitted_window_rect(available: QRect) -> QRect:
    width = max(1, round(available.width() * 0.8))
    height = max(1, round(available.height() * 0.8))
    return QRect(
        available.x() + (available.width() - width) // 2,
        available.y() + (available.height() - height) // 2,
        width,
        height,
    )


def _signed_term(value: float, suffix: str = "") -> str:
    sign = "-" if value < 0 else "+"
    return f" {sign} {abs(value):.5g}{suffix}"


def _format_fit_line(fit: dict) -> str:
    method = fit.get("method", "")
    name = FIT_TYPES.get(method, method)
    curve = fit.get("curve", "曲线")
    params = fit.get("parameters") or {}
    points = fit.get("points", 0)
    if method == "linear":
        detail = f"y = {params.get('slope', 0):.5g}·x{_signed_term(params.get('intercept', 0))}"
    elif method == "logarithmic":
        detail = f"y = {params.get('slope', 0):.5g}·ln(x){_signed_term(params.get('intercept', 0))}"
    elif method == "exponential":
        amp = params.get("amplitude_at_reference", 0)
        rate = params.get("rate", 0)
        ref = params.get("reference_x", 0)
        detail = f"y = {amp:.5g}·exp({rate:.5g}·(x{_signed_term(-ref)}))"
    elif method == "polynomial2":
        a = params.get("a", 0)
        b = params.get("b", 0)
        c = params.get("c", 0)
        detail = f"y = {a:.5g}·x²{_signed_term(b, '·x')}{_signed_term(c)}"
    elif method == "power":
        detail = f"y = {params.get('a', 0):.5g}·x^({params.get('b', 0):.5g})"
    else:
        detail = fit.get("equation", "")
    metrics = []
    if fit.get("r_squared") is not None:
        metrics.append(f"R² = {fit['r_squared']:.4f}")
    if fit.get("rmse") is not None:
        metrics.append(f"RMSE = {fit['rmse']:.4g}")
    tail = ("  |  " + ", ".join(metrics)) if metrics else ""
    return f"{curve} [{name}, n={points}]  {detail}{tail}"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LucidGraph")
        self.setGeometry(fitted_window_rect(self.screen().availableGeometry()))
        self.setMinimumSize(min(840, self.width()), min(540, self.height()))
        self.setAcceptDrops(True)

        self.source = None
        self.frame = None
        self._sample_demo = False
        self.job_dir = None
        self.result = None
        self.curve_series = None
        self.log_y_right = False
        self.curve_labels = {}
        self.curve_limits = {}
        self.plot_style = normalize_style({})
        self.plot_fonts = {
            "chinese_font": self.plot_style["chinese_font"],
            "english_font": self.plot_style["english_font"],
        }
        self._last_plot_config: dict | None = None
        self._skip_reuse_once = False
        self._last_open_dir = ""
        self._last_export_dir = ""
        self._persist_preferences = os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
        self.process = None
        self._closing = False
        self.smoke_destination = None
        self._last_status = ""
        self._last_xy = ("", "")
        self._stats_expanded = False

        icon = resource_root() / "assets" / "app.ico"
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))

        central = QWidget()
        self.setCentralWidget(central)
        outer_v = QVBoxLayout(central)
        outer_v.setContentsMargins(0, 0, 0, 0)
        outer_v.setSpacing(0)

        body_h = QHBoxLayout()
        body_h.setContentsMargins(0, 0, 0, 0)
        body_h.setSpacing(0)

        # ══════════════════════════════════════════════════════════════════════
        # 左侧轻盈导航与控制栏（196px）
        # ══════════════════════════════════════════════════════════════════════
        sidebar = QFrame(objectName="sidebar")
        sidebar.setFixedWidth(196)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 18, 14, 14)
        side.setSpacing(6)

        # 艺术感品牌字标（上方不放图标，严格水平居中于 sidebar）
        side.addSpacing(4)
        brand_row = QHBoxLayout()
        brand_row.setSpacing(0)
        brand_row.setContentsMargins(0, 0, 0, 0)
        self.brand_label = QLabel(
            '<span style="color:#161d1a;font-weight:700;">Lucid</span>'
            '<span style="color:#0e7c70;font-weight:600;font-style:italic;">Graph</span>',
            objectName="brand",
        )
        self.brand_label.setTextFormat(Qt.RichText)
        self.brand_label.setAlignment(Qt.AlignCenter)
        brand_row.addStretch()
        brand_row.addWidget(self.brand_label, 0, Qt.AlignVCenter)
        brand_row.addStretch()
        side.addLayout(brand_row)
        side.addSpacing(14)

        # 视图导航（替代旧版标签栏）
        side.addWidget(QLabel("视图", objectName="sideGroup"))
        self.nav_buttons: list[QPushButton] = []
        for idx, (label, icon_name) in enumerate((("数据工作台", "table"), ("图表画廊", "chart"), ("运行记录", "terminal"))):
            btn = QPushButton(label, objectName="navItem")
            btn.setIcon(svg_icon(icon_name, "#5b6661", 15))
            btn.setProperty("active", idx == 0)
            btn.clicked.connect(lambda _=False, i=idx: self._switch_view(i))
            self.nav_buttons.append(btn)
            side.addWidget(btn)

        side.addSpacing(8)
        side.addWidget(QLabel("文件", objectName="sideGroup"))

        self.open_button = QPushButton("导入数据", objectName="sideAction")
        self.open_button.setIcon(svg_icon("upload", "#4a5450", 15, "#aeb6b2"))
        self.open_button.clicked.connect(self.choose_file)
        side.addWidget(self.open_button)

        self.sample_button = QPushButton("载入示例", objectName="sideAction")
        self.sample_button.setIcon(svg_icon("sparkles", "#0e7c70", 15, "#aeb6b2"))
        self.sample_button.clicked.connect(self.open_sample)
        side.addWidget(self.sample_button)

        self.waterfall_sample_button = QPushButton("3D瀑布示例", objectName="sideAction")
        self.waterfall_sample_button.setIcon(svg_icon("layers", "#0e7c70", 15, "#aeb6b2"))
        self.waterfall_sample_button.clicked.connect(self.open_waterfall_sample)
        side.addWidget(self.waterfall_sample_button)

        self.open_output_button = QPushButton("任务文件夹", objectName="sideAction")
        self.open_output_button.setIcon(svg_icon("folder", "#4a5450", 15, "#aeb6b2"))
        self.open_output_button.clicked.connect(self.open_job)
        self.open_output_button.setEnabled(False)
        side.addWidget(self.open_output_button)

        side.addStretch(1)

        # 左下数据仪表小卡（致敬 IDown Telemetry 卡片，导入后亮起）
        self.telemetry_card = QFrame(objectName="telemetryCard")
        tel_layout = QVBoxLayout(self.telemetry_card)
        tel_layout.setContentsMargins(11, 9, 11, 10)
        tel_layout.setSpacing(6)
        tel_layout.addWidget(QLabel("数据概览", objectName="telTitle"))
        tel_grid = QGridLayout()
        tel_grid.setHorizontalSpacing(10)
        tel_grid.setVerticalSpacing(6)
        self.stats = []
        for idx, name in enumerate(("行数", "字段", "缺失", "图表")):
            cell = QVBoxLayout()
            cell.setSpacing(1)
            cell.addWidget(QLabel(name, objectName="telKey"))
            val = QLabel("—", objectName="telVal")
            cell.addWidget(val)
            self.stats.append(val)
            tel_grid.addLayout(cell, idx // 2, idx % 2)
        tel_layout.addLayout(tel_grid)
        self.telemetry_card.setVisible(False)
        side.addWidget(self.telemetry_card)
        side.addSpacing(6)

        # 关于 + 圆圈感叹号（保持严格水平与垂直居中）
        self.info_button = InfoButton(self)
        about_row = QHBoxLayout()
        about_row.setSpacing(6)
        self.about_button = QPushButton("关于", objectName="aboutBtn")
        self.about_button.clicked.connect(self.info_button.show_info)
        self.about_button.installEventFilter(self.info_button)
        about_row.addStretch()
        about_row.addWidget(self.about_button, 0)
        about_row.addWidget(self.info_button, 0, Qt.AlignVCenter)
        about_row.addStretch()
        side.addLayout(about_row)

        self.run_button = QPushButton("开始绘图", objectName="primary")
        self.run_button.setIcon(svg_icon("play", "#ffffff", 14, "#969e9a"))
        self.run_button.clicked.connect(self.generate)
        self.run_button.setEnabled(False)
        side.addWidget(self.run_button)
        body_h.addWidget(sidebar)

        # ══════════════════════════════════════════════════════════════════════
        # 右侧主区域：顶部命令栏 + 内容堆叠区
        # ══════════════════════════════════════════════════════════════════════
        right_panel = QWidget(objectName="mainSurface")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # 兼容隐藏控件
        self.major_grid = QCheckBox("主网格", self)
        self.minor_grid = QCheckBox("次网格", self)
        self.major_grid.hide()
        self.minor_grid.hide()
        self.major_grid.toggled.connect(self._update_curve_summary)
        self.minor_grid.toggled.connect(self._update_curve_summary)
        self.path_edit = QLineEdit(self)
        self.path_edit.setReadOnly(True)
        self.path_edit.hide()

        # 顶部统一命令栏（48px，上下文自适应）
        self.command_bar = QFrame(objectName="commandBar")
        self.command_bar.setFixedHeight(48)
        cmd_layout = QHBoxLayout(self.command_bar)
        cmd_layout.setContentsMargins(16, 0, 16, 0)
        cmd_layout.setSpacing(8)

        self.file_icon_lbl = QLabel()
        self.file_icon_lbl.setPixmap(svg_pixmap("file_text", "#0e7c70", 16))
        cmd_layout.addWidget(self.file_icon_lbl)

        self.file_name_label = QLabel("未加载数据", objectName="fileName")
        self.file_name_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.file_name_label.setMinimumWidth(80)
        cmd_layout.addWidget(self.file_name_label, 1)

        self.sheet_combo = QComboBox()
        self.sheet_combo.setMinimumWidth(116)
        self.sheet_combo.setMaximumWidth(170)
        self.sheet_combo.setVisible(False)
        self.sheet_combo.currentTextChanged.connect(self.reload_sheet)
        cmd_layout.addWidget(self.sheet_combo)

        self.reload_file_btn = QPushButton(objectName="ghostBtn")
        self.reload_file_btn.setFixedSize(28, 28)
        self.reload_file_btn.setIcon(svg_icon("refresh", "#4a5450", 14, "#b5bdb9"))
        self.reload_file_btn.setToolTip("重新读取当前文件 (Ctrl+R)")
        self.reload_file_btn.setVisible(False)
        self.reload_file_btn.clicked.connect(self.reload_current_file)
        cmd_layout.addWidget(self.reload_file_btn)

        # 上下文工具组：根据当前视图切换，极简无冗余
        self.cmd_stack = QStackedWidget()
        self.cmd_stack.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)

        # Cmd 0: 数据工作台工具（四个完全等宽、同风格的精致点击框）
        cmd_data = QWidget()
        cmd_data_h = QHBoxLayout(cmd_data)
        cmd_data_h.setContentsMargins(0, 0, 0, 0)
        cmd_data_h.setSpacing(6)
        cmd_data_h.addStretch(1)

        self.curve_button = QPushButton("曲线拟合", objectName="topActionBtn")
        self.curve_button.setFixedHeight(32)
        self.curve_button.setIcon(svg_icon("sliders", "#3f4945", 14, "#aeb6b2"))
        self.curve_button.setProperty("active", False)
        self.curve_button.setEnabled(False)
        self.curve_button.clicked.connect(lambda: self.edit_curves(0))
        cmd_data_h.addWidget(self.curve_button)

        self.style_button = QPushButton("样式配色", objectName="topActionBtn")
        self.style_button.setFixedHeight(32)
        self.style_button.setIcon(svg_icon("sparkles", "#3f4945", 14, "#aeb6b2"))
        self.style_button.setProperty("active", False)
        self.style_button.setEnabled(False)
        self.style_button.clicked.connect(lambda: self.edit_curves(1))
        cmd_data_h.addWidget(self.style_button)

        self.export_cfg_button = QPushButton("导出画布", objectName="topActionBtn")
        self.export_cfg_button.setFixedHeight(32)
        self.export_cfg_button.setIcon(svg_icon("download", "#3f4945", 14, "#aeb6b2"))
        self.export_cfg_button.setProperty("active", False)
        self.export_cfg_button.setEnabled(False)
        self.export_cfg_button.clicked.connect(lambda: self.edit_curves(2))
        cmd_data_h.addWidget(self.export_cfg_button)

        self.stats_toggle_btn = QPushButton("统计参数", objectName="topActionBtn")
        self.stats_toggle_btn.setFixedHeight(32)
        self.stats_toggle_btn.setCheckable(True)
        self.stats_toggle_btn.setIcon(svg_icon("chevron_down", "#3f4945", 14, "#aeb6b2"))
        self.stats_toggle_btn.toggled.connect(self._on_stats_toggle)
        cmd_data_h.addWidget(self.stats_toggle_btn)
        self.cmd_stack.addWidget(cmd_data)

        # Cmd 1: 图表画廊工具（同风格等宽按钮组）
        cmd_gallery = QWidget()
        cmd_gal_h = QHBoxLayout(cmd_gallery)
        cmd_gal_h.setContentsMargins(0, 0, 0, 0)
        cmd_gal_h.setSpacing(8)
        cmd_gal_h.addStretch(1)
        self.copy_button = QPushButton("复制", objectName="topActionBtn")
        self.copy_button.setFixedSize(96, 32)
        self.copy_button.setIcon(svg_icon("copy", "#3f4945", 14, "#aeb6b2"))
        self.copy_button.setEnabled(False)
        self.copy_button.clicked.connect(self.copy_current_chart)
        cmd_gal_h.addWidget(self.copy_button)

        self.save_one_button = QPushButton("另存", objectName="topActionBtn")
        self.save_one_button.setFixedSize(96, 32)
        self.save_one_button.setIcon(svg_icon("save", "#3f4945", 14, "#aeb6b2"))
        self.save_one_button.setEnabled(False)
        self.save_one_button.clicked.connect(self.save_current_chart)
        cmd_gal_h.addWidget(self.save_one_button)

        self.export_button = QPushButton("导出全部", objectName="topActionBtn")
        self.export_button.setFixedSize(96, 32)
        self.export_button.setIcon(svg_icon("download", "#3f4945", 14, "#aeb6b2"))
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_all)
        cmd_gal_h.addWidget(self.export_button)

        self.large_button = QPushButton("放大", objectName="topActionBtn")
        self.large_button.setFixedSize(96, 32)
        self.large_button.setIcon(svg_icon("maximize", "#0e7c70", 14, "#aeb6b2"))
        self.large_button.setEnabled(False)
        self.large_button.clicked.connect(self.show_large)
        cmd_gal_h.addWidget(self.large_button)
        self.cmd_stack.addWidget(cmd_gallery)

        # Cmd 2: 运行记录工具
        cmd_log = QWidget()
        cmd_log_h = QHBoxLayout(cmd_log)
        cmd_log_h.setContentsMargins(0, 0, 0, 0)
        cmd_log_h.addStretch(1)
        copy_log_btn = QPushButton("复制日志", objectName="topActionBtn")
        copy_log_btn.setFixedSize(112, 32)
        copy_log_btn.setIcon(svg_icon("copy", "#3f4945", 14))
        copy_log_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.log.toPlainText()))
        cmd_log_h.addWidget(copy_log_btn)
        self.cmd_stack.addWidget(cmd_log)

        cmd_layout.addWidget(self.cmd_stack)
        right_layout.addWidget(self.command_bar)

        # 可折叠的统计参数条（仅在需要时轻柔滑出）
        self.stat_options_bar = QFrame(objectName="statBar")
        options = QHBoxLayout(self.stat_options_bar)
        options.setContentsMargins(16, 7, 16, 7)
        options.setSpacing(10)
        options.addWidget(QLabel("目标列", objectName="muted"))
        self.target_combo = QComboBox()
        self.target_combo.addItem("自动探索", "")
        self.target_combo.setMinimumWidth(160)
        options.addWidget(self.target_combo)
        options.addSpacing(8)
        options.addWidget(QLabel("分析上限", objectName="muted"))
        self.row_limit = QSpinBox()
        self.row_limit.setRange(5, 200000)
        self.row_limit.setValue(10000)
        self.row_limit.setSingleStep(1000)
        self.row_limit.setFixedWidth(104)
        options.addWidget(self.row_limit)
        options.addStretch()
        self.stat_options_bar.setVisible(False)
        right_layout.addWidget(self.stat_options_bar)

        # 主体堆叠：0=空状态画布 / 1=工作区视图
        self.main_stack = QStackedWidget()
        right_layout.addWidget(self.main_stack, 1)

        # ── Page 0: 极简空状态画布（致敬 IDown .empty-hint）──────────────────
        self.empty_page = QWidget(objectName="emptyCanvas")
        self.empty_page.setProperty("dragActive", False)
        empty_v = QVBoxLayout(self.empty_page)
        empty_v.setContentsMargins(24, 24, 24, 24)
        empty_v.setSpacing(14)
        empty_v.setAlignment(Qt.AlignCenter)

        self.empty_trigger = QPushButton(objectName="emptyTrigger")
        self.empty_trigger.setFixedSize(64, 64)
        self.empty_trigger.setIcon(svg_icon("upload", "#0e7c70", 24))
        self.empty_trigger.setIconSize(QSize(24, 24))
        self.empty_trigger.setToolTip("导入 CSV / XLSX / TXT")
        self.empty_trigger.clicked.connect(self.choose_file)

        trigger_row = QHBoxLayout()
        trigger_row.addStretch()
        trigger_row.addWidget(self.empty_trigger)
        trigger_row.addStretch()
        empty_v.addLayout(trigger_row)

        empty_title = QLabel("拖入或选择 CSV / XLSX / TXT")
        empty_title.setAlignment(Qt.AlignCenter)
        empty_title.setStyleSheet("font-size: 14px; font-weight: 500; color: #3f4945;")
        empty_v.addWidget(empty_title)

        self.main_stack.addWidget(self.empty_page)

        # ── Page 1: 三视图核心区（隐藏原 TabBar，由左侧栏无缝驱动）──────────
        self.tabs = QTabWidget()
        self.tabs.setObjectName("mainTabs")
        self.tabs.tabBar().hide()
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # ── View 0: 数据工作台 ──────────────────────────────────────────────
        preview = QWidget()
        preview_v = QVBoxLayout(preview)
        preview_v.setContentsMargins(0, 0, 0, 0)
        preview_v.setSpacing(0)

        # 单行清爽 X/Y/分组 坐标栏
        self.axis_controls = QFrame(objectName="xyBar")
        axes = QHBoxLayout(self.axis_controls)
        axes.setContentsMargins(16, 8, 16, 8)
        axes.setSpacing(8)
        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.group_combo = QComboBox()
        for label, combo in (("X", self.x_combo), ("Y", self.y_combo), ("分组", self.group_combo)):
            axes.addWidget(QLabel(label, objectName="sectionTitle"))
            combo.setMinimumWidth(90)
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            axes.addWidget(combo, 1)
        # 对数坐标统一在「曲线、坐标与拟合」中勾选；此处保留隐藏控件同步状态
        self.log_x = QCheckBox("X 轴对数", self)
        self.log_x.hide()
        self.log_x.toggled.connect(self._update_curve_summary)
        self.log_y = QCheckBox("左纵轴对数", self)
        self.log_y.hide()
        self.log_y.toggled.connect(self._update_curve_summary)
        axes.addSpacing(6)
        self.curve_summary = QLabel("1 组曲线 · 单纵轴", objectName="monoMuted")
        axes.addWidget(self.curve_summary)
        self.reset_curves_button = QPushButton("重置", objectName="ghostBtn")
        self.reset_curves_button.setIcon(svg_icon("rotate_ccw", "#6b7570", 13, "#b5bdb9"))
        self.reset_curves_button.clicked.connect(self.reset_curves)
        axes.addWidget(self.reset_curves_button)
        self.x_combo.currentIndexChanged.connect(self._on_axis_combo_changed)
        self.y_combo.currentIndexChanged.connect(self._on_axis_combo_changed)
        self.axis_controls.hide()
        preview_v.addWidget(self.axis_controls)

        # 下方左右分栏：左侧精巧面板（图表类型+字段） + 右侧通透数据表
        workspace_body = QHBoxLayout()
        workspace_body.setContentsMargins(14, 12, 14, 12)
        workspace_body.setSpacing(14)

        self.left_config_panel = QFrame(objectName="panelBox")
        self.left_config_panel.setFixedWidth(226)
        left_p = QVBoxLayout(self.left_config_panel)
        left_p.setContentsMargins(12, 12, 12, 12)
        left_p.setSpacing(10)

        left_p.addWidget(QLabel("图表类型", objectName="eyebrow"))
        chart_grid = QGridLayout()
        chart_grid.setHorizontalSpacing(8)
        chart_grid.setVerticalSpacing(6)
        self.chart_types = {}
        for index, (key, label) in enumerate(CHART_TYPES.items()):
            compact = {"heatmap": "热力图"}.get(key, label)
            checkbox = QCheckBox(compact)
            checkbox.setObjectName("chartChoice")
            checkbox.setEnabled(False)
            checkbox.toggled.connect(self.sync_axis_controls)
            self.chart_types[key] = checkbox
            chart_grid.addWidget(checkbox, index // 2, index % 2)
        left_p.addLayout(chart_grid)

        sep_line = QFrame(objectName="hSep")
        left_p.addWidget(sep_line)

        field_hdr = QHBoxLayout()
        field_hdr.addWidget(QLabel("分析字段", objectName="eyebrow"))
        field_hdr.addStretch()
        self.field_count_label = QLabel("0/0", objectName="monoMuted")
        field_hdr.addWidget(self.field_count_label)
        left_p.addLayout(field_hdr)

        self.field_filter = QLineEdit()
        self.field_filter.setPlaceholderText("筛选字段…")
        self.field_filter.setClearButtonEnabled(True)
        self.field_filter.textChanged.connect(self._filter_columns)
        left_p.addWidget(self.field_filter)

        self.columns = QListWidget()
        self.columns.itemChanged.connect(self.update_chart_availability)
        left_p.addWidget(self.columns, 1)

        all_btn = QPushButton("全选 / 清空")
        all_btn.clicked.connect(self.toggle_columns)
        left_p.addWidget(all_btn)
        workspace_body.addWidget(self.left_config_panel)

        table_col = QVBoxLayout()
        table_col.setSpacing(6)
        self.preview_note = QLabel("", objectName="monoMuted")
        table_col.addWidget(self.preview_note)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        table_col.addWidget(self.table, 1)
        table_col.addStretch(0)
        workspace_body.addLayout(table_col, 1)

        preview_v.addLayout(workspace_body, 1)
        self.tabs.addTab(preview, "数据预览")

        # ── View 1: 图表画廊 ────────────────────────────────────────────────
        gallery = QWidget()
        gallery_layout = QVBoxLayout(gallery)
        gallery_layout.setContentsMargins(14, 12, 14, 12)
        gallery_layout.setSpacing(8)

        self.gallery_note = QLabel("", objectName="monoMuted")
        gallery_layout.addWidget(self.gallery_note)

        splitter = QSplitter(Qt.Horizontal)
        self.chart_list = QListWidget()
        self.chart_list.setMinimumWidth(164)
        self.chart_list.setMaximumWidth(250)
        self.chart_list.currentRowChanged.connect(self.show_chart)
        splitter.addWidget(self.chart_list)

        self.right_gallery_splitter = QSplitter(Qt.Vertical)
        self.chart_area = QScrollArea()
        self.chart_area.setWidgetResizable(True)
        self.chart_area.setStyleSheet("QScrollArea { background: #ffffff; border: 1px solid #e4e1d8; border-radius: 9px; }")
        self.chart_area.viewport().setStyleSheet("background: #ffffff;")
        self.chart_image = PreviewCanvas("图表将在这里显示")
        self.chart_image.doubleClicked.connect(self.show_large)
        self.chart_image.copyRequested.connect(self.copy_current_chart)
        self.chart_image.saveRequested.connect(self.save_current_chart)
        self.chart_area.setWidget(self.chart_image)
        self.right_gallery_splitter.addWidget(self.chart_area)

        self.fit_panel = QFrame(objectName="panelBox")
        self.fit_panel.setMaximumHeight(144)
        fit_v = QVBoxLayout(self.fit_panel)
        fit_v.setContentsMargins(12, 8, 12, 8)
        fit_v.setSpacing(5)
        fit_hdr = QHBoxLayout()
        fit_hdr.addWidget(QLabel("拟合参数", objectName="eyebrow"))
        fit_hdr.addStretch()
        copy_fit_btn = QPushButton("复制", objectName="ghostBtn")
        copy_fit_btn.setIcon(svg_icon("copy", "#4a5450", 13))
        copy_fit_btn.clicked.connect(self._copy_fit_summary)
        fit_hdr.addWidget(copy_fit_btn)
        fit_v.addLayout(fit_hdr)
        self.fit_summary_edit = QPlainTextEdit()
        self.fit_summary_edit.setReadOnly(True)
        self.fit_summary_edit.setMaximumHeight(92)
        fit_v.addWidget(self.fit_summary_edit)
        self.fit_panel.setVisible(False)
        self.right_gallery_splitter.addWidget(self.fit_panel)
        self.right_gallery_splitter.setStretchFactor(0, 5)
        self.right_gallery_splitter.setStretchFactor(1, 1)

        splitter.addWidget(self.right_gallery_splitter)
        splitter.setSizes([188, 900])
        gallery_layout.addWidget(splitter, 1)
        self.tabs.addTab(gallery, "图表结果")

        # ── View 2: 运行记录 ────────────────────────────────────────────────
        log_page = QWidget()
        log_layout = QVBoxLayout(log_page)
        log_layout.setContentsMargins(14, 12, 14, 12)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        log_layout.addWidget(self.log, 1)
        self.tabs.addTab(log_page, "运行记录")

        self.main_stack.addWidget(self.tabs)
        self.main_stack.setCurrentIndex(0)
        body_h.addWidget(right_panel, 1)
        outer_v.addLayout(body_h, 1)

        # ══════════════════════════════════════════════════════════════════════
        # 底部超薄精密状态栏（32px，致敬 IDown .statusbar）
        # ══════════════════════════════════════════════════════════════════════
        self.status_frame = QFrame(objectName="statusBarFrame")
        self.status_frame.setProperty("state", "normal")
        self.status_frame.setFixedHeight(32)
        sb = QHBoxLayout(self.status_frame)
        sb.setContentsMargins(14, 0, 14, 0)
        sb.setSpacing(8)

        self.status_dot = QFrame()
        self.status_dot.setFixedSize(7, 7)
        self.status_dot.setStyleSheet("background: #0f7b55; border-radius: 3px;")
        sb.addWidget(self.status_dot)

        self.status_label = QLabel("就绪", objectName="statusText")
        self.status_label.setProperty("state", "normal")
        sb.addWidget(self.status_label, 1)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setFixedWidth(160)
        self.progress.setVisible(False)
        sb.addWidget(self.progress)

        self.view_log_btn = QPushButton("查看日志", objectName="errorLinkBtn")
        self.view_log_btn.setVisible(False)
        self.view_log_btn.clicked.connect(self._jump_to_log)
        sb.addWidget(self.view_log_btn)

        outer_v.addWidget(self.status_frame)

        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.poll_status)

        self._load_preferences()
        self._bind_shortcuts()

    def _preferences_path(self) -> Path:
        return data_root() / "preferences.json"

    def _load_preferences(self) -> None:
        if not self._persist_preferences:
            return
        try:
            path = self._preferences_path()
            if not path.is_file():
                return
            payload = json.loads(path.read_text(encoding="utf-8"))
            style = normalize_style(payload)
            self.plot_style = style
            self.major_grid.blockSignals(True)
            self.minor_grid.blockSignals(True)
            self.major_grid.setChecked(style["major_grid"])
            self.minor_grid.setChecked(style["minor_grid"])
            self.major_grid.blockSignals(False)
            self.minor_grid.blockSignals(False)
            self.plot_fonts = {"chinese_font": style["chinese_font"], "english_font": style["english_font"]}
            open_dir = payload.get("last_open_dir", "")
            export_dir = payload.get("last_export_dir", "")
            if isinstance(open_dir, str) and Path(open_dir).is_dir():
                self._last_open_dir = open_dir
            if isinstance(export_dir, str) and Path(export_dir).is_dir():
                self._last_export_dir = export_dir
            last_cfg = payload.get("last_plot_config")
            if isinstance(last_cfg, dict):
                self._last_plot_config = last_cfg
        except Exception:
            pass

    def _save_preferences(self) -> None:
        if not self._persist_preferences:
            return
        try:
            current = self._current_style_options()
            payload = {key: current[key] for key in PERSISTED_STYLE_KEYS}
            payload["last_open_dir"] = self._last_open_dir
            payload["last_export_dir"] = self._last_export_dir
            if isinstance(self._last_plot_config, dict):
                payload["last_plot_config"] = self._last_plot_config
            path = self._preferences_path()
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(path)
        except Exception:
            pass

    def _capture_current_plot_config(self) -> dict:
        style = self._current_style_options()
        return {
            "chart_types": self.selected_chart_types(),
            "x": self.x_combo.currentData(),
            "y": self.y_combo.currentData(),
            "group": self.group_combo.currentData(),
            "target": self.target_combo.currentData(),
            "max_rows": int(self.row_limit.value()),
            "log_x": self.log_x.isChecked(),
            "log_y": self.log_y.isChecked(),
            "log_y_right": bool(self.log_y_right),
            "series": [dict(item) for item in self.curve_series] if self.curve_series else None,
            "axis_labels": dict(self.curve_labels),
            "axis_limits": {k: dict(v) for k, v in self.curve_limits.items()},
            "chart_title": style["chart_title"],
            "panel_tag": style["panel_tag"],
        }

    def _apply_last_plot_config(self) -> None:
        if self.frame is None or not self._last_plot_config:
            return
        if not self.plot_style.get("reuse_last_plot_settings", True):
            return
        cfg = self._last_plot_config
        cols = set(self.frame.columns)

        # 1. 沿用在新数据中可用的图表类型
        prev_types = [k for k in (cfg.get("chart_types") or []) if k in self.chart_types and self.chart_types[k].isEnabled()]
        if prev_types:
            for key, checkbox in self.chart_types.items():
                checkbox.setChecked(key in prev_types)

        # 2. 沿用同名存在的 X / Y / 分组 / 目标列与行数上限
        if cfg.get("x") in cols:
            self.x_combo.blockSignals(True)
            self.x_combo.setCurrentText(cfg["x"])
            self.x_combo.blockSignals(False)
        if cfg.get("y") in cols and self.y_combo.findData(cfg["y"]) >= 0:
            self.y_combo.blockSignals(True)
            self.y_combo.setCurrentText(cfg["y"])
            self.y_combo.blockSignals(False)
        self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())

        prev_group = cfg.get("group") or ""
        if prev_group and prev_group in cols:
            self.group_combo.setCurrentText(prev_group)
        elif not prev_group:
            self.group_combo.setCurrentIndex(0)

        prev_target = cfg.get("target") or ""
        if prev_target and prev_target in cols:
            t_idx = self.target_combo.findData(prev_target)
            if t_idx >= 0:
                self.target_combo.setCurrentIndex(t_idx)

        prev_rows = cfg.get("max_rows")
        if isinstance(prev_rows, int) and 5 <= prev_rows <= 200000:
            self.row_limit.setValue(prev_rows)

        # 3. 沿用对数坐标、多曲线、标题与显示范围
        import pandas as pd
        cur_x = self.x_combo.currentData()
        is_date_x = bool(cur_x and cur_x in cols and pd.api.types.is_datetime64_any_dtype(self.frame[cur_x]))
        self.log_x.setChecked(bool(cfg.get("log_x")) and not is_date_x)
        self.log_y.setChecked(bool(cfg.get("log_y")))
        self.log_y_right = bool(cfg.get("log_y_right"))

        prev_series = cfg.get("series")
        if isinstance(prev_series, list) and prev_series:
            valid_series = []
            for item in prev_series:
                if not isinstance(item, dict):
                    continue
                if item.get("x") in cols and item.get("y") in cols:
                    cleaned = dict(item)
                    if cleaned.get("yerr") and cleaned["yerr"] not in cols:
                        cleaned.pop("yerr", None)
                    valid_series.append(cleaned)
            if valid_series and any(s.get("axis") == "left" for s in valid_series):
                self.curve_series = valid_series

        if isinstance(cfg.get("axis_labels"), dict):
            self.curve_labels = {k: str(v) for k, v in cfg["axis_labels"].items() if str(v).strip()}
        if isinstance(cfg.get("axis_limits"), dict):
            self.curve_limits = {k: dict(v) for k, v in cfg["axis_limits"].items() if isinstance(v, dict)}
        self.plot_style["chart_title"] = str(cfg.get("chart_title") or "")
        self.plot_style["panel_tag"] = str(cfg.get("panel_tag") or "")
        self.sync_axis_controls()

    def _fit_data_table(self) -> None:
        """根据预览数据自动调整表格高度与列宽：一般情况严格等列宽，列多/文本长时自适应不挤压。"""
        if not hasattr(self, "table"):
            return
        cols = self.table.columnCount()
        rows = self.table.rowCount()
        if cols <= 0:
            return

        fm = self.table.fontMetrics()
        header = self.table.horizontalHeader()
        natural: list[int] = []
        sample_rows = min(rows, 100)
        for c in range(cols):
            hdr_item = self.table.horizontalHeaderItem(c)
            w = fm.horizontalAdvance(hdr_item.text()) if hdr_item else 40
            for r in range(sample_rows):
                item = self.table.item(r, c)
                if item is not None:
                    w = max(w, fm.horizontalAdvance(item.text()))
            natural.append(max(76, min(260, w + 30)))

        # 根据实际行数自适应表格高度：少量行时紧贴最后一行底边，大量行时占满容器并滚动
        row_h = self.table.verticalHeader().defaultSectionSize()
        header_h = max(30, header.height(), header.sizeHint().height())
        frame_w = self.table.frameWidth() * 2
        content_h = header_h + rows * row_h + frame_w
        parent_w = self.table.parentWidget()
        avail_h = max(240, (parent_w.height() - 48) if parent_w else 480)
        needs_vscroll = content_h > avail_h

        if rows > 0 and not needs_vscroll:
            self.table.setMaximumHeight(content_h + 2)
        else:
            self.table.setMaximumHeight(16777215)

        v_header_w = self.table.verticalHeader().width()
        if v_header_w <= 0:
            v_header_w = max(32, fm.horizontalAdvance(str(max(rows, 1))) + 18)
        vscroll_w = 14 if needs_vscroll else 0
        total_w = self.table.width() - v_header_w - frame_w - vscroll_w
        if total_w <= 60:
            return

        equal_w = total_w // cols
        max_nat = max(natural)

        if equal_w >= 86 and max_nat <= equal_w * 1.25:
            # 一般情况：严格等列宽撑满表格可视区，余数像素均匀吸收避免多余水平滚动条
            rem = total_w - equal_w * cols
            for c in range(cols):
                self.table.setColumnWidth(c, equal_w + (1 if c < rem else 0))
        elif sum(natural) <= total_w:
            # 个别列略长但总宽未超出视口：优先保持等宽，仅给超长列让渡所需宽度，剩余列等宽
            fixed = {c: natural[c] for c in range(cols) if natural[c] > equal_w}
            free_cols = [c for c in range(cols) if c not in fixed]
            rem_w = total_w - sum(fixed.values())
            if free_cols and rem_w >= len(free_cols) * 76:
                each = rem_w // len(free_cols)
                rem = rem_w - each * len(free_cols)
                for idx, c in enumerate(free_cols):
                    self.table.setColumnWidth(c, each + (1 if idx < rem else 0))
                for c, w in fixed.items():
                    self.table.setColumnWidth(c, w)
            else:
                extra = (total_w - sum(natural)) // cols
                rem = total_w - sum(natural) - extra * cols
                for c in range(cols):
                    self.table.setColumnWidth(c, natural[c] + extra + (1 if c < rem else 0))
        else:
            # 宽表或较多超长列：短列使用统一等宽基准，超长列按内容加宽并开启水平滚动条
            sorted_nat = sorted(natural)
            base_w = max(96, sorted_nat[len(sorted_nat) // 2])
            for c in range(cols):
                self.table.setColumnWidth(c, max(base_w, natural[c]))

    def _current_style_options(self) -> dict:
        merged = dict(self.plot_style)
        merged["major_grid"] = self.major_grid.isChecked()
        merged["minor_grid"] = self.minor_grid.isChecked()
        merged["chinese_font"] = self.plot_fonts.get("chinese_font", merged.get("chinese_font", DEFAULT_STYLE["chinese_font"]))
        merged["english_font"] = self.plot_fonts.get("english_font", merged.get("english_font", DEFAULT_STYLE["english_font"]))
        return normalize_style(merged)

    def _dialog_dir(self, saved: str) -> str:
        return saved if saved and Path(saved).is_dir() else str(app_root())

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.choose_file)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.reload_current_file)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.generate)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.generate)
        QShortcut(QKeySequence(Qt.Key_F5), self, activated=self.generate)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=lambda: self.edit_curves(0))
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self._shortcut_save_chart)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=self._shortcut_copy_chart)

    def _shortcut_save_chart(self) -> None:
        if self.main_stack.currentIndex() == 1 and self.tabs.currentIndex() == 1 and self.save_one_button.isEnabled():
            self.save_current_chart()

    def _shortcut_copy_chart(self) -> None:
        focus = QApplication.focusWidget()
        if isinstance(focus, QPlainTextEdit) and focus.textCursor().hasSelection():
            focus.copy()
            return
        if isinstance(focus, QLineEdit) and focus.hasSelectedText():
            focus.copy()
            return
        if self.main_stack.currentIndex() == 1 and self.tabs.currentIndex() == 1 and self.copy_button.isEnabled():
            self.copy_current_chart()

    def _switch_view(self, index: int) -> None:
        if index == 2 or self.frame is not None or self.result is not None:
            self.main_stack.setCurrentIndex(1)
            self.tabs.setCurrentIndex(index)
        else:
            self.main_stack.setCurrentIndex(0)
            self._sync_nav_state(0)

    def _on_tab_changed(self, index: int) -> None:
        self._sync_nav_state(index)
        self.cmd_stack.setCurrentIndex(index)
        if index == 1 and self.chart_image.has_image():
            QTimer.singleShot(0, self.chart_image.refresh_scale)

    def _sync_nav_state(self, active_index: int) -> None:
        icons = ("table", "chart", "terminal")
        for idx, btn in enumerate(self.nav_buttons):
            active = idx == active_index
            btn.setProperty("active", active)
            btn.setIcon(svg_icon(icons[idx], "#0e7c70" if active else "#5b6661", 15))
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _set_status_style(self, state: str) -> None:
        self.status_frame.setProperty("state", state)
        self.status_label.setProperty("state", state)
        self.status_frame.style().unpolish(self.status_frame)
        self.status_frame.style().polish(self.status_frame)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        dot_color = {"error": "#c93632", "running": "#0e7c70", "success": "#0f7b55"}.get(state, "#8d9691")
        self.status_dot.setStyleSheet(f"background: {dot_color}; border-radius: 3px;")
        self.view_log_btn.setVisible(state == "error")

    def _jump_to_log(self) -> None:
        self.main_stack.setCurrentIndex(1)
        self.tabs.setCurrentIndex(2)

    def _on_stats_toggle(self, checked: bool) -> None:
        self._stats_expanded = checked
        self.stat_options_bar.setVisible(checked)
        self.stats_toggle_btn.setIcon(svg_icon("chevron_up" if checked else "chevron_down", "#0b695f" if checked else "#4a5450", 14))

    def _filter_columns(self, keyword: str) -> None:
        needle = keyword.strip().lower()
        for i in range(self.columns.count()):
            item = self.columns.item(i)
            item.setHidden(bool(needle) and needle not in item.text().lower())

    def _update_field_counter(self) -> None:
        total = self.columns.count()
        checked = sum(1 for i in range(total) if self.columns.item(i).checkState() == Qt.Checked)
        self.field_count_label.setText(f"{checked}/{total}")

    def _update_curve_summary(self, *args) -> None:
        parts = []
        style = self._current_style_options()
        xy = bool(set(self.selected_chart_types()) & XY_TYPES)
        if xy:
            if self.curve_series:
                dual = any(p.get("axis") == "right" for p in self.curve_series)
                parts.append(f"{len(self.curve_series)} 组曲线")
                parts.append("双纵轴" if dual else "单纵轴")
                fits = sorted({FIT_TYPES[p["fit"]] for p in self.curve_series if p.get("fit", "none") != "none"})
                if fits:
                    parts.append("拟合: " + "/".join(fits))
            else:
                parts.append("1 组曲线")
                parts.append("单纵轴")

        grids = []
        if style["major_grid"]:
            grids.append("主")
        if style["minor_grid"]:
            grids.append("次")
        if grids:
            parts.append("网格: " + "+".join(grids))

        fmts = "/".join(f.upper() for f in style["export_formats"])
        if style["export_formats"] != DEFAULT_STYLE["export_formats"] or style["dpi"] != DEFAULT_STYLE["dpi"]:
            parts.append(f"{fmts} {style['dpi']}dpi")
        if style["transparent"]:
            parts.append("透明底")

        logs = []
        if self.log_x.isChecked():
            logs.append("X")
        if self.log_y.isChecked():
            logs.append("左Y")
        if self.log_y_right:
            logs.append("右Y")
        if xy and logs:
            parts.append("对数: " + "/".join(logs))

        if self.curve_limits:
            parts.append("自定义范围")

        self.curve_summary.setText(" · ".join(parts) if parts else "默认样式")
        customized = bool(
            self.curve_series or self.log_y.isChecked() or self.log_y_right or self.log_x.isChecked()
            or self.curve_labels or self.curve_limits
            or style["chart_title"] or style["panel_tag"]
        )
        style_customized = bool(
            style["major_grid"]
            or style["minor_grid"]
            or style["chinese_font"] != DEFAULT_STYLE["chinese_font"]
            or style["english_font"] != DEFAULT_STYLE["english_font"]
            or style["frame_style"] != DEFAULT_STYLE["frame_style"]
            or style["palette"] != DEFAULT_STYLE["palette"]
            or style["cmap"] != DEFAULT_STYLE["cmap"]
            or style["line_style_mode"] != DEFAULT_STYLE["line_style_mode"]
            or style["legend_loc"] != DEFAULT_STYLE["legend_loc"]
            or style["legend_frame"] != DEFAULT_STYLE["legend_frame"]
            or style["font_scale"] != DEFAULT_STYLE["font_scale"]
        )
        export_customized = bool(
            style["export_formats"] != DEFAULT_STYLE["export_formats"]
            or style["dpi"] != DEFAULT_STYLE["dpi"]
            or style["svg_fonttype"] != DEFAULT_STYLE["svg_fonttype"]
            or style["transparent"] != DEFAULT_STYLE["transparent"]
            or style["rasterize_data"] != DEFAULT_STYLE["rasterize_data"]
            or style["size_preset"] != DEFAULT_STYLE["size_preset"]
            or style["layout_mode"] != DEFAULT_STYLE["layout_mode"]
            or style["waterfall_elev"] != DEFAULT_STYLE["waterfall_elev"]
            or style["waterfall_azim"] != DEFAULT_STYLE["waterfall_azim"]
            or style["waterfall_fill_alpha"] != DEFAULT_STYLE["waterfall_fill_alpha"]
        )
        self.curve_button.setProperty("active", customized)
        self.curve_button.setIcon(svg_icon("sliders", "#0b695f" if customized else "#3f4945", 14, "#aeb6b2"))
        self.curve_button.setToolTip(self.curve_summary.text())
        self.curve_button.style().unpolish(self.curve_button)
        self.curve_button.style().polish(self.curve_button)
        self.style_button.setProperty("active", style_customized)
        self.style_button.setIcon(svg_icon("sparkles", "#0b695f" if style_customized else "#3f4945", 14, "#aeb6b2"))
        self.style_button.style().unpolish(self.style_button)
        self.style_button.style().polish(self.style_button)
        self.export_cfg_button.setProperty("active", export_customized)
        self.export_cfg_button.setIcon(svg_icon("download", "#0b695f" if export_customized else "#3f4945", 14, "#aeb6b2"))
        self.export_cfg_button.style().unpolish(self.export_cfg_button)
        self.export_cfg_button.style().polish(self.export_cfg_button)
        self.reset_curves_button.setEnabled(customized and not self.is_running())

    def _on_axis_combo_changed(self, *args) -> None:
        current_xy = (self.x_combo.currentText(), self.y_combo.currentText())
        if self.curve_series:
            reply = QMessageBox.question(
                self,
                "切换坐标字段",
                "切换主界面 X/Y 将重置已配置的多曲线与拟合设置，是否继续？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                self.x_combo.blockSignals(True)
                self.y_combo.blockSignals(True)
                self.x_combo.setCurrentText(self._last_xy[0])
                self.y_combo.setCurrentText(self._last_xy[1])
                self.x_combo.blockSignals(False)
                self.y_combo.blockSignals(False)
                return
        self._last_xy = current_xy
        self.reset_curves()

    def is_running(self):
        return self.process is not None and self.process.state() != QProcess.NotRunning

    def message(self, text, state: str = "normal"):
        self.status_label.setText(text)
        self._set_status_style(state)
        self.log.appendPlainText(f"[{datetime.now():%H:%M:%S}] {text}")

    def choose_file(self):
        if self.is_running():
            self.message("请等待当前任务完成。")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "导入表格数据", self._dialog_dir(self._last_open_dir), "数据文件 (*.csv *.xlsx *.txt)"
        )
        if path:
            self._last_open_dir = str(Path(path).resolve().parent)
            self._save_preferences()
            self.load_file(path)

    def reload_current_file(self):
        if self.is_running() or not self.source:
            return
        if not Path(self.source).is_file():
            self.message("当前文件不存在，无法重新读取。", state="error")
            return
        saved_state = {
            "sheet": self.sheet_combo.currentText() if self.sheet_combo.isVisible() else None,
            "checked_columns": {
                self.columns.item(i).text()
                for i in range(self.columns.count())
                if self.columns.item(i).checkState() == Qt.Checked
            },
            "chart_types": self.selected_chart_types(),
            "x": self.x_combo.currentData(),
            "y": self.y_combo.currentData(),
            "group": self.group_combo.currentData(),
            "log_x": self.log_x.isChecked(),
            "log_y": self.log_y.isChecked(),
            "curve_series": list(self.curve_series) if self.curve_series else None,
            "log_y_right": self.log_y_right,
            "curve_labels": dict(self.curve_labels),
            "curve_limits": {k: dict(v) for k, v in self.curve_limits.items()},
            "target": self.target_combo.currentData(),
            "sample_demo": self._sample_demo,
        }
        self._skip_reuse_once = True
        self.load_file(self.source)
        if self.frame is None:
            return
        if saved_state["sheet"] and self.sheet_combo.isVisible():
            idx = self.sheet_combo.findText(saved_state["sheet"])
            if idx >= 0 and self.sheet_combo.currentIndex() != idx:
                self.sheet_combo.setCurrentIndex(idx)
                if self.frame is None:
                    return
        cols = set(self.frame.columns)
        if saved_state["checked_columns"] & cols:
            self.columns.blockSignals(True)
            for i in range(self.columns.count()):
                item = self.columns.item(i)
                item.setCheckState(Qt.Checked if item.text() in saved_state["checked_columns"] else Qt.Unchecked)
            self.columns.blockSignals(False)
            self.update_chart_availability()
        if saved_state["x"] in cols:
            self.x_combo.blockSignals(True)
            self.x_combo.setCurrentText(saved_state["x"])
            self.x_combo.blockSignals(False)
        if saved_state["y"] in cols and self.y_combo.findData(saved_state["y"]) >= 0:
            self.y_combo.blockSignals(True)
            self.y_combo.setCurrentText(saved_state["y"])
            self.y_combo.blockSignals(False)
        self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())
        if saved_state["group"] and saved_state["group"] in cols:
            self.group_combo.setCurrentText(saved_state["group"])
        self.log_x.setChecked(saved_state["log_x"])
        self.log_y.setChecked(saved_state["log_y"])
        if saved_state["target"] and saved_state["target"] in cols:
            t_idx = self.target_combo.findData(saved_state["target"])
            if t_idx >= 0:
                self.target_combo.setCurrentIndex(t_idx)
        for key, checkbox in self.chart_types.items():
            if checkbox.isEnabled():
                checkbox.setChecked(key in saved_state["chart_types"])
        if saved_state["curve_series"]:
            valid_series = [s for s in saved_state["curve_series"] if s.get("x") in cols and s.get("y") in cols]
            if valid_series and any(s.get("axis") == "left" for s in valid_series):
                self.curve_series = valid_series
        self.log_y_right = saved_state["log_y_right"]
        self.curve_labels = saved_state["curve_labels"]
        self.curve_limits = saved_state["curve_limits"]
        self._sample_demo = saved_state["sample_demo"]
        self._update_curve_summary()
        self.message(f"已重新读取 {Path(self.source).name}（{len(self.frame):,} 行 × {len(self.frame.columns)} 列）", state="success")

    def open_sample(self):
        if self.is_running():
            self.message("请等待当前任务完成。")
            return
        self._skip_reuse_once = True
        self.load_file(str(app_root() / "samples" / "VO2_热滞回线_模拟.csv"))
        if self.frame is not None:
            self._sample_demo = True
            self.x_combo.blockSignals(True)
            self.y_combo.blockSignals(True)
            self.x_combo.setCurrentText("温度（°C）")
            self.y_combo.setCurrentText("电阻（Ω）")
            self.x_combo.blockSignals(False)
            self.y_combo.blockSignals(False)
            self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())
            self.group_combo.setCurrentText("过程")
            self.log_x.setChecked(False)
            self.log_y.setChecked(True)
            self.reset_curves()
            self.preview_note.setText(f"模拟 · {min(100, len(self.frame))} / {len(self.frame)} 行")
            self.message("已加载VO2热滞回线数据！", state="success")

    def open_waterfall_sample(self):
        if self.is_running():
            self.message("请等待当前任务完成。")
            return
        self._skip_reuse_once = True
        self.load_file(str(app_root() / "samples" / "变温拉曼光谱_3D瀑布_模拟.csv"))
        if self.frame is not None:
            self._sample_demo = True
            self.x_combo.blockSignals(True)
            self.y_combo.blockSignals(True)
            self.x_combo.setCurrentText("波数 (cm⁻¹)")
            self.y_combo.setCurrentText("强度 (a.u.)")
            self.x_combo.blockSignals(False)
            self.y_combo.blockSignals(False)
            self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())
            self.group_combo.setCurrentText("温度 (K)")
            self.log_x.setChecked(False)
            self.log_y.setChecked(False)
            self.reset_curves()
            for key, checkbox in self.chart_types.items():
                checkbox.setChecked(key == "waterfall3d" and checkbox.isEnabled())
            self.preview_note.setText(f"模拟 · {min(100, len(self.frame))} / {len(self.frame)} 行")
            self.message("已加载变温拉曼光谱3D瀑布示例数据！", state="success")

    def load_file(self, path):
        if self.is_running():
            return
        self.run_button.setEnabled(False)
        self._sample_demo = False
        self.frame = None
        self.sheet_combo.blockSignals(True)
        self.sheet_combo.clear()
        self.sheet_combo.setVisible(False)
        try:
            if Path(path).suffix.lower() == ".xlsx":
                self.sheet_combo.addItems(sheets(path))
                self.sheet_combo.setVisible(True)
            self.source = str(Path(path).resolve())
            self.path_edit.setText(self.source)
            self._load_frame()
        except Exception as error:
            self.message(str(error), state="error")
        finally:
            self.sheet_combo.blockSignals(False)

    def reload_sheet(self, value):
        if not self.is_running() and self.source and value:
            self.run_button.setEnabled(False)
            try:
                self._load_frame()
            except Exception as error:
                self.frame = None
                self.message(str(error), state="error")

    def _load_frame(self):
        sheet = self.sheet_combo.currentText() if self.sheet_combo.isVisible() else 0
        self.frame, details = load_table(self.source, sheet)
        self.result = None
        self.chart_list.clear()
        self.chart_image.clear_image("完成绘图后显示结果")
        self.fit_panel.setVisible(False)
        self.fit_summary_edit.clear()
        self.gallery_note.setText("")
        self.copy_button.setEnabled(False)
        self.save_one_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.large_button.setEnabled(False)

        source_path = Path(self.source)
        self.file_name_label.setText(source_path.name)
        self.file_name_label.setToolTip(self.source)
        self.reload_file_btn.setVisible(True)
        self.reload_file_btn.setEnabled(True)
        self.stats[0].setText(f"{details['rows']:,}")
        self.stats[1].setText(str(details["columns"]))
        self.stats[2].setText(str(details["missing"]))
        self.stats[3].setText("—")
        self.telemetry_card.setVisible(True)

        self.field_filter.clear()
        self.columns.clear()
        self.columns.blockSignals(True)
        self.target_combo.clear()
        self.target_combo.addItem("自动探索", "")
        for index, column in enumerate(self.frame.columns):
            item = QListWidgetItem(column)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if index < 30 else Qt.Unchecked)
            self.columns.addItem(item)
            self.target_combo.addItem(column, column)
        self.columns.blockSignals(False)
        self._update_field_counter()

        self.x_combo.blockSignals(True)
        self.y_combo.blockSignals(True)
        self.x_combo.clear()
        self.y_combo.clear()
        self.group_combo.clear()
        self.group_combo.addItem("无分组", "")
        numeric = list(self.frame.select_dtypes(include="number").columns)
        for column in self.frame.columns:
            self.x_combo.addItem(column, column)
            self.group_combo.addItem(column, column)
        for column in numeric:
            self.y_combo.addItem(column, column)
        if numeric:
            self.x_combo.setCurrentText(numeric[0])
            self.y_combo.setCurrentText(numeric[1] if len(numeric) > 1 else numeric[0])
        self.x_combo.blockSignals(False)
        self.y_combo.blockSignals(False)
        self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())

        self.log_x.setChecked(False)
        self.log_y.setChecked(False)
        self.reset_curves()
        for checkbox in self.chart_types.values():
            checkbox.setChecked(False)
        self.update_chart_availability()
        default_type = "line" if self.chart_types["line"].isEnabled() else "distribution"
        if self.chart_types[default_type].isEnabled():
            self.chart_types[default_type].setChecked(True)

        skip_reuse = self._skip_reuse_once
        self._skip_reuse_once = False
        if not skip_reuse:
            self._apply_last_plot_config()

        view = self.frame.head(100)
        self.table.setRowCount(len(view))
        self.table.setColumnCount(len(view.columns))
        self.table.setHorizontalHeaderLabels(list(view.columns))
        for row_index, values in enumerate(view.itertuples(index=False, name=None)):
            for column_index, value in enumerate(values):
                text = str(value)
                cell = QTableWidgetItem("—" if text in ("nan", "NaT", "None") else text)
                cell.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_index, column_index, cell)
        self.preview_note.setText(f"{len(view)} / {len(self.frame):,} 行")
        self.run_button.setEnabled(True)
        self.main_stack.setCurrentIndex(1)
        self.tabs.setCurrentIndex(0)
        self._sync_nav_state(0)
        self.cmd_stack.setCurrentIndex(0)
        self._fit_data_table()
        QTimer.singleShot(0, self._fit_data_table)
        self.message(f"已导入 {source_path.name}（{len(self.frame):,} 行 × {len(self.frame.columns)} 列）")

    def toggle_columns(self):
        checked = any(self.columns.item(i).checkState() != Qt.Checked for i in range(self.columns.count()))
        self.columns.blockSignals(True)
        for i in range(self.columns.count()):
            self.columns.item(i).setCheckState(Qt.Checked if checked and i < 30 else Qt.Unchecked)
        self.columns.blockSignals(False)
        self.update_chart_availability()

    def selected_chart_types(self):
        return [key for key, box in self.chart_types.items() if box.isChecked() and box.isEnabled()]

    def update_chart_availability(self, *args):
        if self.frame is None:
            return
        self._update_field_counter()
        selected = [
            self.columns.item(i).text()
            for i in range(self.columns.count())
            if self.columns.item(i).checkState() == Qt.Checked
        ]
        valid = availability(self.frame.loc[:, selected])
        for key, checkbox in self.chart_types.items():
            checkbox.setEnabled(valid[key])
            if not valid[key]:
                checkbox.setChecked(False)
            checkbox.setToolTip(CHART_TYPES[key] if valid[key] else "所选字段不满足要求")
        self.sync_axis_controls()

    def sync_axis_controls(self, *args):
        kinds = set(self.selected_chart_types())
        xy = bool(kinds & XY_TYPES)
        has_stat = bool(kinds - XY_TYPES)
        self.axis_controls.setVisible(xy)
        ready = self.frame is not None and not self.is_running()
        self.curve_button.setEnabled(ready)
        self.style_button.setEnabled(ready)
        self.export_cfg_button.setEnabled(ready)
        self.reset_curves_button.setVisible(xy)
        self.curve_summary.setVisible(xy)
        if has_stat and not self._stats_expanded:
            self.stats_toggle_btn.setChecked(True)
        self._update_curve_summary()

    def reset_curves(self, *args):
        self.curve_series = None
        self.log_y_right = False
        self.curve_labels = {}
        self.curve_limits = {}
        self.plot_style["chart_title"] = ""
        self.plot_style["panel_tag"] = ""
        self._update_curve_summary()

    def edit_curves(self, initial_tab: int = 0):
        if self.frame is None or self.is_running():
            return
        selected = [
            self.columns.item(i).text()
            for i in range(self.columns.count())
            if self.columns.item(i).checkState() == Qt.Checked
        ]
        style_opts = self._current_style_options()
        request = {
            "x": self.x_combo.currentData(),
            "y": self.y_combo.currentData(),
            "series": self.curve_series,
            "group": self.group_combo.currentData(),
            "log_x": self.log_x.isChecked(),
            "log_y": self.log_y.isChecked(),
            "log_y_right": self.log_y_right,
            "axis_labels": self.curve_labels,
            "axis_limits": self.curve_limits,
            "xy_enabled": bool(set(self.selected_chart_types()) & XY_TYPES),
            **style_opts,
        }
        dialog = CurveDialog(self.frame.loc[:, selected], request, self)
        if initial_tab in (1, 2):
            dialog.tabs.setCurrentIndex(initial_tab)
        elif not dialog.xy_enabled:
            dialog.tabs.setCurrentIndex(1)
        if dialog.exec() == QDialog.Accepted:
            plans = dialog.result_series
            if dialog.xy_enabled and plans:
                self.x_combo.blockSignals(True)
                self.y_combo.blockSignals(True)
                self.x_combo.setCurrentText(plans[0]["x"])
                self.y_combo.setCurrentText(plans[0]["y"])
                self.x_combo.blockSignals(False)
                self.y_combo.blockSignals(False)
                self._last_xy = (self.x_combo.currentText(), self.y_combo.currentText())
                self.curve_series = plans
                self.log_x.setChecked(dialog.log_x.isChecked())
                self.log_y.setChecked(dialog.log_left.isChecked())
                self.log_y_right = dialog.log_right.isChecked()
                self.curve_labels = {
                    key: field.text().strip()
                    for key, field in dialog.axis_labels.items()
                    if field.text().strip()
                }
                self.curve_limits = dialog.result_axis_limits
            options = dialog.result_style
            self.plot_style = dict(options)
            self.major_grid.setChecked(options["major_grid"])
            self.minor_grid.setChecked(options["minor_grid"])
            self.plot_fonts = {key: options[key] for key in ("chinese_font", "english_font")}
            if self.plot_style.get("reuse_last_plot_settings", True):
                self._last_plot_config = self._capture_current_plot_config()
            self._save_preferences()
            self._update_curve_summary()

    def set_busy_controls(self, busy):
        for widget in (
            self.columns,
            self.left_config_panel,
            self.axis_controls,
            self.target_combo,
            self.row_limit,
            self.major_grid,
            self.minor_grid,
            self.curve_button,
            self.style_button,
            self.export_cfg_button,
            self.reset_curves_button,
            self.stats_toggle_btn,
            self.reload_file_btn,
        ):
            widget.setEnabled(not busy)
        if not busy:
            self._update_curve_summary()

    def generate(self):
        if self.frame is None or self.is_running():
            return
        selected = [
            self.columns.item(i).text()
            for i in range(self.columns.count())
            if self.columns.item(i).checkState() == Qt.Checked
        ]
        target = self.target_combo.currentData()
        if not selected:
            self.message("请至少选择一个分析字段。", state="error")
            return
        kinds = self.selected_chart_types()
        if not kinds:
            self.message("请至少勾选一种图表类型。", state="error")
            return
        x, y, group = self.x_combo.currentData(), self.y_combo.currentData(), self.group_combo.currentData()
        if set(kinds) & XY_TYPES:
            try:
                plans = series_plan(self.frame.loc[:, selected], {"x": x, "y": y, "group": group, "series": self.curve_series})
                import pandas as pd
                is_date_x = pd.api.types.is_datetime64_any_dtype(self.frame[plans[0]["x"]])
                if self.log_x.isChecked() and is_date_x:
                    raise ValueError("日期横坐标不能启用 X 轴对数坐标。")
                normalize_axis_limits(
                    {"axis_limits": self.curve_limits},
                    log_x=self.log_x.isChecked(),
                    log_y=self.log_y.isChecked(),
                    log_y_right=self.log_y_right,
                    is_date_x=is_date_x,
                )
            except Exception as error:
                self.message(str(error), state="error")
                return
        if target and target not in selected:
            self.message("请勾选目标列，或将目标列改为自动探索。", state="error")
            return
        self.job_dir = data_root() / "jobs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6])
        self.job_dir.mkdir(parents=True)
        sheet = self.sheet_combo.currentText() if self.source.lower().endswith(".xlsx") else 0
        style_opts = self._current_style_options()
        if style_opts.get("reuse_last_plot_settings", True):
            self._last_plot_config = self._capture_current_plot_config()
            self._save_preferences()
        request = {
            "source": self.source,
            "sheet": sheet,
            "columns": selected,
            "target": target,
            "max_rows": self.row_limit.value(),
            "chart_types": kinds,
            "x": x,
            "y": y,
            "group": group,
            "log_x": self.log_x.isChecked(),
            "log_y": self.log_y.isChecked(),
            "series": self.curve_series,
            "log_y_right": self.log_y_right,
            "axis_labels": self.curve_labels,
            "axis_limits": self.curve_limits,
            **style_opts,
        }
        request_file = self.job_dir / "request.json"
        request_file.write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding="utf-8")
        self.result = None
        self.chart_list.clear()
        self.chart_image.clear_image("正在生成图表…")
        self.fit_panel.setVisible(False)
        self.copy_button.setEnabled(False)
        self.save_one_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.large_button.setEnabled(False)
        self.stats[3].setText("…")
        self.run_button.setEnabled(False)
        self.run_button.setText("绘图中…")
        self.set_busy_controls(True)
        self.sheet_combo.setEnabled(False)
        self.open_output_button.setEnabled(True)
        self.progress.setRange(0, 0)
        self.progress.setVisible(True)
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(self.job_dir))
        self.process.setStandardOutputFile(str(self.job_dir / "launcher.log"))
        self.process.setStandardErrorFile(str(self.job_dir / "launcher-error.log"))
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        arguments = ["--worker", str(request_file)]
        if not getattr(sys, "frozen", False):
            arguments.insert(0, str(source_root() / "app.py"))
        self.process.start(sys.executable, arguments)
        self.timer.start()
        self._last_status = ""
        self.message("正在绘图…", state="running")

    def process_error(self, error):
        if error == QProcess.FailedToStart:
            self.finished(-1, None)

    def poll_status(self):
        if not self.job_dir:
            return
        try:
            status = json.loads((self.job_dir / "status.json").read_text(encoding="utf-8"))
            text = status["message"]
            state = "error" if status.get("state") == "error" else "running"
            if state == "error":
                text = "当前任务出错！"
            if text != self._last_status:
                self._last_status = text
                self.message(text, state=state)
        except (OSError, ValueError, KeyError):
            pass

    def _chart_display_title(self, raw_title: str) -> str:
        names = {
            "Bar Plots": "分类对比图",
            "Dist Plots Cats": "分类分布图",
            "Dist Plots Numeric": "数值分布图",
            "Heat Maps": "相关性热力图",
            "Pair Scatter Plots": "两两散点图",
            "Date Time Plots": "时间序列图",
            "Time Series Plots": "时间序列图",
        }
        title = raw_title.strip()
        if title.startswith("Violin Plots"):
            title = "小提琴分布图 " + title.removeprefix("Violin Plots").strip()
        return names.get(title, title)

    def _update_fit_panel(self) -> None:
        if not self.result:
            self.fit_panel.setVisible(False)
            return
        entry = self.selected_chart_entry()
        current_type = entry.get("type") if entry else None
        all_fits = self.result.get("fits") or []
        fits = [f for f in all_fits if f.get("chart_type") == current_type] if current_type else all_fits
        if not fits and current_type in XY_TYPES:
            fits = all_fits
        lines = []
        seen = set()
        for item in fits:
            text = _format_fit_line(item)
            if text not in seen:
                seen.add(text)
                lines.append(text)
        if lines:
            self.fit_summary_edit.setPlainText("\n".join(lines))
            self.fit_panel.setVisible(True)
            total_h = max(420, self.right_gallery_splitter.height())
            panel_h = min(132, max(82, 42 + len(lines) * 20))
            self.right_gallery_splitter.setSizes([total_h - panel_h, panel_h])
        else:
            self.fit_summary_edit.clear()
            self.fit_panel.setVisible(False)
        QTimer.singleShot(0, self.chart_image.refresh_scale)

    def _copy_fit_summary(self) -> None:
        text = self.fit_summary_edit.toPlainText().strip()
        if text:
            QApplication.clipboard().setText(text)
            self.message("已复制拟合参数。", state="success")

    def finished(self, code, status):
        self.timer.stop()
        if self._closing:
            return
        self.progress.setRange(0, 1)
        self.progress.setValue(1 if code == 0 else 0)
        self.progress.setVisible(False)
        self.run_button.setText("开始绘图")
        self.run_button.setEnabled(self.frame is not None)
        self.set_busy_controls(False)
        self.sheet_combo.setEnabled(True)
        try:
            self.result = json.loads((self.job_dir / "result.json").read_text(encoding="utf-8"))
            if self.result.get("state") != "success" or code != 0:
                raise ValueError(self.result.get("message", f"绘图进程异常退出（{code}）"))
            for chart in self.result["charts"]:
                self.chart_list.addItem(self._chart_display_title(chart["title"]))
            chart_count = len(self.result["charts"])
            self.stats[3].setText(str(chart_count))
            self.copy_button.setEnabled(True)
            self.save_one_button.setEnabled(True)
            self.export_button.setEnabled(True)
            self.large_button.setEnabled(True)
            self.main_stack.setCurrentIndex(1)
            self.tabs.setCurrentIndex(1)
            self.chart_list.setCurrentRow(0)
            info = self.result["input"]
            self.gallery_note.setText(f"{chart_count} 张图 · {info['analyzed_rows']:,} 行")
            self._update_fit_panel()
            for note in self.result["notes"]:
                self.log.appendPlainText(note)
            self.message(f"已生成 {chart_count} 张图 · {self.result['seconds']} s", state="success")
            self._complete_smoke(True)
        except Exception as error:
            self.result = None
            self.stats[3].setText("—")
            self.progress.setValue(0)
            self.fit_panel.setVisible(False)
            self.copy_button.setEnabled(False)
            self.save_one_button.setEnabled(False)
            self.export_button.setEnabled(False)
            self.large_button.setEnabled(False)
            self.chart_image.clear_image("当前任务出错！")
            self.message("当前任务出错！", state="error")
            self.log.appendPlainText(f"错误详情：{error}")
            self._complete_smoke(False)

    def selected_chart_entry(self, row: int | None = None):
        if row is None:
            row = self.chart_list.currentRow()
        if self.result and 0 <= row < len(self.result.get("charts", [])):
            return self.result["charts"][row]
        return None

    def selected_chart(self):
        entry = self.selected_chart_entry()
        if entry:
            return self.job_dir / entry["png"]
        return None

    def show_chart(self, row):
        path = self.selected_chart()
        if path:
            self._update_fit_panel()
            self.chart_image.set_image_file(path, "图表加载失败")
            QTimer.singleShot(0, self.chart_image.refresh_scale)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "table") and self.table.columnCount() > 0:
            QTimer.singleShot(30, self._fit_data_table)
        if hasattr(self, "chart_image") and self.chart_image.has_image():
            QTimer.singleShot(40, self.chart_image.refresh_scale)

    def copy_current_chart(self):
        pixmap = self.chart_image.source_pixmap()
        if pixmap is None or pixmap.isNull():
            path = self.selected_chart()
            if path and path.is_file():
                pixmap = QPixmap(str(path))
        if pixmap and not pixmap.isNull():
            QApplication.clipboard().setPixmap(pixmap)
            self.message("已复制高清图片。", state="success")

    def save_current_chart(self, row: int | None = None):
        entry = self.selected_chart_entry(row)
        if not entry:
            return
        available_files: dict[str, Path] = {}
        raw_formats = entry.get("formats") or {}
        if raw_formats:
            for fmt, rel in raw_formats.items():
                p = self.job_dir / rel
                if p.is_file():
                    available_files[fmt] = p
        else:
            for fmt in ("png", "svg"):
                if entry.get(fmt):
                    p = self.job_dir / entry[fmt]
                    if p.is_file():
                        available_files[fmt] = p
        if not available_files:
            return
        order = [f for f in ("png", "svg", "pdf", "tiff", "eps", "jpg") if f in available_files]
        filters = []
        filter_to_fmt = {}
        for fmt in order:
            ext = f"*.{fmt}"
            label = f"{EXPORT_FORMAT_LABELS.get(fmt, fmt.upper())} ({ext})"
            filters.append(label)
            filter_to_fmt[label] = fmt
        default_src = available_files[order[0]]
        destination, chosen_filter = QFileDialog.getSaveFileName(
            self, "另存图表", str(Path(self._dialog_dir(self._last_export_dir)) / default_src.name), ";;".join(filters)
        )
        if not destination:
            return
        try:
            dest_path = Path(destination)
            self._last_export_dir = str(dest_path.resolve().parent)
            self._save_preferences()
            suffix_fmt = dest_path.suffix.lstrip(".").lower()
            if suffix_fmt == "jpeg":
                suffix_fmt = "jpg"
            if suffix_fmt == "tif":
                suffix_fmt = "tiff"
            fmt = suffix_fmt if suffix_fmt in available_files else filter_to_fmt.get(chosen_filter, order[0])
            expected_suffix = f".{fmt}"
            if dest_path.suffix.lower() != expected_suffix:
                dest_path = dest_path.with_suffix(expected_suffix)
            shutil.copy2(available_files[fmt], dest_path)
            self.message(f"已保存至 {dest_path.name}", state="success")
        except Exception as error:
            self.message(f"保存失败：{error}", state="error")

    def show_large(self):
        if not self.result or not self.result.get("charts"):
            return
        entries = [
            {
                "title": self._chart_display_title(c["title"]),
                "png": str(self.job_dir / c["png"]),
                "svg": str(self.job_dir / c["svg"]) if c.get("svg") else None,
            }
            for c in self.result["charts"]
        ]
        index = max(0, self.chart_list.currentRow())
        dialog = ImageViewerDialog(entries, index=index, save_callback=self.save_current_chart, parent=self)
        dialog.setGeometry(fitted_window_rect(self.screen().availableGeometry()))
        dialog.exec()

    def export_all(self):
        if not self.result or self.result.get("state") != "success":
            return
        destination = QFileDialog.getExistingDirectory(self, "选择导出位置", self._dialog_dir(self._last_export_dir))
        if not destination:
            return
        try:
            self._last_export_dir = str(Path(destination).resolve())
            self._save_preferences()
            target = Path(destination) / ("LucidGraph-" + self.job_dir.name)
            target.mkdir(exist_ok=False)
            for index, chart in enumerate(self.result["charts"], 1):
                formats_map = chart.get("formats") or {}
                export_keys = chart.get("selected_formats") or list(formats_map.keys()) or ["png", "svg"]
                for key in export_keys:
                    rel = formats_map.get(key) or chart.get(key)
                    if rel:
                        source = self.job_dir / rel
                        if source.is_file():
                            shutil.copy2(source, target / f"{index:02d}-{source.name}")
            shutil.copy2(self.job_dir / "result.json", target / "分析记录.json")
            self.message(f"已导出至 {target.name}", state="success")
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
        except Exception as error:
            self.message(f"导出失败：{error}", state="error")

    def open_job(self):
        if self.job_dir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.job_dir)))

    def _set_drop_highlight(self, active: bool) -> None:
        if hasattr(self, "empty_page"):
            self.empty_page.setProperty("dragActive", active)
            self.empty_page.style().unpolish(self.empty_page)
            self.empty_page.style().polish(self.empty_page)

    def dragEnterEvent(self, event):
        if not self.is_running() and event.mimeData().hasUrls():
            self._set_drop_highlight(True)
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._set_drop_highlight(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._set_drop_highlight(False)
        urls = event.mimeData().urls()
        if urls:
            self.load_file(urls[0].toLocalFile())

    def closeEvent(self, event):
        self._closing = True
        self.info_button.popup.hide()
        self.timer.stop()
        if self.is_running():
            self.process.kill()
            self.process.waitForFinished(3000)
        event.accept()

    def _complete_smoke(self, success):
        if self.smoke_destination:
            destination = Path(self.smoke_destination)
            destination.parent.mkdir(parents=True, exist_ok=True)

            def capture():
                self.grab().save(str(destination))
                report = {
                    "success": success,
                    "job_dir": str(self.job_dir),
                    "screenshot": str(destination),
                    "frozen": bool(getattr(sys, "frozen", False)),
                    "executable": sys.executable,
                    "window_size": [self.width(), self.height()],
                    "screen_size": [
                        self.screen().availableGeometry().width(),
                        self.screen().availableGeometry().height(),
                    ],
                    "status": self.status_label.text(),
                    "title": self.windowTitle(),
                    "chart_types": self.selected_chart_types(),
                }
                if success:
                    current_tab = self.tabs.currentIndex()
                    self.tabs.setCurrentIndex(0)
                    QApplication.processEvents()
                    data_preview = destination.with_name(destination.stem + "-data.png")
                    self.grab().save(str(data_preview))
                    self.info_button.show_info()
                    QApplication.processEvents()
                    about_preview = destination.with_name(destination.stem + "-about.png")
                    self.info_button.popup.grab().save(str(about_preview))
                    self.info_button.popup.hide()
                    settings = CurveDialog(
                        self.frame,
                        {
                            "x": self.x_combo.currentData(),
                            "y": self.y_combo.currentData(),
                            "group": self.group_combo.currentData(),
                            "series": self.curve_series,
                            "axis_labels": self.curve_labels,
                            "axis_limits": self.curve_limits,
                            "log_x": self.log_x.isChecked(),
                            "log_y": self.log_y.isChecked(),
                            "log_y_right": self.log_y_right,
                            **self._current_style_options(),
                        },
                        self,
                    )
                    settings.show()
                    QApplication.processEvents()
                    settings_preview = destination.with_name(destination.stem + "-settings.png")
                    settings.grab().save(str(settings_preview))
                    settings.tabs.setCurrentIndex(1)
                    QApplication.processEvents()
                    style_preview = destination.with_name(destination.stem + "-style.png")
                    settings.grab().save(str(style_preview))
                    settings.close()
                    settings.deleteLater()
                    self.tabs.setCurrentIndex(current_tab)
                    report.update(
                        data_preview=str(data_preview),
                        about_preview=str(about_preview),
                        settings_preview=str(settings_preview),
                        style_preview=str(style_preview),
                    )
                destination.with_suffix(".json").write_text(
                    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                QApplication.instance().exit(0 if success else 1)

            QTimer.singleShot(900, capture)


def _apply_ui_font(app: QApplication) -> None:
    font_path = resource_root() / "assets" / "NotoSansCJKsc-Regular.otf"
    fallback = None
    if font_path.exists():
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            fallback = families[0]
    available = set(QFontDatabase.families())
    chosen = next(
        (name for name in ("Microsoft YaHei UI", "Segoe UI Variable Text", "Segoe UI", fallback) if name and name in available),
        fallback,
    )
    if chosen:
        font = QFont(chosen, 10)
        font.setStyleStrategy(QFont.PreferAntialias)
        app.setFont(font)


def launch(args):
    app = QApplication(sys.argv[:1])
    _apply_ui_font(app)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    try:
        data_root()
    except OSError:
        QMessageBox.critical(None, "目录不可写", "请将程序解压到当前账户可写的文件夹后运行。")
        return 1
    window = MainWindow()
    window.show()
    if args.ui_smoke:
        window.smoke_destination = args.ui_smoke

        def smoke():
            if args.sample:
                window.load_file(args.sample)
            else:
                window.open_sample()
            if window.frame is None:
                window._complete_smoke(False)
            else:
                window.generate()

        QTimer.singleShot(500, smoke)
        QTimer.singleShot(180000, lambda: app.exit(3))
    return app.exec()
