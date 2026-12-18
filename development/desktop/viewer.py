"""交互式图表预览画布与可缩放/拖拽的高清看图弹窗。"""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .icons import svg_icon


class PreviewCanvas(QLabel):
    """内存缓存原图的图表预览画布，支持双击放大与右键菜单。"""

    doubleClicked = Signal()
    copyRequested = Signal()
    saveRequested = Signal()

    def __init__(self, placeholder: str = "图表将在这里显示", parent=None):
        super().__init__(placeholder, parent)
        self._source_pixmap: QPixmap | None = None
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(1, 1)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._open_menu)

    def has_image(self) -> bool:
        return self._source_pixmap is not None and not self._source_pixmap.isNull()

    def source_pixmap(self) -> QPixmap | None:
        return self._source_pixmap

    def set_image_file(self, path: Path | str | None, empty_text: str = "") -> None:
        if path and Path(path).is_file():
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                self._source_pixmap = pixmap
                self.setCursor(Qt.PointingHandCursor)
                self._render_scaled()
                return
        self.clear_image(empty_text)

    def clear_image(self, text: str = "") -> None:
        self._source_pixmap = None
        self.setPixmap(QPixmap())
        self.setText(text)
        self.unsetCursor()

    def _render_scaled(self) -> None:
        if not self.has_image():
            return
        size = self.parentWidget().size() if self.parentWidget() else self.size()
        target_w = max(1, size.width() - 28)
        target_h = max(1, size.height() - 28)
        scaled = self._source_pixmap.scaled(
            target_w, target_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.setPixmap(scaled)

    def refresh_scale(self) -> None:
        self._render_scaled()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.has_image():
            self.doubleClicked.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def _open_menu(self, position):
        if not self.has_image():
            return
        menu = QMenu(self)
        act_zoom = QAction("放大查看", self)
        act_copy = QAction("复制图片", self)
        act_save = QAction("另存为…", self)
        act_zoom.triggered.connect(self.doubleClicked.emit)
        act_copy.triggered.connect(self.copyRequested.emit)
        act_save.triggered.connect(self.saveRequested.emit)
        menu.addAction(act_zoom)
        menu.addSeparator()
        menu.addAction(act_copy)
        menu.addAction(act_save)
        menu.exec(self.mapToGlobal(position))


class _ZoomGraphicsView(QGraphicsView):
    scaleChanged = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self._item = QGraphicsPixmapItem()
        self._item.setTransformationMode(Qt.SmoothTransformation)
        self._scene.addItem(self._item)
        self.setScene(self._scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setFrameShape(QFrame.NoFrame)
        self.setBackgroundBrush(Qt.white)
        self._fitted = True

    def load_pixmap(self, pixmap: QPixmap) -> None:
        self._item.setPixmap(pixmap)
        self._scene.setSceneRect(pixmap.rect())
        self.fit_to_window()

    def current_scale(self) -> float:
        return float(self.transform().m11())

    def fit_to_window(self) -> None:
        if self._item.pixmap().isNull():
            return
        self._fitted = True
        self.resetTransform()
        self.fitInView(self._item, Qt.KeepAspectRatio)
        self.scaleChanged.emit(self.current_scale())

    def reset_actual_size(self) -> None:
        if self._item.pixmap().isNull():
            return
        self._fitted = False
        self.resetTransform()
        self.scaleChanged.emit(1.0)

    def zoom_by(self, factor: float) -> None:
        current = self.current_scale()
        target = max(0.1, min(8.0, current * factor))
        if current > 0:
            self._fitted = False
            ratio = target / current
            self.scale(ratio, ratio)
            self.scaleChanged.emit(self.current_scale())

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta != 0:
            self.zoom_by(1.18 if delta > 0 else 1 / 1.18)
            event.accept()
            return
        super().wheelEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._fitted and not self._item.pixmap().isNull():
            self.fit_to_window()


class ImageViewerDialog(QDialog):
    """极简高画质图表查看器：支持滚轮缩放、拖拽平移、翻页、复制和另存。"""

    def __init__(
        self,
        entries: list[dict],
        index: int = 0,
        save_callback=None,
        parent=None,
    ):
        super().__init__(parent)
        self._entries = entries
        self._index = max(0, min(index, len(entries) - 1)) if entries else 0
        self._save_callback = save_callback
        self._current_pixmap: QPixmap | None = None

        self.setModal(True)
        self.resize(1120, 740)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 顶部精致工具栏
        bar = QFrame(objectName="dialogBar")
        toolbar = QHBoxLayout(bar)
        toolbar.setContentsMargins(14, 9, 14, 9)
        toolbar.setSpacing(6)

        self.prev_button = QPushButton()
        self.prev_button.setIcon(svg_icon("chevron_left", "#4a5450", 15, "#b0b7b3"))
        self.prev_button.setFixedSize(30, 30)
        self.prev_button.setToolTip("上一张")
        self.prev_button.clicked.connect(lambda: self._step(-1))

        self.counter_label = QLabel("")
        self.counter_label.setObjectName("monoPill")
        self.counter_label.setAlignment(Qt.AlignCenter)

        self.next_button = QPushButton()
        self.next_button.setIcon(svg_icon("chevron_right", "#4a5450", 15, "#b0b7b3"))
        self.next_button.setFixedSize(30, 30)
        self.next_button.setToolTip("下一张")
        self.next_button.clicked.connect(lambda: self._step(1))

        self.title_label = QLabel("")
        self.title_label.setObjectName("dialogTitle")

        toolbar.addWidget(self.prev_button)
        toolbar.addWidget(self.counter_label)
        toolbar.addWidget(self.next_button)
        toolbar.addSpacing(8)
        toolbar.addWidget(self.title_label, 1)

        zoom_out = QPushButton()
        zoom_out.setIcon(svg_icon("zoom_out", "#4a5450", 15))
        zoom_out.setFixedSize(30, 30)
        zoom_out.setToolTip("缩小")
        zoom_out.clicked.connect(lambda: self.view.zoom_by(1 / 1.25))

        self.zoom_label = QLabel("100%")
        self.zoom_label.setObjectName("monoMuted")
        self.zoom_label.setFixedWidth(48)
        self.zoom_label.setAlignment(Qt.AlignCenter)

        zoom_in = QPushButton()
        zoom_in.setIcon(svg_icon("zoom_in", "#4a5450", 15))
        zoom_in.setFixedSize(30, 30)
        zoom_in.setToolTip("放大")
        zoom_in.clicked.connect(lambda: self.view.zoom_by(1.25))

        fit_btn = QPushButton("适应")
        fit_btn.setIcon(svg_icon("fit", "#4a5450", 14))
        fit_btn.clicked.connect(lambda: self.view.fit_to_window())

        actual_btn = QPushButton("100%")
        actual_btn.clicked.connect(lambda: self.view.reset_actual_size())

        sep = QFrame(objectName="vSep")
        sep.setFixedSize(1, 18)

        self.copy_btn = QPushButton("复制")
        self.copy_btn.setIcon(svg_icon("copy", "#0e7c70", 14))
        self.copy_btn.clicked.connect(self._copy_current)

        self.save_btn = QPushButton("另存为")
        self.save_btn.setIcon(svg_icon("save", "#4a5450", 14))
        self.save_btn.clicked.connect(self._save_current)
        self.save_btn.setVisible(callable(save_callback))

        for item in (zoom_out, self.zoom_label, zoom_in, fit_btn, actual_btn, sep, self.copy_btn, self.save_btn):
            toolbar.addWidget(item)
        root.addWidget(bar)

        canvas_wrap = QWidget()
        wrap_layout = QVBoxLayout(canvas_wrap)
        wrap_layout.setContentsMargins(14, 14, 14, 14)
        frame = QFrame(objectName="surfaceCard")
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(4, 4, 4, 4)
        self.view = _ZoomGraphicsView(self)
        self.view.scaleChanged.connect(lambda s: self.zoom_label.setText(f"{round(s * 100)}%"))
        frame_layout.addWidget(self.view)
        wrap_layout.addWidget(frame, 1)
        root.addWidget(canvas_wrap, 1)

        QShortcut(QKeySequence(Qt.Key_Left), self, activated=lambda: self._step(-1))
        QShortcut(QKeySequence(Qt.Key_Right), self, activated=lambda: self._step(1))
        QShortcut(QKeySequence(Qt.Key_Plus), self, activated=lambda: self.view.zoom_by(1.25))
        QShortcut(QKeySequence(Qt.Key_Equal), self, activated=lambda: self.view.zoom_by(1.25))
        QShortcut(QKeySequence(Qt.Key_Minus), self, activated=lambda: self.view.zoom_by(1 / 1.25))
        QShortcut(QKeySequence("0"), self, activated=lambda: self.view.fit_to_window())
        QShortcut(QKeySequence("1"), self, activated=lambda: self.view.reset_actual_size())

        self._load_current()

    def _step(self, delta: int) -> None:
        if len(self._entries) <= 1:
            return
        self._index = (self._index + delta) % len(self._entries)
        self._load_current()

    def _load_current(self) -> None:
        if not self._entries:
            return
        entry = self._entries[self._index]
        png_path = Path(entry["png"])
        title = entry.get("title") or png_path.stem
        self.setWindowTitle(title)
        self.title_label.setText(title)
        self.counter_label.setText(f"{self._index + 1} / {len(self._entries)}")
        multi = len(self._entries) > 1
        self.prev_button.setEnabled(multi)
        self.next_button.setEnabled(multi)
        pixmap = QPixmap(str(png_path))
        self._current_pixmap = pixmap
        self.view.load_pixmap(pixmap)

    def _copy_current(self) -> None:
        if self._current_pixmap and not self._current_pixmap.isNull():
            QApplication.clipboard().setPixmap(self._current_pixmap)
            self.copy_btn.setText("已复制")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(1400, lambda: self.copy_btn.setText("复制"))

    def _save_current(self) -> None:
        if callable(self._save_callback) and self._entries:
            self._save_callback(self._index)
