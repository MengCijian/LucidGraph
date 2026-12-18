"""从 assets/app.svg 渲染生成高 DPI app.png 与多分辨率 app.ico。"""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SVG_PATH = ASSETS / "app.svg"
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def render_svg(svg_path: Path, size: int) -> Image.Image:
    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise RuntimeError(f"无效的图标 SVG 文件：{svg_path}")
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return Image.frombuffer("RGBA", (size, size), image.constBits(), "raw", "BGRA", 0, 1).copy()


def main() -> None:
    _app = QGuiApplication.instance() or QGuiApplication([])
    img_256 = render_svg(SVG_PATH, 256)
    img_256.save(ASSETS / "app.png")
    img_256.save(ASSETS / "app.ico", format="ICO", sizes=ICO_SIZES)


if __name__ == "__main__":
    main()
