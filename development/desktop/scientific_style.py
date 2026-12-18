"""Paper-sized style applied after AutoViz/Seaborn, before multi-format export."""
import textwrap
from .chart_types import XY_TYPES
from .style_options import FONT_SCALE_FACTORS, SIZE_PRESETS, normalize_style

MM = 1 / 25.4
SINGLE_SIZE = (90 * MM, 70 * MM)
WATERFALL3D_SIZE = (115 * MM, 85 * MM)
DPI = 600

# 多套科研出版离散色板
PALETTES = {
    # 默认：顶刊色盲友好离散色板（高对比度且灰度打印可辨识）
    "lucid": ("#1b56b3", "#c93b32", "#00856f", "#d97b16", "#7b4fa3", "#34404a"),
    # Nature (NPG) 经典配色
    "npg": ("#e64b35", "#4dbbd5", "#00a087", "#3c5488", "#f39b7f", "#8491b4", "#91d1c2", "#dc0000"),
    # Science (AAAS) 经典配色
    "aaas": ("#3b4992", "#ee0000", "#008b45", "#631879", "#008280", "#bb0021", "#5f559b", "#a20056"),
    # Okabe-Ito 严格色盲安全色板
    "okabe_ito": ("#0072b2", "#d55e00", "#009e73", "#cc79a7", "#e69f00", "#56b4e9", "#000000"),
    # 黑白/灰度印刷友好色板
    "grayscale": ("#111111", "#555555", "#888888", "#2f2f2f", "#707070", "#a6a6a6"),
}
COLORS = PALETTES["lucid"]

# 3D 瀑布图默认连续感知均匀学术色带（深钴蓝 → 孔雀蓝 → 矿石青 → 暖琥珀 → 砖红）
WATERFALL_STOPS = ("#1d4e89", "#007ea7", "#1b9e77", "#d9822b", "#c0392b")
MARKERS = ("s", "o", "^", "D", "v", "P")
FONTS = ["DejaVu Sans"]
FONT_OPTIONS = normalize_style({})


def active_colors(palette_name: str | None = None) -> tuple[str, ...]:
    key = palette_name or FONT_OPTIONS.get("palette", "lucid")
    return PALETTES.get(key, PALETTES["lucid"])


def waterfall_palette(count: int, cmap_name: str | None = None) -> list[str]:
    """为 3D 瀑布图生成平滑协调的科研连续渐变色板。"""
    from matplotlib import colormaps
    from matplotlib.colors import LinearSegmentedColormap, to_hex
    import numpy as np

    chosen = cmap_name or FONT_OPTIONS.get("cmap", "default")
    if chosen == "default":
        if count <= 1:
            return [WATERFALL_STOPS[0]]
        if count == 2:
            return [WATERFALL_STOPS[0], WATERFALL_STOPS[-1]]
        cmap = LinearSegmentedColormap.from_list("lucid_waterfall", WATERFALL_STOPS)
        return [to_hex(cmap(val)) for val in np.linspace(0.0, 1.0, count)]

    cmap = colormaps.get_cmap(chosen)
    if count <= 1:
        return [to_hex(cmap(0.25))]
    # 避免极端端点过浅（例如 viridis/plasma 顶端接近亮黄），取 [0.10, 0.90] 稳健区段
    lo, hi = (0.12, 0.88) if chosen in ("coolwarm", "RdBu_r") else (0.10, 0.90)
    return [to_hex(cmap(val)) for val in np.linspace(lo, hi, count)]


