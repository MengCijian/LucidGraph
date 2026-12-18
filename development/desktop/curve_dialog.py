"""精简高颜值的曲线、坐标、拟合、样式配色与导出画布设置弹窗。"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .curves import normalize_axis_limits, series_plan
from .data import InputError
from .fitting import FIT_TYPES
from .icons import svg_icon
from .scientific_style import active_colors
from .widgets import AnimatedComboBox as QComboBox
from .style_options import (
    CHINESE_FONTS,
    CMAP_LABELS,
    CURVE_LINESTYLES,
    DPI_CHOICES,
    ENGLISH_FONTS,
    EXPORT_FORMAT_LABELS,
    FONT_SCALE_FACTORS,
    FONT_SCALE_LABELS,
    FRAME_STYLES,
    LAYOUT_MODES,
    LEGEND_LOCATIONS,
    LINE_STYLE_MODES,
    PALETTE_LABELS,
    SIZE_PRESETS,
    STYLE_PRESETS,
    SVG_FONTTYPE_LABELS,
    normalize_style,
)


class _StylePreviewWidget(QFrame):
    """实时科研坐标系预览卡片：同步反映色板、边框、网格、字体、线型、图例、透明背景与画布比例。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("surfaceCard")
        self.setMinimumHeight(260)
        self._opts = normalize_style({})

    def update_preview(self, options: dict) -> None:
        self._opts = normalize_style(options)
        self.update()

    def _draw_checkerboard(self, painter: QPainter, rect: QRectF) -> None:
        tile = 8.0
        c1, c2 = QColor("#f5f5f5"), QColor("#e3e3e3")
        y = rect.top()
        row = 0
        while y < rect.bottom():
            x = rect.left()
            col = row % 2
            h = min(tile, rect.bottom() - y)
            while x < rect.right():
                w = min(tile, rect.right() - x)
                painter.fillRect(QRectF(x, y, w, h), c1 if col % 2 == 0 else c2)
                x += tile
                col += 1
            y += tile
            row += 1

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        opts = self._opts
        scale = FONT_SCALE_FACTORS[opts["font_scale"]]
        palette = active_colors(opts["palette"])
        open_frame = opts["frame_style"] == "open_out"
        transparent = opts["transparent"]
        preset = opts["size_preset"]
        if preset == "custom":
            aspect = max(0.6, min(2.4, opts["width_mm"] / max(1.0, opts["height_mm"])))
        elif preset != "auto":
            _, pw, ph = SIZE_PRESETS[preset]
            aspect = max(0.6, min(2.4, pw / ph))
        else:
            aspect = 90.0 / 70.0

        avail = QRectF(self.rect()).adjusted(14, 14, -14, -14)
        if avail.width() <= 40 or avail.height() <= 40:
            return

        # 按所选物理尺寸宽高比居中绘制纸张预览区
        if avail.width() / avail.height() > aspect:
            paper_h = avail.height()
            paper_w = paper_h * aspect
        else:
            paper_w = avail.width()
            paper_h = paper_w / aspect
        paper = QRectF(
            avail.center().x() - paper_w / 2.0,
            avail.center().y() - paper_h / 2.0,
            paper_w,
            paper_h,
        )

        if transparent:
            self._draw_checkerboard(painter, paper)
        else:
            painter.fillRect(paper, Qt.white)
        painter.setPen(QPen(QColor("#dcd8ce"), 1.0))
        painter.drawRect(paper)

        right_extra = 54.0 if opts["legend_loc"] == "outside_right" else 16.0
        top_extra = 22.0 if opts["chart_title"] else 12.0
        bottom_extra = 54.0 if opts["legend_loc"] == "outside_bottom" else 38.0
        plot = QRectF(
            paper.left() + 48.0,
            paper.top() + top_extra,
            paper.width() - 48.0 - right_extra,
            paper.height() - top_extra - bottom_extra,
        )
        if plot.width() <= 24 or plot.height() <= 24:
            return

        if not transparent:
            painter.fillRect(plot, Qt.white)

        if opts["minor_grid"]:
            painter.setPen(QPen(QColor("#eaeaea"), 0.7, Qt.DotLine))
            for i in range(1, 16):
                if i % 4 == 0:
                    continue
                x = plot.left() + plot.width() * i / 16
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            for j in range(1, 12):
                if j % 3 == 0:
                    continue
                y = plot.top() + plot.height() * j / 12
                painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        if opts["major_grid"]:
            painter.setPen(QPen(QColor("#d6d6d6"), 0.9, Qt.DashLine))
            for i in range(1, 4):
                x = plot.left() + plot.width() * i / 4
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            for j in range(1, 4):
                y = plot.top() + plot.height() * j / 4
                painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        # 曲线 1（主色）
        c1_pts = [
            (0.05, 0.84), (0.20, 0.77), (0.36, 0.62), (0.50, 0.42),
            (0.64, 0.25), (0.80, 0.17), (0.94, 0.13),
        ]
        path1 = QPainterPath()
        for idx, (rx, ry) in enumerate(c1_pts):
            pt = QPointF(plot.left() + plot.width() * rx, plot.top() + plot.height() * ry)
            path1.moveTo(pt) if idx == 0 else path1.lineTo(pt)
        painter.setPen(QPen(QColor(palette[0]), 1.8 * scale))
        painter.drawPath(path1)

        # 曲线 2（次色，反映线型策略：实线 / 虚线）
        c2_pts = [
            (0.05, 0.90), (0.22, 0.85), (0.40, 0.76), (0.56, 0.56),
            (0.72, 0.35), (0.85, 0.24), (0.94, 0.18),
        ]
        path2 = QPainterPath()
        for idx, (rx, ry) in enumerate(c2_pts):
            pt = QPointF(plot.left() + plot.width() * rx, plot.top() + plot.height() * ry)
            path2.moveTo(pt) if idx == 0 else path2.lineTo(pt)
        line2_style = Qt.SolidLine if opts["line_style_mode"] == "solid" else Qt.DashLine
        painter.setPen(QPen(QColor(palette[1 % len(palette)]), 1.6 * scale, line2_style))
        painter.drawPath(path2)

        # 边框与刻度
        painter.setPen(QPen(QColor("#141414"), 1.05))
        if open_frame:
            painter.drawLine(plot.bottomLeft(), plot.bottomRight())
            painter.drawLine(plot.bottomLeft(), plot.topLeft())
        else:
            painter.drawRect(plot)

        tick_len = 4.5
        for i in range(1, 4):
            x = plot.left() + plot.width() * i / 4
            if open_frame:
                painter.drawLine(QPointF(x, plot.bottom()), QPointF(x, plot.bottom() + tick_len))
            else:
                painter.drawLine(QPointF(x, plot.bottom()), QPointF(x, plot.bottom() - tick_len))
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.top() + tick_len))
        for j in range(1, 4):
            y = plot.top() + plot.height() * j / 4
            if open_frame:
                painter.drawLine(QPointF(plot.left(), y), QPointF(plot.left() - tick_len, y))
            else:
                painter.drawLine(QPointF(plot.left(), y), QPointF(plot.left() + tick_len, y))
                painter.drawLine(QPointF(plot.right(), y), QPointF(plot.right() - tick_len, y))

        en_family = opts["english_font"]
        cn_family = opts["chinese_font"]
        tick_pt = max(6, round(7.5 * scale))
        label_pt = max(7, round(8.5 * scale))

        painter.setFont(QFont(en_family, tick_pt))
        painter.setPen(QColor("#333333"))
        tick_y_off = 6.0 if open_frame else 3.0
        for idx, label in enumerate(("20", "40", "60", "80", "100")):
            x = plot.left() + plot.width() * idx / 4
            painter.drawText(QRectF(x - 16, plot.bottom() + tick_y_off, 32, 13), Qt.AlignCenter, label)
        tick_x_off = 36.0 if open_frame else 32.0
        for idx, label in enumerate(("10⁴", "10³", "10²", "10¹")):
            y = plot.top() + plot.height() * idx / 3
            painter.drawText(QRectF(plot.left() - tick_x_off, y - 6, 26, 12), Qt.AlignRight | Qt.AlignVCenter, label)

        painter.setFont(QFont(cn_family, label_pt))
        painter.setPen(QColor("#141414"))
        if opts["chart_title"]:
            painter.drawText(QRectF(plot.left(), paper.top() + 3, plot.width(), 16), Qt.AlignCenter, opts["chart_title"])
        if opts["panel_tag"]:
            tag_font = QFont(en_family, label_pt + 1)
            tag_font.setBold(True)
            painter.setFont(tag_font)
            painter.drawText(QRectF(paper.left() + 6, paper.top() + 3, 28, 16), Qt.AlignLeft | Qt.AlignVCenter, opts["panel_tag"])
            painter.setFont(QFont(cn_family, label_pt))

        painter.drawText(
            QRectF(plot.left(), plot.bottom() + tick_y_off + 13, plot.width(), 16),
            Qt.AlignCenter,
            "温度 Temperature (°C)",
        )
        painter.save()
        painter.translate(plot.left() - (tick_x_off + 8), plot.center().y())
        painter.rotate(-90)
        painter.drawText(QRectF(-55, -9, 110, 18), Qt.AlignCenter, "电阻 R (Ω)")
        painter.restore()

        # 简易图例示意
        if opts["legend_loc"] != "none":
            leg_w, leg_h = 44.0, 26.0
            loc = opts["legend_loc"]
            if loc in ("upper left",):
                lx, ly = plot.left() + 6, plot.top() + 6
            elif loc in ("lower right",):
                lx, ly = plot.right() - leg_w - 6, plot.bottom() - leg_h - 6
            elif loc in ("lower left",):
                lx, ly = plot.left() + 6, plot.bottom() - leg_h - 6
            elif loc == "outside_right":
                lx, ly = plot.right() + 6, plot.top() + 6
            elif loc == "outside_bottom":
                lx, ly = plot.center().x() - leg_w / 2.0, paper.bottom() - leg_h - 2
            else:
                lx, ly = plot.right() - leg_w - 6, plot.top() + 6
            leg_rect = QRectF(lx, ly, leg_w, leg_h)
            if opts["legend_frame"]:
                painter.fillRect(leg_rect, QColor(255, 255, 255, 210))
                painter.setPen(QPen(QColor("#cccccc"), 0.8))
                painter.drawRect(leg_rect)
            painter.setFont(QFont(cn_family, max(6, round(6.5 * scale))))
            for idx, (lbl, col, st) in enumerate((
                ("升温", palette[0], Qt.SolidLine),
                ("降温", palette[1 % len(palette)], line2_style),
            )):
                yy = ly + 7 + idx * 11
                painter.setPen(QPen(QColor(col), 1.5, st))
                painter.drawLine(QPointF(lx + 4, yy), QPointF(lx + 15, yy))
                painter.setPen(QColor("#2b3330"))
                painter.drawText(QRectF(lx + 20, yy - 6, 30, 12), Qt.AlignLeft | Qt.AlignVCenter, lbl)

        painter.end()


