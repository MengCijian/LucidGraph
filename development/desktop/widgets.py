"""精雕细琢的自定义可选框组件：圆角悬浮下拉卡片、勾选标记、箭头旋转与平滑展开动画。"""
import os

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    Property,
)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGraphicsDropShadowEffect,
    QListView,
    QStyle,
    QStyleOptionComboBox,
    QStyledItemDelegate,
)


class _ComboItemDelegate(QStyledItemDelegate):
    """自定义下拉列表项：圆角悬停底、矿石青选中态与右侧精致勾选标识。"""

    def sizeHint(self, option, index):
        base = super().sizeHint(option, index)
        return QSize(base.width() + 24, max(30, base.height() + 8))

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(option.rect).adjusted(4, 2, -4, -2)
        is_selected = bool(option.state & QStyle.State_Selected)
        is_hovered = bool(option.state & QStyle.State_MouseOver)

        combo = self.parent()
        is_current = isinstance(combo, QComboBox) and index.row() == combo.currentIndex()

        if is_current:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#e6f4f1"))
            painter.drawRoundedRect(rect, 6, 6)
        elif is_hovered or is_selected:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#f2f1ed"))
            painter.drawRoundedRect(rect, 6, 6)

        text = str(index.data(Qt.DisplayRole) or "")
        font = option.font
        font.setWeight(font.Weight.DemiBold if is_current else font.Weight.Normal)
        painter.setFont(font)
        painter.setPen(QColor("#0b695f") if is_current else QColor("#242b28"))

        text_rect = rect.adjusted(10, 0, -26 if is_current else -10, 0)
        elided = painter.fontMetrics().elidedText(text, Qt.ElideRight, int(text_rect.width()))
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, elided)

        if is_current:
            cx = rect.right() - 14.0
            cy = rect.center().y()
            check_path = QPainterPath()
            check_path.moveTo(cx - 4.2, cy + 0.2)
            check_path.lineTo(cx - 1.2, cy + 3.2)
            check_path.lineTo(cx + 4.4, cy - 3.0)
            pen = QPen(QColor("#0e7c70"), 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(check_path)

        painter.restore()


class AnimatedComboBox(QComboBox):
    """带圆角浮层、矢量旋转箭头与淡入展开动画的高颜值可选框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_angle = 0.0
        self._hovered = False
        self._popup_open = False
        self._popup_anim: QParallelAnimationGroup | None = None
        self._arrow_anim = QPropertyAnimation(self, b"arrowAngle", self)
        self._arrow_anim.setDuration(160)
        self._arrow_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.setCursor(Qt.PointingHandCursor)
        self.setMaxVisibleItems(10)

        view = QListView(self)
        view.setObjectName("comboPopupList")
        view.setFrameShape(QListView.NoFrame)
        view.setMouseTracking(True)
        view.setVerticalScrollMode(QListView.ScrollPerPixel)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        view.setItemDelegate(_ComboItemDelegate(self))
        view.setStyleSheet(
            """
            QListView#comboPopupList {
                background: #ffffff;
                border: 1px solid #d8d4c8;
                border-radius: 9px;
                padding: 4px 2px;
                outline: 0;
            }
            QListView#comboPopupList::item {
                border: 0;
                padding: 0;
            }
            """
        )
        self.setView(view)

        container = view.window()
        if container is not None and container is not self.window():
            container.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
            container.setAttribute(Qt.WA_TranslucentBackground, True)
            layout = container.layout()
            if layout is not None:
                layout.setContentsMargins(6, 4, 6, 8)
            shadow = QGraphicsDropShadowEffect(view)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 4)
            shadow.setColor(QColor(20, 25, 23, 34))
            view.setGraphicsEffect(shadow)

    def _get_arrow_angle(self) -> float:
        return self._arrow_angle

    def _set_arrow_angle(self, value: float) -> None:
        self._arrow_angle = float(value)
        self.update()

    arrowAngle = Property(float, _get_arrow_angle, _set_arrow_angle)

    def _animate_arrow(self, target: float) -> None:
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            self._set_arrow_angle(target)
            return
        self._arrow_anim.stop()
        self._arrow_anim.setStartValue(self._arrow_angle)
        self._arrow_anim.setEndValue(target)
        self._arrow_anim.start()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def showPopup(self):
        self._popup_open = True
        self._animate_arrow(180.0)
        super().showPopup()

        view = self.view()
        container = view.window() if view is not None else None
        if container is None or container is self.window():
            return

        # 确保下拉菜单宽度足够完整展示选项，且与本体对齐
        row_count = min(self.count(), self.maxVisibleItems())
        content_h = max(36, row_count * 32 + 12)
        fm = self.fontMetrics()
        max_text_w = max((fm.horizontalAdvance(self.itemText(i)) for i in range(self.count())), default=60)
        target_w = max(self.width(), min(320, max_text_w + 48)) + 12
        target_h = content_h + 12

        below = self.mapToGlobal(QPoint(-6, self.height() + 2))
        screen = QApplication.screenAt(below) or self.screen()
        if screen is not None:
            avail = screen.availableGeometry()
            x = max(avail.left() + 4, min(below.x(), avail.right() - target_w - 4))
            if below.y() + target_h > avail.bottom() - 4:
                above_y = self.mapToGlobal(QPoint(0, -target_h - 2)).y()
                y = max(avail.top() + 4, above_y)
            else:
                y = below.y()
        else:
            x, y = below.x(), below.y()

        final_rect = QRect(x, y, target_w, target_h)
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            container.setGeometry(final_rect)
            container.setWindowOpacity(1.0)
            return

        start_rect = QRect(x, y - 6, target_w, max(24, int(target_h * 0.72)))
        container.setGeometry(start_rect)
        container.setWindowOpacity(0.0)

        group = QParallelAnimationGroup(self)
        anim_geo = QPropertyAnimation(container, b"geometry", group)
        anim_geo.setDuration(155)
        anim_geo.setStartValue(start_rect)
        anim_geo.setEndValue(final_rect)
        anim_geo.setEasingCurve(QEasingCurve.OutCubic)

        anim_opa = QPropertyAnimation(container, b"windowOpacity", group)
        anim_opa.setDuration(140)
        anim_opa.setStartValue(0.0)
        anim_opa.setEndValue(1.0)
        anim_opa.setEasingCurve(QEasingCurve.OutCubic)

        group.addAnimation(anim_geo)
        group.addAnimation(anim_opa)
        self._popup_anim = group
        group.start()

    def hidePopup(self):
        self._popup_open = False
        self._animate_arrow(0.0)
        super().hidePopup()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)

        enabled = self.isEnabled()
        focused = self.hasFocus() or self._popup_open

        # 在表格单元格中留出精致外边距，其余位置撑满控件区域
        in_table = self.parentWidget() is not None and self.parentWidget().metaObject().className() == "QWidget"
        inset_x, inset_y = (3.0, 3.0) if in_table and self.height() >= 34 else (0.5, 0.5)
        box = QRectF(self.rect()).adjusted(inset_x, inset_y, -inset_x, -inset_y)

        if not enabled:
            bg = QColor("#f7f6f2")
            border = QColor("#e4e1d8")
            text_color = QColor("#9fa8a3")
            arrow_color = QColor("#b8bfbc")
        elif focused:
            bg = QColor("#ffffff")
            border = QColor("#0e7c70")
            text_color = QColor("#141917")
            arrow_color = QColor("#0e7c70")
        elif self._hovered:
            bg = QColor("#fcfcfa")
            border = QColor("#9ec9c1")
            text_color = QColor("#141917")
            arrow_color = QColor("#0e7c70")
        else:
            bg = QColor("#ffffff")
            border = QColor("#d6d2c7")
            text_color = QColor("#242b28")
            arrow_color = QColor("#6b7570")

        painter.setPen(QPen(border, 1.15 if focused else 1.0))
        painter.setBrush(bg)
        painter.drawRoundedRect(box, 6.0, 6.0)

        text_rect = box.adjusted(9.0, 0.0, -24.0, 0.0)
        painter.setFont(self.font())
        painter.setPen(text_color)
        elided = painter.fontMetrics().elidedText(self.currentText(), Qt.ElideRight, int(max(1.0, text_rect.width())))
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, elided)

        # 绘制带平滑旋转动画的矢量下拉箭头
        cx = box.right() - 13.0
        cy = box.center().y()
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self._arrow_angle)
        chev = QPainterPath()
        chev.moveTo(-3.8, -1.6)
        chev.lineTo(0.0, 2.2)
        chev.lineTo(3.8, -1.6)
        painter.setPen(QPen(arrow_color, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(chev)
        painter.restore()
        painter.end()
