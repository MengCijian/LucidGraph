"""Validated, serializable plotting preferences shared by Qt and the worker."""
from .data import InputError

CHINESE_FONTS = {
    "Noto Sans CJK SC": "Noto Sans CJK SC",
    "SimSun": "宋体",
    "SimHei": "黑体",
    "Microsoft YaHei": "微软雅黑",
    "KaiTi": "楷体",
}
ENGLISH_FONTS = {
    "Arial": "Arial",
    "Times New Roman": "Times New Roman",
    "Cambria Math": "Cambria Math",
    "Calibri": "Calibri",
}

EXPORT_FORMAT_LABELS = {
    "png": "PNG",
    "svg": "SVG",
    "pdf": "PDF",
    "tiff": "TIFF (LZW)",
    "eps": "EPS",
    "jpg": "JPEG",
}
VALID_EXPORT_FORMATS = tuple(EXPORT_FORMAT_LABELS.keys())

DPI_CHOICES = (150, 300, 600, 1200)

SVG_FONTTYPE_LABELS = {
    "path": "转为路径",
    "none": "可编辑文本",
}

SIZE_PRESETS = {
    "auto": ("自动", None, None),
    "single_col": ("单栏 85×65", 85.0, 65.0),
    "one_half_col": ("1.5 栏 130×85", 130.0, 85.0),
    "double_col": ("双栏 175×95", 175.0, 95.0),
    "square": ("正方形 85×85", 85.0, 85.0),
    "slide_16_9": ("宽屏 16:9", 160.0, 90.0),
    "custom": ("自定义", None, None),
}

LAYOUT_MODES = {
    "fixed": "固定页面",
    "tight": "紧凑裁剪",
}

FRAME_STYLES = {
    "closed_in": "封闭 · 向内刻度",
    "open_out": "半开放 · 向外刻度",
}

PALETTE_LABELS = {
    "lucid": "经典学术",
    "npg": "Nature",
    "aaas": "Science",
    "okabe_ito": "Okabe-Ito",
    "grayscale": "黑白灰度",
}

CMAP_LABELS = {
    "default": "默认色带",
    "viridis": "Viridis",
    "cividis": "Cividis",
    "coolwarm": "CoolWarm",
    "RdBu_r": "RdBu_r",
    "plasma": "Plasma",
}

LINE_STYLE_MODES = {
    "auto": "自动交替",
    "solid": "全部实线",
}

CURVE_LINESTYLES = {
    "auto": "自动",
    "-": "实线",
    "--": "虚线",
    "-.": "点划线",
    ":": "点线",
}

LEGEND_LOCATIONS = {
    "auto": "自动",
    "upper right": "右上",
    "upper left": "左上",
    "lower right": "右下",
    "lower left": "左下",
    "outside_right": "图外右侧",
    "outside_bottom": "图外底部",
    "none": "隐藏",
}

FONT_SCALE_LABELS = {
    "compact": "紧凑 (0.9×)",
    "standard": "标准 (1.0×)",
    "presentation": "大字 (1.25×)",
}
FONT_SCALE_FACTORS = {
    "compact": 0.9,
    "standard": 1.0,
    "presentation": 1.25,
}