class _ColorCellButton(QPushButton):
    """表格中的单曲线颜色选择按钮（空值表示自动跟随色板）。"""

    def __init__(self, hex_color: str = "", parent=None):
        super().__init__(parent)
        self._color = ""
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda _pos: self.set_color(""))
        self.clicked.connect(self._pick_color)
        self.set_color(hex_color)

    def color(self) -> str:
        return self._color

    def set_color(self, hex_color: str) -> None:
        self._color = (hex_color or "").strip()
        if self._color:
            self.setText("")
            self.setToolTip(f"{self._color}（左键修改，右键恢复自动）")
            self.setStyleSheet(
                f"QPushButton {{ background: {self._color}; border: 1px solid #b7b2a4; border-radius: 5px; margin: 5px 5px; min-height: 22px; }}"
            )
        else:
            self.setText("自动")
            self.setToolTip("自动跟随色板（点击自定义颜色）")
            self.setStyleSheet(
                "QPushButton { background: #ffffff; color: #6b7570; border: 1px solid #e4e1d8; border-radius: 5px; margin: 5px 5px; padding: 2px 4px; min-height: 22px; font-size: 12px; }"
            )

    def _pick_color(self) -> None:
        initial = QColor(self._color) if self._color else QColor("#1b56b3")
        chosen = QColorDialog.getColor(initial, self, "选择曲线颜色")
        if chosen.isValid():
            self.set_color(chosen.name())


