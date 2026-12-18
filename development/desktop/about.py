"""Hover/click attribution popup; external links require Ctrl+left-click."""
from math import ceil
from PySide6.QtCore import Qt, QTimer, QUrl, QPoint, QEvent, QRectF
from PySide6.QtGui import QCursor, QDesktopServices, QTextOption, QPainter, QColor, QPen
from PySide6.QtWidgets import QFrame, QToolButton, QTextBrowser, QVBoxLayout

AUTOVIZ_URL = "https://github.com/AutoViML/AutoViz"
AUTHOR_URL = "https://space.bilibili.com/491623439"
ABOUT_TEXT = "本项目基于AutoViz绘图命令，由UP主@舆雪紅妝二次开发完成！"


class CreditBrowser(QTextBrowser):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.document().setDocumentMargin(0)
        options = self.document().defaultTextOption()
        options.setWrapMode(QTextOption.NoWrap)
        self.document().setDefaultTextOption(options)
        self.setStyleSheet("QTextBrowser { background: transparent; color: #ffffff; border: 0; }")
        self.setHtml(f'<p style="color:#ffffff;margin:0;line-height:120%">本项目基于'
                     f'<a style="color:#a7c9ff" href="{AUTOVIZ_URL}">AutoViz</a>绘图命令，<br>由UP主'
                     f'<a style="color:#a7c9ff" href="{AUTHOR_URL}">@舆雪紅妝</a>二次开发完成！</p>')

    def activate_link(self, url, modifiers):
        value = url.toString() if isinstance(url, QUrl) else str(url)
        if modifiers & Qt.ControlModifier and value in (AUTOVIZ_URL, AUTHOR_URL):
            return QDesktopServices.openUrl(QUrl(value))
        return False

    def mouseReleaseEvent(self, event):
        anchor = self.anchorAt(event.position().toPoint())
        if event.button() == Qt.LeftButton and anchor:
            self.activate_link(anchor, event.modifiers())
            event.accept()
            return
        super().mouseReleaseEvent(event)


class AboutPopup(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("aboutPopup")
        self.setStyleSheet("QFrame#aboutPopup { background: transparent; border: 0; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(0)
        self.browser = CreditBrowser(self)
        layout.addWidget(self.browser)
        self.fit_text()
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.setInterval(300)
        self.hide_timer.timeout.connect(self._hide_if_outside)
        self.button = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#575a60"),1))
        painter.setBrush(QColor("#303236"))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),8,8)

    def fit_text(self):
        self.browser.ensurePolished()
        self.browser.document().setDefaultFont(self.browser.font())
        self.browser.document().setTextWidth(-1)
        size = self.browser.document().size()
        self.browser.setFixedSize(ceil(size.width()) + 2, ceil(size.height()) + 2)
        self.setFixedSize(self.layout().sizeHint())

    def _hide_if_outside(self):
        position = QCursor.pos()
        on_button = self.button and self.button.rect().contains(self.button.mapFromGlobal(position))
        if not self.rect().contains(self.mapFromGlobal(position)) and not on_button:
            self.hide()

    def enterEvent(self, event):
        self.hide_timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hide_timer.start()
        super().leaveEvent(event)


class InfoButton(QToolButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("!")
        self.setFixedSize(16, 16)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("项目信息")
        self.setAccessibleDescription(ABOUT_TEXT)
        self.setStyleSheet(
            "QToolButton { color: #5b6661; border: 1px solid #b8c0bb; border-radius: 8px; "
            "background: transparent; font-size: 10px; font-weight: 700; padding: 0; } "
            "QToolButton:hover { color: #0e7c70; border-color: #0e7c70; background: #e6f4f1; }"
        )
        self.popup = AboutPopup(parent)
        self.popup.button = self
        self.clicked.connect(self.show_info)

    def show_info(self):
        self.popup.hide_timer.stop()
        self.popup.fit_text()
        point = self.mapToGlobal(QPoint(self.width() + 8, self.height() - self.popup.height()))
        available = self.screen().availableGeometry()
        x = max(available.left(), min(point.x(), available.right() - self.popup.width() + 1))
        y = max(available.top(), min(point.y(), available.bottom() - self.popup.height() + 1))
        self.popup.move(x, y)
        self.popup.show()
        self.popup.raise_()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Enter:
            self.show_info()
        elif event.type() == QEvent.Leave:
            self.popup.hide_timer.start()
        return super().eventFilter(watched, event)

    def enterEvent(self, event):
        self.show_info()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.popup.hide_timer.start()
        super().leaveEvent(event)