STYLE_PRESETS = {
    "sci_default": {
        "label": "SCI 单栏默认",
        "options": {
            "major_grid": False,
            "minor_grid": False,
            "chinese_font": "Noto Sans CJK SC",
            "english_font": "Arial",
            "export_formats": ["png", "svg"],
            "dpi": 600,
            "svg_fonttype": "path",
            "transparent": False,
            "rasterize_data": False,
            "size_preset": "auto",
            "width_mm": 90.0,
            "height_mm": 70.0,
            "layout_mode": "fixed",
            "frame_style": "closed_in",
            "palette": "lucid",
            "cmap": "default",
            "line_style_mode": "auto",
            "legend_loc": "auto",
            "legend_frame": False,
            "font_scale": "standard",
        },
    },
    "nature_modern": {
        "label": "Nature 现代投稿",
        "options": {
            "major_grid": False,
            "minor_grid": False,
            "chinese_font": "Noto Sans CJK SC",
            "english_font": "Arial",
            "export_formats": ["png", "pdf", "svg"],
            "dpi": 600,
            "svg_fonttype": "none",
            "transparent": False,
            "rasterize_data": False,
            "size_preset": "single_col",
            "width_mm": 85.0,
            "height_mm": 65.0,
            "layout_mode": "fixed",
            "frame_style": "open_out",
            "palette": "npg",
            "cmap": "viridis",
            "line_style_mode": "solid",
            "legend_loc": "auto",
            "legend_frame": False,
            "font_scale": "standard",
        },
    },
    "cn_journal_double": {
        "label": "中文核心双栏",
        "options": {
            "major_grid": True,
            "minor_grid": False,
            "chinese_font": "SimSun",
            "english_font": "Times New Roman",
            "export_formats": ["png", "tiff", "pdf"],
            "dpi": 600,
            "svg_fonttype": "none",
            "transparent": False,
            "rasterize_data": False,
            "size_preset": "double_col",
            "width_mm": 175.0,
            "height_mm": 95.0,
            "layout_mode": "fixed",
            "frame_style": "closed_in",
            "palette": "aaas",
            "cmap": "default",
            "line_style_mode": "solid",
            "legend_loc": "auto",
            "legend_frame": False,
            "font_scale": "standard",
        },
    },
    "ppt_widescreen": {
        "label": "组会 PPT 宽屏",
        "options": {
            "major_grid": True,
            "minor_grid": False,
            "chinese_font": "Microsoft YaHei",
            "english_font": "Arial",
            "export_formats": ["png"],
            "dpi": 300,
            "svg_fonttype": "none",
            "transparent": True,
            "rasterize_data": False,
            "size_preset": "slide_16_9",
            "width_mm": 160.0,
            "height_mm": 90.0,
            "layout_mode": "tight",
            "frame_style": "open_out",
            "palette": "okabe_ito",
            "cmap": "viridis",
            "line_style_mode": "solid",
            "legend_loc": "auto",
            "legend_frame": False,
            "font_scale": "presentation",
        },
    },
}

DEFAULT_STYLE = {
    "major_grid": False,
    "minor_grid": False,
    "chinese_font": "Noto Sans CJK SC",
    "english_font": "Arial",
    "export_formats": ["png", "svg"],
    "dpi": 600,
    "svg_fonttype": "path",
    "transparent": False,
    "rasterize_data": False,
    "size_preset": "auto",
    "width_mm": 90.0,
    "height_mm": 70.0,
    "layout_mode": "fixed",
    "frame_style": "closed_in",
    "palette": "lucid",
    "cmap": "default",
    "line_style_mode": "auto",
    "legend_loc": "auto",
    "legend_frame": False,
    "font_scale": "standard",
    "chart_title": "",
    "panel_tag": "",
    "waterfall_elev": 24.0,
    "waterfall_azim": -55.0,
    "waterfall_fill_alpha": 0.22,
    "reuse_last_plot_settings": True,
}

# 需要随 preferences.json 记忆的全局样式键（不含单图标题/子图角标）
PERSISTED_STYLE_KEYS = (
    "major_grid",
    "minor_grid",
    "chinese_font",
    "english_font",
    "export_formats",
    "dpi",
    "svg_fonttype",
    "transparent",
    "rasterize_data",
    "size_preset",
    "width_mm",
    "height_mm",
    "layout_mode",
    "frame_style",
    "palette",
    "cmap",
    "line_style_mode",
    "legend_loc",
    "legend_frame",
    "font_scale",
    "waterfall_elev",
    "waterfall_azim",
    "waterfall_fill_alpha",
    "reuse_last_plot_settings",
)


def _as_bool(value, name: str) -> bool:
    if not isinstance(value, bool):
        raise InputError(f"{name}选项必须为开启或关闭。")
    return value


def _as_float(value, name: str, minimum: float, maximum: float) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as error:
        raise InputError(f"{name}必须为有效数字。") from error
    if not (minimum <= num <= maximum):
        raise InputError(f"{name}必须在 {minimum:g}～{maximum:g} 之间。")
    return num