def resolve_page_mm(chart_type: str, *, dual: bool = False, curve_count: int = 1,
                    rows: int = 1, columns: int = 1, heat_cells: int = 0,
                    is_3d: bool = False, options: dict | None = None) -> tuple[float, float]:
    opts = normalize_style(options or FONT_OPTIONS)
    preset = opts["size_preset"]
    legend_loc = opts["legend_loc"]
    scale = FONT_SCALE_FACTORS[opts["font_scale"]]

    if preset == "custom":
        width_mm, height_mm = float(opts["width_mm"]), float(opts["height_mm"])
    elif preset != "auto":
        _, preset_w, preset_h = SIZE_PRESETS[preset]
        width_mm, height_mm = float(preset_w), float(preset_h)
        if not is_3d and chart_type not in XY_TYPES:
            width_mm = max(width_mm, 90.0 * columns)
            height_mm = max(height_mm, 70.0 * rows)
    else:
        if is_3d:
            width_mm, height_mm = 115.0, 85.0
        elif chart_type in XY_TYPES:
            width_mm = 110.0 if dual else 90.0
            height_mm = 70.0
            if (legend_loc == "auto" and curve_count > 4) or legend_loc == "outside_bottom":
                height_mm += 8.0 + ((curve_count + 1) // 2) * (4.0 * scale)
            if legend_loc == "outside_right" and curve_count > 0:
                width_mm += 26.0 * scale
        else:
            width_mm = max(90.0 * columns, 90.0 + max(0, heat_cells - 6) * 5.0)
            height_mm = max(70.0 * rows, 70.0 + max(0, heat_cells - 6) * 5.0)

    # 非 auto 预设下若显式放底部图例且曲线较多，适当保底高度避免挤压数据区
    if preset != "auto" and not is_3d and chart_type in XY_TYPES:
        if (legend_loc == "auto" and curve_count > 4) or legend_loc == "outside_bottom":
            extra = ((curve_count + 1) // 2) * (3.6 * scale)
            height_mm = max(height_mm, height_mm + max(0.0, extra - 8.0))
        if opts["chart_title"]:
            height_mm += 5.0 * scale
    elif preset == "auto" and not is_3d and chart_type in XY_TYPES and opts["chart_title"]:
        height_mm += 6.0 * scale

    return round(width_mm, 2), round(height_mm, 2)


def configure(font_path, options=None):
    from matplotlib import font_manager, rcParams
    from pathlib import Path
    global FONTS, FONT_OPTIONS, DPI
    FONT_OPTIONS = normalize_style(options or {})
    DPI = FONT_OPTIONS["dpi"]
    scale = FONT_SCALE_FACTORS[FONT_OPTIONS["font_scale"]]

    font_manager.fontManager.ttflist[:] = [font for font in font_manager.fontManager.ttflist if Path(font.fname).exists()]
    fallback = "DejaVu Sans"
    bundled_cjk = None
    if font_path.is_file():
        font_manager.fontManager.addfont(str(font_path))
        bundled_cjk = font_manager.FontProperties(fname=str(font_path)).get_name()
        fallback = bundled_cjk
    available = {font.name for font in font_manager.fontManager.ttflist}

    def resolve_font(name: str) -> str | None:
        if name == "Noto Sans CJK SC":
            if bundled_cjk:
                return bundled_cjk
            if name in available:
                return name
            return None
        if name in available:
            return name
        if name == "Cambria Math" and "Cambria" in available:
            return "Cambria"
        return None

    desired = list(dict.fromkeys([FONT_OPTIONS["english_font"], FONT_OPTIONS["chinese_font"]]))
    resolved = []
    missing = []
    for name in desired:
        actual = resolve_font(name)
        if actual:
            if actual not in resolved:
                resolved.append(actual)
        else:
            missing.append(name)
    FONTS = list(dict.fromkeys(resolved + [fallback, "DejaVu Sans"]))
    serif_math = FONT_OPTIONS["english_font"] in ("Times New Roman", "Cambria Math")
    rcParams.update({
        "font.family": FONTS,
        "font.size": 8.0 * scale,
        "axes.labelsize": 9.0 * scale,
        "axes.titlesize": 8.5 * scale if FONT_OPTIONS["chart_title"] else 8.0 * scale,
        "axes.titleweight": "normal",
        "axes.labelweight": "normal",
        "axes.linewidth": 0.8 * (1.0 + (scale - 1.0) * 0.5),
        "axes.unicode_minus": True,
        "axes.grid": False,
        "axes.facecolor": "none" if FONT_OPTIONS["transparent"] else "white",
        "figure.facecolor": "none" if FONT_OPTIONS["transparent"] else "white",
        "lines.linewidth": 1.2 * scale,
        "lines.markersize": 3.5 * scale,
        "legend.fontsize": 8.0 * scale,
        "legend.frameon": FONT_OPTIONS["legend_frame"],
        "savefig.dpi": FONT_OPTIONS["dpi"],
        "savefig.bbox": "tight" if FONT_OPTIONS["layout_mode"] == "tight" else None,
        "svg.fonttype": FONT_OPTIONS["svg_fonttype"],
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "mathtext.fontset": "stix" if serif_math else "dejavusans",
    })
    return [f"未找到系统字体 {name}，本次使用后备字体。" for name in missing]


def _numeric_minor(axis, scale, enabled=False):
    from matplotlib.ticker import AutoMinorLocator, MaxNLocator, ScalarFormatter
    # Preserve date, category and logarithmic locators.
    if scale != "linear" or axis.converter is not None:
        return
    if enabled:
        axis.set_minor_locator(AutoMinorLocator(2))
    if isinstance(axis.get_major_locator(), MaxNLocator):
        axis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=3))
        axis.set_minor_locator(AutoMinorLocator(2))
    formatter = axis.get_major_formatter()
    if isinstance(formatter, ScalarFormatter):
        formatter.set_useOffset(False)
        formatter.set_powerlimits((-3, 4))