class CurveDialog(QDialog):
    def __init__(self, frame, request, parent=None):
        super().__init__(parent)
        self.frame, self.request = frame, request
        self.result_series = None
        self.result_style = None
        self.result_axis_limits = {}
        self.xy_enabled = request.get("xy_enabled", True)
        self.setWindowTitle("设置")
        self.resize(980, 620)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 14, 18, 14)
        body_layout.setSpacing(10)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("dialogTabs")
        body_layout.addWidget(self.tabs, 1)

        style_options = normalize_style(request)

        # ── Tab 0: 曲线、坐标与拟合 ─────────────────────────────────────────
        curves = QWidget()
        layout = QVBoxLayout(curves)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # 保持 0..4 列索引与逻辑及测试严格一致；5=误差列, 6=线型, 7=颜色, 8=操作
        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "X 字段", "Y 字段", "图例名称", "纵轴", "拟合", "误差列", "线型", "颜色", "操作"
        ])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for col, width in ((3, 72), (4, 102), (5, 96), (6, 76), (7, 56), (8, 86)):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            self.table.setColumnWidth(col, width)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        add = QPushButton("添加曲线")
        add.setIcon(svg_icon("plus", "#0e7c70", 14))
        remove = QPushButton("删除所选")
        remove.setIcon(svg_icon("trash", "#7c8681", 14))
        add.clicked.connect(lambda: self.add_curve())
        remove.clicked.connect(self.remove_selected)
        action_row.addWidget(add)
        action_row.addWidget(remove)
        action_row.addStretch()
        self.log_x = QCheckBox("X 轴对数")
        self.log_x.setChecked(bool(request.get("log_x")))
        action_row.addWidget(self.log_x)
        self.log_left = QCheckBox("左纵轴对数")
        self.log_left.setChecked(bool(request.get("log_y")))
        action_row.addWidget(self.log_left)
        self.log_right = QCheckBox("右纵轴对数")
        self.log_right.setChecked(bool(request.get("log_y_right")))
        action_row.addWidget(self.log_right)
        layout.addLayout(action_row)

        axis_card = QFrame(objectName="panelBox")
        axis_layout = QVBoxLayout(axis_card)
        axis_layout.setContentsMargins(14, 10, 14, 12)
        axis_layout.setSpacing(8)
        axis_layout.addWidget(QLabel("坐标轴标题、范围与图表标题（留空自动）", objectName="eyebrow"))
        labels = QGridLayout()
        labels.setHorizontalSpacing(12)
        labels.setVerticalSpacing(6)
        self.axis_labels = {}
        self.axis_limit_inputs = {}
        existing_limits = request.get("axis_limits") or {}
        for index, (key, title) in enumerate((("x", "X 轴"), ("left", "左 Y 轴"), ("right", "右 Y 轴"))):
            field = QLineEdit(request.get("axis_labels", {}).get(key, ""))
            field.setPlaceholderText("默认使用字段名")
            self.axis_labels[key] = field
            labels.addWidget(QLabel(title, objectName="muted"), 0, index)
            labels.addWidget(field, 1, index)

            pair = existing_limits.get(key) or {}
            range_row = QHBoxLayout()
            range_row.setContentsMargins(0, 0, 0, 0)
            range_row.setSpacing(5)
            min_edit = QLineEdit("" if pair.get("min") is None else f"{pair['min']:g}")
            min_edit.setPlaceholderText("最小")
            max_edit = QLineEdit("" if pair.get("max") is None else f"{pair['max']:g}")
            max_edit.setPlaceholderText("最大")
            dash = QLabel("–", objectName="muted")
            dash.setAlignment(Qt.AlignCenter)
            range_row.addWidget(min_edit, 1)
            range_row.addWidget(dash)
            range_row.addWidget(max_edit, 1)
            self.axis_limit_inputs[key] = (min_edit, max_edit)
            labels.addLayout(range_row, 2, index)

        # 图标题 + 子图编号
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_row.addWidget(QLabel("图标题", objectName="muted"))
        self.chart_title_edit = QLineEdit(style_options["chart_title"])
        self.chart_title_edit.setPlaceholderText("留空不显示标题")
        title_row.addWidget(self.chart_title_edit, 2)
        title_row.addWidget(QLabel("子图角标", objectName="muted"))
        self.panel_tag_edit = QLineEdit(style_options["panel_tag"])
        self.panel_tag_edit.setPlaceholderText("如 (a)")
        self.panel_tag_edit.setMaximumWidth(110)
        title_row.addWidget(self.panel_tag_edit)

        axis_layout.addLayout(labels)
        axis_layout.addLayout(title_row)
        layout.addWidget(axis_card)

        self.tabs.addTab(curves, "曲线、坐标与拟合")

        # ── Tab 1: 样式与配色（快捷预设 + 左侧配置滚动区 + 右侧实时预览）─────
        style_page = QWidget()
        style_outer = QVBoxLayout(style_page)
        style_outer.setContentsMargins(14, 12, 14, 12)
        style_outer.setSpacing(10)

        # 一键科研预设条
        preset_bar = QHBoxLayout()
        preset_bar.setSpacing(6)
        preset_bar.addWidget(QLabel("快捷模板", objectName="eyebrow"))
        for preset_key, preset_info in STYLE_PRESETS.items():
            btn = QPushButton(preset_info["label"])
            btn.setObjectName("ghostBtn")
            btn.setStyleSheet(
                "QPushButton { background: #f4f2ec; border: 1px solid #dcd8ce; border-radius: 6px; padding: 4px 10px; font-size: 12px; color: #2b3330; }"
                "QPushButton:hover { background: #e6f4f1; border-color: #0e7c70; color: #0b695f; }"
            )
            btn.clicked.connect(lambda _=False, k=preset_key: self.apply_preset(k))
            preset_bar.addWidget(btn)
        preset_bar.addStretch()
        style_outer.addLayout(preset_bar)

        style_row = QHBoxLayout()
        style_row.setSpacing(14)

        # 左侧滚动区：通过 RightToLeft 将垂直滑动条原生置于页面最左侧，内部控件保持 LeftToRight
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFixedWidth(316)
        left_scroll.setLayoutDirection(Qt.RightToLeft)
        left_holder = QWidget()
        left_holder.setLayoutDirection(Qt.LeftToRight)
        left_col = QVBoxLayout(left_holder)
        left_col.setContentsMargins(6, 0, 2, 0)
        left_col.setSpacing(10)

        # 卡片 1：坐标框与网格
        grid_card = QFrame(objectName="panelBox")
        grid_card_layout = QVBoxLayout(grid_card)
        grid_card_layout.setContentsMargins(12, 10, 12, 10)
        grid_card_layout.setSpacing(8)
        grid_card_layout.addWidget(QLabel("坐标框与网格", objectName="eyebrow"))
        self.frame_style = QComboBox()
        for value, label in FRAME_STYLES.items():
            self.frame_style.addItem(label, value)
        self.frame_style.setCurrentIndex(max(0, self.frame_style.findData(style_options["frame_style"])))
        grid_card_layout.addWidget(self.frame_style)
        grid_checks = QHBoxLayout()
        self.major_grid = QCheckBox("主刻度网格")
        self.minor_grid = QCheckBox("次刻度网格")
        self.major_grid.setChecked(style_options["major_grid"])
        self.minor_grid.setChecked(style_options["minor_grid"])
        grid_checks.addWidget(self.major_grid)
        grid_checks.addWidget(self.minor_grid)
        grid_card_layout.addLayout(grid_checks)
        left_col.addWidget(grid_card)

        # 卡片 2：配色与线型
        color_card = QFrame(objectName="panelBox")
        color_layout = QGridLayout(color_card)
        color_layout.setContentsMargins(12, 10, 12, 10)
        color_layout.setHorizontalSpacing(8)
        color_layout.setVerticalSpacing(6)
        color_layout.addWidget(QLabel("配色、色带与线型", objectName="eyebrow"), 0, 0, 1, 2)

        self.palette_combo = QComboBox()
        for value, label in PALETTE_LABELS.items():
            self.palette_combo.addItem(label, value)
        self.palette_combo.setCurrentIndex(max(0, self.palette_combo.findData(style_options["palette"])))

        self.cmap_combo = QComboBox()
        for value, label in CMAP_LABELS.items():
            self.cmap_combo.addItem(label, value)
        self.cmap_combo.setCurrentIndex(max(0, self.cmap_combo.findData(style_options["cmap"])))

        self.line_style_mode = QComboBox()
        for value, label in LINE_STYLE_MODES.items():
            self.line_style_mode.addItem(label, value)
        self.line_style_mode.setCurrentIndex(max(0, self.line_style_mode.findData(style_options["line_style_mode"])))

        color_layout.addWidget(QLabel("曲线色板", objectName="muted"), 1, 0)
        color_layout.addWidget(self.palette_combo, 1, 1)
        color_layout.addWidget(QLabel("3D/热力色带", objectName="muted"), 2, 0)
        color_layout.addWidget(self.cmap_combo, 2, 1)
        color_layout.addWidget(QLabel("默认线型", objectName="muted"), 3, 0)
        color_layout.addWidget(self.line_style_mode, 3, 1)
        left_col.addWidget(color_card)

        # 卡片 3：图例与字体
        font_card = QFrame(objectName="panelBox")
        font_layout = QGridLayout(font_card)
        font_layout.setContentsMargins(12, 10, 12, 10)
        font_layout.setHorizontalSpacing(8)
        font_layout.setVerticalSpacing(6)
        font_layout.addWidget(QLabel("字体与图例", objectName="eyebrow"), 0, 0, 1, 2)

        self.chinese_font = QComboBox()
        for value, label in CHINESE_FONTS.items():
            self.chinese_font.addItem(label, value)
        self.chinese_font.setCurrentIndex(max(0, self.chinese_font.findData(style_options["chinese_font"])))

        self.english_font = QComboBox()
        for value, label in ENGLISH_FONTS.items():
            self.english_font.addItem(label, value)
        self.english_font.setCurrentIndex(max(0, self.english_font.findData(style_options["english_font"])))

        self.font_scale_combo = QComboBox()
        for value, label in FONT_SCALE_LABELS.items():
            self.font_scale_combo.addItem(label, value)
        self.font_scale_combo.setCurrentIndex(max(0, self.font_scale_combo.findData(style_options["font_scale"])))

        self.legend_loc_combo = QComboBox()
        for value, label in LEGEND_LOCATIONS.items():
            self.legend_loc_combo.addItem(label, value)
        self.legend_loc_combo.setCurrentIndex(max(0, self.legend_loc_combo.findData(style_options["legend_loc"])))

        self.legend_frame_chk = QCheckBox("显示图例边框")
        self.legend_frame_chk.setChecked(style_options["legend_frame"])

        font_layout.addWidget(QLabel("中文字体", objectName="muted"), 1, 0)
        font_layout.addWidget(self.chinese_font, 1, 1)
        font_layout.addWidget(QLabel("英文字体", objectName="muted"), 2, 0)
        font_layout.addWidget(self.english_font, 2, 1)
        font_layout.addWidget(QLabel("字号比例", objectName="muted"), 3, 0)
        font_layout.addWidget(self.font_scale_combo, 3, 1)
        font_layout.addWidget(QLabel("图例位置", objectName="muted"), 4, 0)
        font_layout.addWidget(self.legend_loc_combo, 4, 1)
        font_layout.addWidget(self.legend_frame_chk, 5, 0, 1, 2)
        left_col.addWidget(font_card)
        left_col.addStretch()

        left_scroll.setWidget(left_holder)
        style_row.addWidget(left_scroll)

        right_col = QVBoxLayout()
        right_col.setSpacing(6)
        right_col.addWidget(QLabel("实时样式预览", objectName="eyebrow"))
        self.style_preview = _StylePreviewWidget(self)
        right_col.addWidget(self.style_preview, 1)
        style_row.addLayout(right_col, 1)

        style_outer.addLayout(style_row, 1)
        self.tabs.addTab(style_page, "样式与配色")

        # ── Tab 2: 导出、画布与 3D 视角 ────────────────────────────────────
        export_page = QWidget()
        export_row = QHBoxLayout(export_page)
        export_row.setContentsMargins(14, 14, 14, 14)
        export_row.setSpacing(14)

        exp_left = QVBoxLayout()
        exp_left.setSpacing(12)

        fmt_card = QFrame(objectName="panelBox")
        fmt_layout = QVBoxLayout(fmt_card)
        fmt_layout.setContentsMargins(14, 12, 14, 12)
        fmt_layout.setSpacing(8)
        fmt_layout.addWidget(QLabel("导出图片格式（至少选一项）", objectName="eyebrow"))
        fmt_grid = QGridLayout()
        fmt_grid.setHorizontalSpacing(14)
        fmt_grid.setVerticalSpacing(6)
        self.format_checks: dict[str, QCheckBox] = {}
        active_fmts = set(style_options["export_formats"])
        for idx, (fmt_key, fmt_label) in enumerate(EXPORT_FORMAT_LABELS.items()):
            cb = QCheckBox(fmt_label)
            cb.setChecked(fmt_key in active_fmts)
            self.format_checks[fmt_key] = cb
            fmt_grid.addWidget(cb, idx // 2, idx % 2)
        fmt_layout.addLayout(fmt_grid)
        exp_left.addWidget(fmt_card)

        render_card = QFrame(objectName="panelBox")
        render_grid = QGridLayout(render_card)
        render_grid.setContentsMargins(14, 12, 14, 12)
        render_grid.setHorizontalSpacing(10)
        render_grid.setVerticalSpacing(8)
        render_grid.addWidget(QLabel("分辨率与矢量选项", objectName="eyebrow"), 0, 0, 1, 2)

        self.dpi_combo = QComboBox()
        for val in DPI_CHOICES:
            self.dpi_combo.addItem(f"{val} dpi", val)
        self.dpi_combo.setCurrentIndex(max(0, self.dpi_combo.findData(style_options["dpi"])))

        self.svg_fonttype_combo = QComboBox()
        for value, label in SVG_FONTTYPE_LABELS.items():
            self.svg_fonttype_combo.addItem(label, value)
        self.svg_fonttype_combo.setCurrentIndex(max(0, self.svg_fonttype_combo.findData(style_options["svg_fonttype"])))

        self.transparent_chk = QCheckBox("透明背景")
        self.transparent_chk.setToolTip("PNG / SVG / PDF 输出透明背景")
        self.transparent_chk.setChecked(style_options["transparent"])
        self.rasterize_chk = QCheckBox("矢量图栅格化数据层")
        self.rasterize_chk.setToolTip("保留矢量坐标轴与文字，仅栅格化密集数据点以减小 SVG/PDF 体积")
        self.rasterize_chk.setChecked(style_options["rasterize_data"])
        self.reuse_last_chk = QCheckBox("默认沿用上一幅图设置")
        self.reuse_last_chk.setToolTip("未手动修改时，导入新数据或切换工作表自动沿用上一幅图的图表类型、坐标、拟合与样式")
        self.reuse_last_chk.setChecked(style_options["reuse_last_plot_settings"])

        render_grid.addWidget(QLabel("位图 DPI", objectName="muted"), 1, 0)
        render_grid.addWidget(self.dpi_combo, 1, 1)
        render_grid.addWidget(QLabel("SVG 文本", objectName="muted"), 2, 0)
        render_grid.addWidget(self.svg_fonttype_combo, 2, 1)
        render_grid.addWidget(self.transparent_chk, 3, 0, 1, 2)
        render_grid.addWidget(self.rasterize_chk, 4, 0, 1, 2)
        render_grid.addWidget(self.reuse_last_chk, 5, 0, 1, 2)
        exp_left.addWidget(render_card)
        exp_left.addStretch()

        exp_right = QVBoxLayout()
        exp_right.setSpacing(12)

        canvas_card = QFrame(objectName="panelBox")
        canvas_grid = QGridLayout(canvas_card)
        canvas_grid.setContentsMargins(14, 12, 14, 12)
        canvas_grid.setHorizontalSpacing(10)
        canvas_grid.setVerticalSpacing(8)
        canvas_grid.addWidget(QLabel("画布物理尺寸与版面", objectName="eyebrow"), 0, 0, 1, 2)

        self.size_preset_combo = QComboBox()
        for value, (label, _w, _h) in SIZE_PRESETS.items():
            self.size_preset_combo.addItem(label, value)
        self.size_preset_combo.setCurrentIndex(max(0, self.size_preset_combo.findData(style_options["size_preset"])))

        size_row = QHBoxLayout()
        size_row.setSpacing(6)
        self.width_spin = QDoubleSpinBox()
        self.width_spin.setRange(40.0, 400.0)
        self.width_spin.setDecimals(1)
        self.width_spin.setSuffix(" mm")
        self.width_spin.setValue(style_options["width_mm"])
        self.height_spin = QDoubleSpinBox()
        self.height_spin.setRange(35.0, 400.0)
        self.height_spin.setDecimals(1)
        self.height_spin.setSuffix(" mm")
        self.height_spin.setValue(style_options["height_mm"])
        size_row.addWidget(self.width_spin, 1)
        size_row.addWidget(QLabel("×", objectName="muted"))
        size_row.addWidget(self.height_spin, 1)

        self.layout_mode_combo = QComboBox()
        for value, label in LAYOUT_MODES.items():
            self.layout_mode_combo.addItem(label, value)
        self.layout_mode_combo.setCurrentIndex(max(0, self.layout_mode_combo.findData(style_options["layout_mode"])))

        canvas_grid.addWidget(QLabel("尺寸预设", objectName="muted"), 1, 0)
        canvas_grid.addWidget(self.size_preset_combo, 1, 1)
        canvas_grid.addWidget(QLabel("宽 × 高", objectName="muted"), 2, 0)
        canvas_grid.addLayout(size_row, 2, 1)
        canvas_grid.addWidget(QLabel("版面模式", objectName="muted"), 3, 0)
        canvas_grid.addWidget(self.layout_mode_combo, 3, 1)
        exp_right.addWidget(canvas_card)

        wf_card = QFrame(objectName="panelBox")
        wf_grid = QGridLayout(wf_card)
        wf_grid.setContentsMargins(14, 12, 14, 12)
        wf_grid.setHorizontalSpacing(10)
        wf_grid.setVerticalSpacing(8)
        wf_grid.addWidget(QLabel("3D 瀑布图视角与填充", objectName="eyebrow"), 0, 0, 1, 2)

        self.elev_spin = QSpinBox()
        self.elev_spin.setRange(5, 75)
        self.elev_spin.setSuffix(" °")
        self.elev_spin.setValue(round(style_options["waterfall_elev"]))

        self.azim_spin = QSpinBox()
        self.azim_spin.setRange(-180, 180)
        self.azim_spin.setSuffix(" °")
        self.azim_spin.setValue(round(style_options["waterfall_azim"]))

        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 0.8)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setDecimals(2)
        self.alpha_spin.setValue(style_options["waterfall_fill_alpha"])

        wf_grid.addWidget(QLabel("仰角 (Elev)", objectName="muted"), 1, 0)
        wf_grid.addWidget(self.elev_spin, 1, 1)
        wf_grid.addWidget(QLabel("方位角 (Azim)", objectName="muted"), 2, 0)
        wf_grid.addWidget(self.azim_spin, 2, 1)
        wf_grid.addWidget(QLabel("裙边透明度", objectName="muted"), 3, 0)
        wf_grid.addWidget(self.alpha_spin, 3, 1)
        exp_right.addWidget(wf_card)
        exp_right.addStretch()

        export_row.addLayout(exp_left, 1)
        export_row.addLayout(exp_right, 1)
        self.tabs.addTab(export_page, "导出与画布")

        # 信号联动：尺寸预设联动宽高控件 + 实时刷新样式预览
        self.size_preset_combo.currentIndexChanged.connect(self._sync_size_inputs)
        self._sync_size_inputs()

        for widget in (self.major_grid, self.minor_grid, self.legend_frame_chk, self.transparent_chk):
            widget.toggled.connect(self._refresh_style_preview)
        for combo in (
            self.frame_style,
            self.palette_combo,
            self.cmap_combo,
            self.line_style_mode,
            self.chinese_font,
            self.english_font,
            self.font_scale_combo,
            self.legend_loc_combo,
            self.size_preset_combo,
        ):
            combo.currentIndexChanged.connect(self._refresh_style_preview)
        for spin in (self.width_spin, self.height_spin):
            spin.valueChanged.connect(self._refresh_style_preview)
        for edit in (self.chart_title_edit, self.panel_tag_edit):
            edit.textChanged.connect(self._refresh_style_preview)
        self._refresh_style_preview()

        self.tabs.setTabEnabled(0, self.xy_enabled)
        if not self.xy_enabled:
            self.tabs.setCurrentIndex(1)

        self.error = QLabel("")
        self.error.setObjectName("errorInline")
        self.error.setWordWrap(True)
        self.error.setVisible(False)
        body_layout.addWidget(self.error)
        root.addWidget(body, 1)

        foot = QFrame(objectName="dialogFoot")
        foot_layout = QHBoxLayout(foot)
        foot_layout.setContentsMargins(18, 11, 18, 11)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.Ok)
        ok_btn.setText("应用")
        ok_btn.setObjectName("dialogPrimary")
        buttons.button(QDialogButtonBox.Cancel).setText("返回")
        buttons.accepted.connect(self.accept_plan)
        buttons.rejected.connect(self.reject)
        foot_layout.addStretch()
        foot_layout.addWidget(buttons)
        root.addWidget(foot)

        for item in request.get("series") or [{"x": request.get("x"), "y": request.get("y"), "axis": "left"}]:
            self.add_curve(item)

    def _set_error(self, text: str) -> None:
        self.error.setText(text)
        self.error.setVisible(bool(text))

    def _sync_size_inputs(self) -> None:
        preset = self.size_preset_combo.currentData() or "auto"
        is_custom = preset == "custom"
        self.width_spin.setEnabled(is_custom)
        self.height_spin.setEnabled(is_custom)
        if preset != "custom":
            _, pw, ph = SIZE_PRESETS[preset]
            self.width_spin.blockSignals(True)
            self.height_spin.blockSignals(True)
            self.width_spin.setValue(float(pw if pw is not None else 90.0))
            self.height_spin.setValue(float(ph if ph is not None else 70.0))
            self.width_spin.blockSignals(False)
            self.height_spin.blockSignals(False)

    def _collect_style_dict(self) -> dict:
        formats = [key for key, cb in self.format_checks.items() if cb.isChecked()]
        return {
            "major_grid": self.major_grid.isChecked(),
            "minor_grid": self.minor_grid.isChecked(),
            "chinese_font": self.chinese_font.currentData(),
            "english_font": self.english_font.currentData(),
            "export_formats": formats,
            "dpi": self.dpi_combo.currentData(),
            "svg_fonttype": self.svg_fonttype_combo.currentData(),
            "transparent": self.transparent_chk.isChecked(),
            "rasterize_data": self.rasterize_chk.isChecked(),
            "size_preset": self.size_preset_combo.currentData(),
            "width_mm": float(self.width_spin.value()),
            "height_mm": float(self.height_spin.value()),
            "layout_mode": self.layout_mode_combo.currentData(),
            "frame_style": self.frame_style.currentData(),
            "palette": self.palette_combo.currentData(),
            "cmap": self.cmap_combo.currentData(),
            "line_style_mode": self.line_style_mode.currentData(),
            "legend_loc": self.legend_loc_combo.currentData(),
            "legend_frame": self.legend_frame_chk.isChecked(),
            "font_scale": self.font_scale_combo.currentData(),
            "chart_title": self.chart_title_edit.text().strip(),
            "panel_tag": self.panel_tag_edit.text().strip(),
            "waterfall_elev": float(self.elev_spin.value()),
            "waterfall_azim": float(self.azim_spin.value()),
            "waterfall_fill_alpha": float(self.alpha_spin.value()),
            "reuse_last_plot_settings": self.reuse_last_chk.isChecked(),
        }

    def apply_preset(self, preset_key: str) -> None:
        preset = STYLE_PRESETS.get(preset_key)
        if not preset:
            return
        opts = normalize_style(preset["options"])
        self.major_grid.setChecked(opts["major_grid"])
        self.minor_grid.setChecked(opts["minor_grid"])
        self.chinese_font.setCurrentIndex(max(0, self.chinese_font.findData(opts["chinese_font"])))
        self.english_font.setCurrentIndex(max(0, self.english_font.findData(opts["english_font"])))
        for key, cb in self.format_checks.items():
            cb.setChecked(key in opts["export_formats"])
        self.dpi_combo.setCurrentIndex(max(0, self.dpi_combo.findData(opts["dpi"])))
        self.svg_fonttype_combo.setCurrentIndex(max(0, self.svg_fonttype_combo.findData(opts["svg_fonttype"])))
        self.transparent_chk.setChecked(opts["transparent"])
        self.rasterize_chk.setChecked(opts["rasterize_data"])
        self.size_preset_combo.setCurrentIndex(max(0, self.size_preset_combo.findData(opts["size_preset"])))
        self.width_spin.setValue(opts["width_mm"])
        self.height_spin.setValue(opts["height_mm"])
        self.layout_mode_combo.setCurrentIndex(max(0, self.layout_mode_combo.findData(opts["layout_mode"])))
        self.frame_style.setCurrentIndex(max(0, self.frame_style.findData(opts["frame_style"])))
        self.palette_combo.setCurrentIndex(max(0, self.palette_combo.findData(opts["palette"])))
        self.cmap_combo.setCurrentIndex(max(0, self.cmap_combo.findData(opts["cmap"])))
        self.line_style_mode.setCurrentIndex(max(0, self.line_style_mode.findData(opts["line_style_mode"])))
        self.legend_loc_combo.setCurrentIndex(max(0, self.legend_loc_combo.findData(opts["legend_loc"])))
        self.legend_frame_chk.setChecked(opts["legend_frame"])
        self.font_scale_combo.setCurrentIndex(max(0, self.font_scale_combo.findData(opts["font_scale"])))
        self._sync_size_inputs()
        self._refresh_style_preview()

    def _refresh_style_preview(self) -> None:
        raw = self._collect_style_dict()
        if not raw["export_formats"]:
            raw["export_formats"] = ["png"]
        self.style_preview.update_preview(raw)

    def _make_action_cell(self) -> QWidget:
        holder = QWidget()
        box = QHBoxLayout(holder)
        box.setContentsMargins(4, 2, 4, 2)
        box.setSpacing(2)

        btn_up = QToolButton()
        btn_up.setIcon(svg_icon("chevron_up", "#4a5450", 13))
        btn_up.setToolTip("上移")
        btn_up.setFixedSize(22, 22)
        btn_up.clicked.connect(lambda: self._move_row_by_widget(holder, -1))

        btn_down = QToolButton()
        btn_down.setIcon(svg_icon("chevron_down", "#4a5450", 13))
        btn_down.setToolTip("下移")
        btn_down.setFixedSize(22, 22)
        btn_down.clicked.connect(lambda: self._move_row_by_widget(holder, 1))

        btn_del = QToolButton()
        btn_del.setIcon(svg_icon("trash", "#c93632", 13))
        btn_del.setToolTip("删除")
        btn_del.setFixedSize(22, 22)
        btn_del.clicked.connect(lambda: self._remove_row_by_widget(holder))

        box.addWidget(btn_up)
        box.addWidget(btn_down)
        box.addWidget(btn_del)
        return holder

    def _row_of_widget(self, widget: QWidget) -> int:
        action_col = self.table.columnCount() - 1
        for r in range(self.table.rowCount()):
            if self.table.cellWidget(r, action_col) is widget:
                return r
        return -1

    def _read_row(self, row: int) -> dict:
        label_widget = self.table.cellWidget(row, 2)
        if isinstance(label_widget, QLineEdit):
            label_text = label_widget.text()
        else:
            item = self.table.item(row, 2)
            label_text = item.text() if item else ""
        yerr_combo = self.table.cellWidget(row, 5)
        ls_combo = self.table.cellWidget(row, 6)
        color_btn = self.table.cellWidget(row, 7)
        data = {
            "x": self.table.cellWidget(row, 0).currentText(),
            "y": self.table.cellWidget(row, 1).currentText(),
            "label": label_text,
            "axis": self.table.cellWidget(row, 3).currentData(),
            "fit": self.table.cellWidget(row, 4).currentData(),
        }
        yerr_val = yerr_combo.currentData() if yerr_combo else ""
        if yerr_val:
            data["yerr"] = yerr_val
        ls_val = ls_combo.currentData() if ls_combo else "auto"
        if ls_val and ls_val != "auto":
            data["linestyle"] = ls_val
        color_val = color_btn.color() if isinstance(color_btn, _ColorCellButton) else ""
        if color_val:
            data["color"] = color_val
        return data

    def _write_row(self, row: int, data: dict) -> None:
        self.table.cellWidget(row, 0).setCurrentText(data["x"])
        self.table.cellWidget(row, 1).setCurrentText(data["y"])
        label_widget = self.table.cellWidget(row, 2)
        if isinstance(label_widget, QLineEdit):
            label_widget.setText(data["label"])
        else:
            item = self.table.item(row, 2)
            if item is None:
                item = QTableWidgetItem(data["label"])
                self.table.setItem(row, 2, item)
            else:
                item.setText(data["label"])
        self.table.cellWidget(row, 3).setCurrentIndex(1 if data["axis"] == "right" else 0)
        fit_combo = self.table.cellWidget(row, 4)
        fit_combo.setCurrentIndex(max(0, fit_combo.findData(data["fit"])))
        yerr_combo = self.table.cellWidget(row, 5)
        yerr_combo.setCurrentIndex(max(0, yerr_combo.findData(data.get("yerr", ""))))
        ls_combo = self.table.cellWidget(row, 6)
        ls_combo.setCurrentIndex(max(0, ls_combo.findData(data.get("linestyle", "auto"))))
        color_btn = self.table.cellWidget(row, 7)
        if isinstance(color_btn, _ColorCellButton):
            color_btn.set_color(data.get("color", ""))

    def _move_row_by_widget(self, widget: QWidget, delta: int) -> None:
        row = self._row_of_widget(widget)
        target = row + delta
        if row < 0 or not (0 <= target < self.table.rowCount()):
            return
        cur_data = self._read_row(row)
        other_data = self._read_row(target)
        self._write_row(row, other_data)
        self._write_row(target, cur_data)
        self.table.selectRow(target)

    def _remove_row_by_widget(self, widget: QWidget) -> None:
        row = self._row_of_widget(widget)
        if row >= 0:
            self.table.removeRow(row)
            self._set_error("")

    def add_curve(self, item=None):
        if self.table.rowCount() >= 20:
            self._set_error("最多设置 20 条曲线。")
            return
        self._set_error("")
        item = item or {"x": self.request.get("x"), "axis": "left"}
        row = self.table.rowCount()
        self.table.insertRow(row)
        numeric = list(self.frame.select_dtypes(include="number").columns)
        for column, fields, key in ((0, list(self.frame.columns), "x"), (1, numeric, "y")):
            combo = QComboBox()
            combo.addItems(fields)
            if item.get(key) in fields:
                combo.setCurrentText(item[key])
            elif key == "y":
                used = {self.table.cellWidget(r, 1).currentText() for r in range(row)}
                candidate = next((v for v in numeric if v != item.get("x") and v not in used), None)
                if candidate:
                    combo.setCurrentText(candidate)
            self.table.setCellWidget(row, column, combo)
        label_edit = QLineEdit(item.get("label", ""))
        label_edit.setPlaceholderText("输入图例名称（默认 Y 字段）")
        label_edit.setCursor(Qt.IBeamCursor)
        label_edit.setClearButtonEnabled(True)
        self.table.setCellWidget(row, 2, label_edit)
        side = QComboBox()
        side.addItem("左 Y", "left")
        side.addItem("右 Y", "right")
        side.setCurrentIndex(1 if item.get("axis") == "right" else 0)
        self.table.setCellWidget(row, 3, side)
        fit = QComboBox()
        for key, label in FIT_TYPES.items():
            fit.addItem(label, key)
        fit.setCurrentIndex(max(0, fit.findData(item.get("fit", self.request.get("fit", "none")))))
        self.table.setCellWidget(row, 4, fit)

        yerr_combo = QComboBox()
        yerr_combo.addItem("无", "")
        for col in numeric:
            yerr_combo.addItem(col, col)
        yerr_combo.setCurrentIndex(max(0, yerr_combo.findData(item.get("yerr", ""))))
        self.table.setCellWidget(row, 5, yerr_combo)

        ls_combo = QComboBox()
        for key, label in CURVE_LINESTYLES.items():
            ls_combo.addItem(label, key)
        ls_combo.setCurrentIndex(max(0, ls_combo.findData(item.get("linestyle", "auto"))))
        self.table.setCellWidget(row, 6, ls_combo)

        self.table.setCellWidget(row, 7, _ColorCellButton(item.get("color", "")))
        self.table.setCellWidget(row, 8, self._make_action_cell())

    def remove_selected(self):
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)
        self._set_error("")

    def accept_plan(self):
        items = [self._read_row(r) for r in range(self.table.rowCount())]
        raw_limits = {
            key: {"min": min_edit.text().strip(), "max": max_edit.text().strip()}
            for key, (min_edit, max_edit) in self.axis_limit_inputs.items()
        }
        try:
            plans = (
                series_plan(self.frame, {**self.request, "series": items})
                if self.xy_enabled
                else self.request.get("series")
            )
            is_date_x = False
            if self.xy_enabled and plans:
                import pandas as pd
                is_date_x = pd.api.types.is_datetime64_any_dtype(self.frame[plans[0]["x"]])
                if self.log_x.isChecked() and is_date_x:
                    raise InputError("日期横坐标不能启用 X 轴对数坐标。")
            limits = (
                normalize_axis_limits(
                    {"axis_limits": raw_limits},
                    log_x=self.log_x.isChecked(),
                    log_y=self.log_left.isChecked(),
                    log_y_right=self.log_right.isChecked(),
                    is_date_x=is_date_x,
                )
                if self.xy_enabled
                else (self.request.get("axis_limits") or {})
            )
            style = normalize_style(self._collect_style_dict())
            self.result_series = plans
            self.result_axis_limits = limits
            self.result_style = style
        except InputError as error:
            self._set_error(str(error))
            return
        self._set_error("")
        self.accept()