def normalize_style(request):
    request = request or {}
    raw_cn = request.get("chinese_font", DEFAULT_STYLE["chinese_font"])
    # 兼容旧版配置中将 Noto Sans CJK SC 保存为 "Arial" 的写法
    if raw_cn == "Arial":
        raw_cn = "Noto Sans CJK SC"
    raw_en = request.get("english_font", DEFAULT_STYLE["english_font"])

    if raw_cn not in CHINESE_FONTS or raw_en not in ENGLISH_FONTS:
        raise InputError("字体选项无效，请重新选择。")

    major_grid = _as_bool(request.get("major_grid", False), "主网格")
    minor_grid = _as_bool(request.get("minor_grid", False), "次网格")
    transparent = _as_bool(request.get("transparent", False), "透明背景")
    rasterize_data = _as_bool(request.get("rasterize_data", False), "矢量数据栅格化")
    legend_frame = _as_bool(request.get("legend_frame", False), "图例边框")
    reuse_last = _as_bool(
        request.get("reuse_last_plot_settings", DEFAULT_STYLE["reuse_last_plot_settings"]),
        "沿用上一幅图设置",
    )

    raw_formats = request.get("export_formats", DEFAULT_STYLE["export_formats"])
    if not isinstance(raw_formats, (list, tuple)) or not raw_formats:
        raise InputError("请至少选择一种导出图片格式。")
    formats = []
    for fmt in raw_formats:
        key = str(fmt).strip().lower()
        if key == "jpeg":
            key = "jpg"
        if key == "tif":
            key = "tiff"
        if key not in VALID_EXPORT_FORMATS:
            raise InputError(f"不支持的图片导出格式：{fmt}。")
        if key not in formats:
            formats.append(key)

    raw_dpi = request.get("dpi", DEFAULT_STYLE["dpi"])
    try:
        dpi = int(raw_dpi)
    except (TypeError, ValueError) as error:
        raise InputError("DPI 必须为有效整数。") from error
    if dpi not in DPI_CHOICES:
        raise InputError(f"DPI 必须为 {', '.join(map(str, DPI_CHOICES))} 之一。")

    svg_fonttype = request.get("svg_fonttype", DEFAULT_STYLE["svg_fonttype"])
    if svg_fonttype not in SVG_FONTTYPE_LABELS:
        raise InputError("SVG 文本模式无效。")

    size_preset = request.get("size_preset", DEFAULT_STYLE["size_preset"])
    if size_preset not in SIZE_PRESETS:
        raise InputError("画布尺寸预设无效。")

    width_mm = _as_float(request.get("width_mm", DEFAULT_STYLE["width_mm"]), "画布宽度", 40.0, 400.0)
    height_mm = _as_float(request.get("height_mm", DEFAULT_STYLE["height_mm"]), "画布高度", 35.0, 400.0)

    layout_mode = request.get("layout_mode", DEFAULT_STYLE["layout_mode"])
    if layout_mode not in LAYOUT_MODES:
        raise InputError("版面布局模式无效。")

    frame_style = request.get("frame_style", DEFAULT_STYLE["frame_style"])
    if frame_style not in FRAME_STYLES:
        raise InputError("坐标框样式无效。")

    palette = request.get("palette", DEFAULT_STYLE["palette"])
    if palette not in PALETTE_LABELS:
        raise InputError("配色方案无效。")

    cmap = request.get("cmap", DEFAULT_STYLE["cmap"])
    if cmap not in CMAP_LABELS:
        raise InputError("连续色带无效。")

    line_style_mode = request.get("line_style_mode", DEFAULT_STYLE["line_style_mode"])
    if line_style_mode not in LINE_STYLE_MODES:
        raise InputError("线型策略无效。")

    legend_loc = request.get("legend_loc", DEFAULT_STYLE["legend_loc"])
    if legend_loc not in LEGEND_LOCATIONS:
        raise InputError("图例位置无效。")

    font_scale = request.get("font_scale", DEFAULT_STYLE["font_scale"])
    if font_scale not in FONT_SCALE_LABELS:
        raise InputError("字号比例无效。")

    chart_title = str(request.get("chart_title") or "").strip()
    panel_tag = str(request.get("panel_tag") or "").strip()

    waterfall_elev = _as_float(request.get("waterfall_elev", DEFAULT_STYLE["waterfall_elev"]), "3D 仰角", 5.0, 75.0)
    waterfall_azim = _as_float(request.get("waterfall_azim", DEFAULT_STYLE["waterfall_azim"]), "3D 方位角", -180.0, 180.0)
    waterfall_fill_alpha = _as_float(
        request.get("waterfall_fill_alpha", DEFAULT_STYLE["waterfall_fill_alpha"]),
        "3D 填充透明度",
        0.0,
        0.8,
    )

    return {
        "major_grid": major_grid,
        "minor_grid": minor_grid,
        "chinese_font": raw_cn,
        "english_font": raw_en,
        "export_formats": formats,
        "dpi": dpi,
        "svg_fonttype": svg_fonttype,
        "transparent": transparent,
        "rasterize_data": rasterize_data,
        "size_preset": size_preset,
        "width_mm": width_mm,
        "height_mm": height_mm,
        "layout_mode": layout_mode,
        "frame_style": frame_style,
        "palette": palette,
        "cmap": cmap,
        "line_style_mode": line_style_mode,
        "legend_loc": legend_loc,
        "legend_frame": legend_frame,
        "font_scale": font_scale,
        "chart_title": chart_title,
        "panel_tag": panel_tag,
        "waterfall_elev": waterfall_elev,
        "waterfall_azim": waterfall_azim,
        "waterfall_fill_alpha": waterfall_fill_alpha,
        "reuse_last_plot_settings": reuse_last,
    }