def _auto_fit_xy_margins(figure, panels, right_axes, width_mm: float, height_mm: float,
                         *, left: float, right: float, bottom: float, top: float) -> None:
    """在固定物理画布下，检测实际渲染文字/图例是否越界并自适应微调边距，防止切边。"""
    figure.subplots_adjust(left=left, right=right, bottom=bottom, top=top)
    try:
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
    except Exception:
        return

    fig_w = float(figure.bbox.width)
    fig_h = float(figure.bbox.height)
    if fig_w <= 0 or fig_h <= 0:
        return

    pad_px = max(4.0, fig_w * 0.012)
    cur_left, cur_right, cur_bottom, cur_top = left, right, bottom, top

    for _ in range(3):
        try:
            tight = figure.get_tightbbox(renderer)
        except Exception:
            break
        if tight is None:
            break
        x0, y0, x1, y1 = float(tight.x0), float(tight.y0), float(tight.x1), float(tight.y1)
        # 转换为像素坐标（tightbbox 是英寸，需乘以 dpi）
        dpi = float(figure.dpi)
        px0, py0, px1, py1 = x0 * dpi, y0 * dpi, x1 * dpi, y1 * dpi

        changed = False
        if px0 < pad_px:
            shift = (pad_px - px0) / fig_w
            cur_left = min(0.42, cur_left + shift + 0.006)
            changed = True
        if px1 > fig_w - pad_px:
            shift = (px1 - (fig_w - pad_px)) / fig_w
            cur_right = max(cur_left + 0.28, cur_right - shift - 0.006)
            changed = True
        if py0 < pad_px:
            shift = (pad_px - py0) / fig_h
            cur_bottom = min(0.50, cur_bottom + shift + 0.006)
            changed = True
        if py1 > fig_h - pad_px:
            shift = (py1 - (fig_h - pad_px)) / fig_h
            cur_top = max(cur_bottom + 0.28, cur_top - shift - 0.006)
            changed = True

        if not changed:
            break
        figure.subplots_adjust(left=cur_left, right=cur_right, bottom=cur_bottom, top=cur_top)
        figure.canvas.draw()


def apply(figure, chart_type, *, synthetic=False, major_grid=None, minor_grid=None, style_options=None):
    """Change appearance only; preserve values, units, scales and branch order."""
    import numpy as np
    from matplotlib import colors
    from matplotlib.collections import PathCollection, QuadMesh
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Text

    opts = normalize_style(style_options if style_options is not None else FONT_OPTIONS)
    scale = FONT_SCALE_FACTORS[opts["font_scale"]]
    transparent = opts["transparent"]
    frame_style = opts["frame_style"]
    open_frame = frame_style == "open_out"
    tick_dir = "out" if open_frame else "in"
    palette_colors = active_colors(opts["palette"])
    cmap_choice = opts["cmap"]
    legend_loc = opts["legend_loc"]
    legend_frame = opts["legend_frame"]
    chart_title = opts["chart_title"]
    panel_tag = opts["panel_tag"]

    bg_face = "none" if transparent else "white"
    figure.set_facecolor(bg_face)
    figure.set_edgecolor("none" if transparent else "white")
    figure.set_layout_engine(None)

    colorbars = [ax for ax in figure.axes if getattr(ax, "_colorbar", None) is not None]
    panels = [ax for ax in figure.axes if ax not in colorbars and ax.get_visible()]
    right_axes = [ax for ax in panels if getattr(ax, "_lucidgraph_axis_side", None) == "right"]
    dual = bool(right_axes)
    curve_count = getattr(figure, "_lucidgraph_legend_count", getattr(figure, "_lucidgraph_curve_count", 1))
    show_grid = bool(getattr(figure, "_lucidgraph_major_grid", opts["major_grid"]) if major_grid is None else major_grid)
    show_minor = bool(getattr(figure, "_lucidgraph_minor_grid", opts["minor_grid"]) if minor_grid is None else minor_grid)

    spine_lw = 0.8 * (1.0 + (scale - 1.0) * 0.4)
    line_lw = 1.25 * scale
    marker_sz = 3.8 * scale

    # 3D 瀑布图专属科研样式处理（避免对 Axes3D 调用 2D 专用 spines / AutoMinorLocator）
    is_3d = chart_type == "waterfall3d" or any(getattr(ax, "name", "") == "3d" for ax in panels)
    if is_3d:
        width_mm, height_mm = resolve_page_mm(chart_type, is_3d=True, options=opts)
        figure.set_size_inches(width_mm * MM, height_mm * MM, forward=False)
        for ax in panels:
            ax.set_facecolor(bg_face)
            if chart_title:
                ax.set_title(chart_title, fontsize=9.0 * scale, pad=4.0 * scale, color="#141414")
            else:
                ax.set_title("")
            ax.grid(show_grid)
            pane_rgba = (1.0, 1.0, 1.0, 0.0) if transparent else (0.992, 0.992, 0.992, 1.0)
            axis_lw = 0.85 * (1.0 + (scale - 1.0) * 0.35)
            for axis_obj in (ax.xaxis, ax.yaxis, ax.zaxis):
                axis_obj.set_pane_color(pane_rgba)
                axis_obj.pane.set_edgecolor("#d6d6d6")
                axis_obj.pane.set_linewidth(0.55)
                axis_obj.line.set_color("#1a1a1a")
                axis_obj.line.set_linewidth(axis_lw)
                axis_obj._axinfo["tick"]["inward_factor"] = 0.0
                axis_obj._axinfo["tick"]["outward_factor"] = 0.18
                axis_obj._axinfo["tick"]["linewidth"] = {True: 0.75, False: 0.5}
                axis_obj._axinfo["grid"]["color"] = (0.84, 0.84, 0.84, 0.72) if show_grid else (1.0, 1.0, 1.0, 0.0)
                axis_obj._axinfo["grid"]["linewidth"] = 0.42
                axis_obj._axinfo["grid"]["linestyle"] = "--"
                axis_obj.label.set_fontsize(8.5 * scale)
                axis_obj.label.set_color("#141414")
            # 紧致轴线 → 刻度数字 → 轴标题三层间距，并按最长刻度自适应防止重叠
            ax.tick_params(axis="x", which="major", labelsize=7.5 * scale, colors="#1a1a1a", pad=-3.5)
            ax.tick_params(axis="y", which="major", labelsize=7.5 * scale, colors="#1a1a1a", pad=-3.5)
            ax.tick_params(axis="z", which="major", labelsize=7.5 * scale, colors="#1a1a1a", pad=-1.5)
            def _effective_tick_len(ticks) -> int:
                max_len = 0
                for lbl in ticks:
                    txt = lbl.get_text().strip()
                    if not txt:
                        continue
                    if txt.startswith("$") and txt.endswith("$"):
                        vis = 3.5
                    else:
                        vis = sum(1.6 if ord(ch) > 127 else 1.0 for ch in txt)
                    max_len = max(max_len, int(round(vis)))
                return max_len
            figure.canvas.draw()
            z_len = _effective_tick_len(ax.get_zticklabels())
            y_len = _effective_tick_len(ax.get_yticklabels())
            ax.xaxis.labelpad = -4.2
            ax.yaxis.labelpad = -4.0 if y_len <= 4 else min(1.0, -4.0 + (y_len - 4) * 1.1)
            ax.zaxis.labelpad = -2.8 if z_len <= 4 else min(3.0, -2.8 + (z_len - 4) * 1.3)

            # 补全 3D 左侧竖轴线：按 Matplotlib Axes3D 盒边界精确公式（bounds ± delta/48）对齐，与底部轴线和左背板严丝合缝
            from mpl_toolkits.mplot3d.art3d import Line3DCollection
            from mpl_toolkits.mplot3d import proj3d
            for coll in list(ax.collections):
                if getattr(coll, "_lucidgraph_left_z_spine", False):
                    coll.remove()
            mins, maxs = np.array([ax.get_xbound(), ax.get_ybound(), ax.get_zbound()], dtype=float).T
            deltas = (maxs - mins) / 12.0
            mins = mins - 0.25 * deltas
            maxs = maxs + 0.25 * deltas
            x0, x1 = float(mins[0]), float(maxs[0])
            y0, y1 = float(mins[1]), float(maxs[1])
            z0, z1 = float(mins[2]), float(maxs[2])
            corners = [(x0, y0), (x0, y1), (x1, y0), (x1, y1)]
            proj = ax.get_proj()
            left_corner = min(corners, key=lambda pt: proj3d.proj_transform(pt[0], pt[1], z0, proj)[0])
            left_spine = Line3DCollection(
                [[(left_corner[0], left_corner[1], z0), (left_corner[0], left_corner[1], z1)]],
                colors="#bdbdbd",
                linewidths=0.65 * (1.0 + (scale - 1.0) * 0.35),
                zorder=50,
            )
            left_spine.set_clip_on(False)
            left_spine._lucidgraph_left_z_spine = True
            ax.add_collection3d(left_spine)
            # 精准控制三轴刻度文字的水平/垂直对齐锚点，消除 3D 透视斜向漂移
            for lbl in ax.get_xticklabels():
                lbl.set_ha("right")
                lbl.set_va("top")
            for lbl in ax.get_yticklabels():
                lbl.set_ha("left")
                lbl.set_va("top")
            for lbl in ax.get_zticklabels():
                lbl.set_ha("left")
                lbl.set_va("top")
        if panel_tag:
            figure.text(0.03, 0.96, panel_tag, fontsize=10.0 * scale, fontweight="bold",
                        color="#141414", ha="left", va="top")
        for text in figure.findobj(Text):
            text.set_fontfamily(FONTS)
            text.set_math_fontfamily("stix" if opts["english_font"] in ("Times New Roman", "Cambria Math") else "dejavusans")
            if text.get_text() != panel_tag:
                text.set_fontweight("normal")
        top_margin = 0.90 if chart_title else 0.95
        figure.subplots_adjust(left=0.04, right=0.90, bottom=0.07, top=top_margin)
        return {
            "template": "SCI_3D" if opts["size_preset"] != "auto" else "SCI_90x70",
            "page_mm": [width_mm, height_mm],
            "dpi": opts["dpi"],
            "font_family": FONTS,
            "panels": len(panels),
            "major_grid": show_grid,
            "minor_grid": show_minor,
            "dual_y": False,
            "chinese_font": opts["chinese_font"],
            "english_font": opts["english_font"],
            "palette": opts["palette"],
            "cmap": opts["cmap"],
            "frame_style": frame_style,
            "transparent": transparent,
            "layout_mode": opts["layout_mode"],
            "size_preset": opts["size_preset"],
        }

    for ax in list(panels):
        if not ax.has_data() and not (ax.get_title() or ax.get_xlabel() or ax.get_ylabel()):
            ax.set_visible(False)
            panels.remove(ax)
    rows = columns = 1
    for ax in panels:
        spec = ax.get_subplotspec()
        if spec is not None:
            grid = spec.get_topmost_subplotspec().get_gridspec()
            rows, columns = max(rows, grid.nrows), max(columns, grid.ncols)
    heat_cells = max((int(np.sqrt(mesh.get_array().size)) for ax in panels
                      for mesh in ax.collections if isinstance(mesh, QuadMesh)), default=0)
    width_mm, height_mm = resolve_page_mm(
        chart_type,
        dual=dual,
        curve_count=curve_count,
        rows=rows,
        columns=columns,
        heat_cells=heat_cells,
        is_3d=False,
        options=opts,
    )
    figure.set_size_inches(width_mm * MM, height_mm * MM, forward=False)
    palette_map = {}

    def recolor(value):
        rgba = colors.to_rgba(value)
        if rgba[3] == 0:
            return rgba
        if max(rgba[:3]) - min(rgba[:3]) < 0.04:
            return "black" if sum(rgba[:3]) < 1.8 else "white"
        key = tuple(round(part, 3) for part in rgba[:3])
        if key not in palette_map:
            palette_map[key] = palette_colors[len(palette_map) % len(palette_colors)]
        return palette_map[key]

    for ax in panels:
        ax.set_facecolor(bg_face)
        ax.grid(False, which="both", axis="both")
        is_right = ax in right_axes
        is_heatmap = any(isinstance(c, QuadMesh) for c in ax.collections)
        if show_grid and not is_right and not is_heatmap:
            ax.set_axisbelow(True)
            ax.grid(True, which="major", color="#d9d9d9", linewidth=0.45, linestyle="--", alpha=0.72)

        for name, spine in ax.spines.items():
            visible = True
            if open_frame and not is_heatmap:
                if name == "top":
                    visible = False
                elif name == "right" and not dual and not is_right:
                    visible = False
            spine.set_visible(visible)
            spine.set_color("#141414")
            spine.set_linewidth(spine_lw)

        show_top_ticks = not is_heatmap and not is_right and not open_frame
        show_right_ticks = not is_heatmap and not dual and not is_right and not open_frame
        tick_pad = 2.6 if open_frame else 2.2
        ax.tick_params(axis="both", which="major", direction=tick_dir, length=3.2 * scale,
                       width=spine_lw, colors="#141414", labelsize=8.0 * scale,
                       top=show_top_ticks, right=show_right_ticks, pad=tick_pad)
        ax.tick_params(axis="both", which="minor", direction=tick_dir, length=1.8 * scale,
                       width=0.6 * (1.0 + (scale - 1.0) * 0.4), colors="#141414",
                       top=show_top_ticks, right=show_right_ticks)
        if is_right:
            ax.tick_params(axis="y", which="both", left=False, right=True, labelleft=False, labelright=True)
            for name in ("left", "top", "bottom"):
                ax.spines[name].set_visible(False)
            ax.spines["right"].set_visible(True)
        elif dual and chart_type in XY_TYPES:
            ax.spines["right"].set_visible(False)

        _numeric_minor(ax.xaxis, ax.get_xscale(), show_minor)
        _numeric_minor(ax.yaxis, ax.get_yscale(), show_minor)
        if show_minor and not is_right and not is_heatmap:
            ax.set_axisbelow(True)
            ax.grid(True, which="minor", color="#eaeaea", linewidth=0.32, linestyle=":", alpha=0.68)
        for label in (ax.xaxis.label, ax.yaxis.label):
            label.set_fontsize(9.0 * scale)
            label.set_fontweight("normal")
            label.set_color("#141414")
        ax.xaxis.labelpad = 3.0
        ax.yaxis.labelpad = 3.0
        for text in [*ax.texts, ax.xaxis.get_offset_text(), ax.yaxis.get_offset_text()]:
            text.set_fontsize(8.0 * scale)

        # Statistical panel headings identify quantities; XY honors optional user title.
        if chart_type in XY_TYPES:
            if not is_right and chart_title:
                ax.set_title(chart_title, fontsize=9.0 * scale, pad=5.5 * scale, color="#141414")
            else:
                ax.set_title("")
        else:
            ax.set_title(textwrap.fill(ax.get_title(), width=40), fontsize=8.0 * scale, pad=6)

        for line in ax.lines:
            if line.get_linestyle() != "-.":
                # 保留误差棒帽与连线层级，主曲线统一线宽
                if getattr(line, "_lucidgraph_is_errorbar", False):
                    line.set_linewidth(0.85 * scale)
                else:
                    line.set_linewidth(line_lw)
            line.set_solid_capstyle("round")
            line.set_solid_joinstyle("round")
            if line.get_marker() not in (None, "", "None", " ") and not getattr(line, "_lucidgraph_is_errorbar", False):
                line.set_markersize(marker_sz)
                line.set_markeredgewidth(0.5)
            if chart_type not in XY_TYPES:
                line.set_color(recolor(line.get_color()))

        for patch in ax.patches:
            base = recolor(patch.get_facecolor())
            rgba = colors.to_rgba(base)
            if rgba[3] > 0:
                rgba = (rgba[0], rgba[1], rgba[2], 0.84)
            patch.set_facecolor(rgba)
            patch.set_edgecolor("#262626")
            patch.set_linewidth(0.55)

        heatmap_cmap = "RdBu_r" if cmap_choice == "default" else cmap_choice
        for collection in ax.collections:
            if isinstance(collection, QuadMesh):
                collection.set_cmap(heatmap_cmap)
                collection.set_clim(-1, 1)
                collection.set_edgecolor("white")
                collection.set_linewidth(0.6)
                if len(ax.texts) == collection.get_array().size:
                    norm = collection.norm
                    cm = collection.cmap
                    for text, value in zip(ax.texts, collection.get_array().ravel()):
                        r, g, b, _ = cm(norm(float(value)))
                        luminance = 0.299 * r + 0.587 * g + 0.114 * b
                        text.set_color("white" if luminance < 0.52 else "#141414")
            elif isinstance(collection, PathCollection):
                collection.set_sizes(np.full(len(collection.get_sizes()), (4.0 * scale) ** 2))
                if chart_type not in XY_TYPES and collection.get_array() is None:
                    collection.set_facecolors([recolor(c) for c in collection.get_facecolors()])
                    collection.set_edgecolors("white")
                    collection.set_linewidths(0.45)

        legend = ax.get_legend()
        if legend:
            legend.set_frame_on(legend_frame)
            if legend_frame:
                frame_patch = legend.get_frame()
                frame_patch.set_facecolor("white" if not transparent else (1.0, 1.0, 1.0, 0.78))
                frame_patch.set_edgecolor("#cccccc")
                frame_patch.set_linewidth(0.6)
            legend.get_title().set_fontsize(8.0 * scale)
            for text in legend.get_texts():
                text.set_fontsize(8.0 * scale)
            if chart_type not in XY_TYPES:
                for handle in legend.legend_handles:
                    if isinstance(handle, Line2D):
                        handle.set_color(recolor(handle.get_color()))
                        handle.set_linewidth(line_lw)
                    elif isinstance(handle, Patch):
                        base = recolor(handle.get_facecolor())
                        rgba = colors.to_rgba(base)
                        if rgba[3] > 0:
                            rgba = (rgba[0], rgba[1], rgba[2], 0.84)
                        handle.set_facecolor(rgba)
                        handle.set_edgecolor("#262626")
                        handle.set_linewidth(0.55)
                    elif isinstance(handle, PathCollection):
                        handle.set_facecolors([recolor(c) for c in handle.get_facecolors()])

    for ax in colorbars:
        ax.tick_params(labelsize=8.0 * scale, direction=tick_dir, length=2.6 * scale, width=0.75, colors="#141414", pad=2.2)
        ax._colorbar.outline.set_visible(True)
        ax._colorbar.outline.set_linewidth(0.75)
        ax._colorbar.outline.set_edgecolor("#141414")

    if panel_tag:
        figure.text(0.025, 0.975, panel_tag, fontsize=10.0 * scale, fontweight="bold",
                    color="#141414", ha="left", va="top")

    heading_mm = 0.0
    heading = getattr(figure, "_suptitle", None)
    for text in figure.findobj(Text):
        text.set_fontfamily(FONTS)
        text.set_math_fontfamily("stix" if opts["english_font"] in ("Times New Roman", "Cambria Math") else "dejavusans")
        if text.get_text() != panel_tag:
            text.set_fontweight("normal")
        if text is heading:
            text.set_visible(chart_type not in XY_TYPES)
            caption = textwrap.fill(text.get_text(), width=max(30, int(width_mm / 1.6)))
            text.set_text(caption)
            text.set_fontsize(8.0 * scale)
            text.set_position((.5, .98))
            text.set_ha("center")
            text.set_va("top")
            heading_mm = (caption.count('\n') + 1) * 3.4 * scale + 3.0

    if chart_type in XY_TYPES:
        primary = next((ax for ax in panels if ax not in right_axes), panels[0])
        is_classic_auto = (
            opts["size_preset"] == "auto"
            and opts["font_scale"] == "standard"
            and legend_loc == "auto"
            and not chart_title
            and not panel_tag
        )
        if is_classic_auto:
            extra_mm = height_mm - 70.0
            left_m = 17.0 / width_mm
            right_m = 82.0 / width_mm
            bottom_m = (17.0 + extra_mm) / height_mm
            top_m = (62.0 + extra_mm) / height_mm
            figure.subplots_adjust(left=left_m, right=right_m, bottom=bottom_m, top=top_m)
            if curve_count > 4 and primary.get_legend() is not None:
                primary.get_legend().set_bbox_to_anchor((.5, -(10 / 45)))
            # 仅当在标准布局下实际检测到元素溢出页面时才温和收紧，确保长轴标题也不被切边
            if opts["layout_mode"] == "fixed":
                _auto_fit_xy_margins(figure, panels, right_axes, width_mm, height_mm,
                                     left=left_m, right=right_m, bottom=bottom_m, top=top_m)
        else:
            left_mm = 17.0 * scale
            right_pad_mm = (26.0 if dual else 8.0) * scale
            if legend_loc == "outside_right" and primary.get_legend() is not None:
                right_pad_mm += 24.0 * scale
            bottom_mm = 16.0 * scale
            if ((legend_loc == "auto" and curve_count > 4) or legend_loc == "outside_bottom") and primary.get_legend() is not None:
                bottom_mm += 8.0 + ((curve_count + 1) // 2) * (4.0 * scale)
            top_pad_mm = (12.0 if chart_title else 7.0) * scale
            left_m = min(0.36, left_mm / width_mm)
            right_m = max(left_m + 0.35, 1.0 - right_pad_mm / width_mm)
            bottom_m = min(0.46, bottom_mm / height_mm)
            top_m = max(bottom_m + 0.35, 1.0 - top_pad_mm / height_mm)
            if opts["layout_mode"] == "fixed":
                _auto_fit_xy_margins(figure, panels, right_axes, width_mm, height_mm,
                                     left=left_m, right=right_m, bottom=bottom_m, top=top_m)
            else:
                figure.subplots_adjust(left=left_m, right=right_m, bottom=bottom_m, top=top_m)
    else:
        figure.tight_layout(pad=1.2, w_pad=1.6, h_pad=2.2,
                            rect=(0, 0, 1, max(0.2, 1 - heading_mm / height_mm)))

    return {
        "template": "SCI_90x70" if opts["size_preset"] == "auto" else f"SCI_{opts['size_preset']}",
        "page_mm": [width_mm, height_mm],
        "dpi": opts["dpi"],
        "font_family": FONTS,
        "panels": len(panels) - len(right_axes),
        "major_grid": show_grid,
        "minor_grid": show_minor,
        "dual_y": dual,
        "chinese_font": opts["chinese_font"],
        "english_font": opts["english_font"],
        "palette": opts["palette"],
        "cmap": opts["cmap"],
        "frame_style": frame_style,
        "transparent": transparent,
        "layout_mode": opts["layout_mode"],
        "size_preset": opts["size_preset"],
    }

