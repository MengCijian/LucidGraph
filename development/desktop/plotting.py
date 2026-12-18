"""Run only requested AutoViz plot functions and render explicit XY curves."""
from contextlib import contextmanager
from functools import wraps
import importlib

from .data import InputError
from .scientific_style import (
    COLORS,
    MARKERS,
    SINGLE_SIZE,
    WATERFALL3D_SIZE,
    active_colors,
    waterfall_palette,
)
from .curves import normalize_axis_limits, series_plan
from .fitting import fit_curve, FIT_TYPES
from .style_options import normalize_style

AUTOVIZ_FUNCTIONS = {
    "draw_pair_scatters": "relationships", "draw_scatters": "relationships",
    "draw_distplot": "distribution", "draw_violinplot": "violin",
    "draw_heatmap": "heatmap", "draw_barplots": "category",
    "draw_pivot_tables": "category", "draw_catscatterplots": "category",
    "draw_date_vars": "time_series", "draw_word_clouds": "word_cloud",
}


@contextmanager
def selected_autoviz_plots(requested, state, calls, errors):
    if requested is None:
        yield
        return
    module = importlib.import_module("autoviz.AutoViz_Class")
    originals = {name: getattr(module, name) for name in AUTOVIZ_FUNCTIONS}

    def skip(*args, **kwargs):
        return None

    def enabled(function, family, name):
        @wraps(function)
        def draw(*args, **kwargs):
            previous = state["type"]
            state["type"] = family
            calls.append({"type": family, "function": name})
            try:
                return function(*args, **kwargs)
            except Exception as error:
                errors.append(f"{name}: {error}")
                raise
            finally:
                state["type"] = previous
        return draw

    try:
        for name, family in AUTOVIZ_FUNCTIONS.items():
            setattr(module, name, enabled(originals[name], family, name) if family in requested else skip)
        yield
    finally:
        for name, function in originals.items():
            setattr(module, name, function)


def _resolve_linestyle(chart_type: str, index: int, plan: dict, line_style_mode: str):
    custom = plan.get("linestyle")
    if custom and custom != "auto":
        return custom
    if line_style_mode == "solid":
        return "-"
    if chart_type == "line_scatter":
        return (0, (2.2, 1.8))
    return "-" if index % 2 == 0 else "--"


def draw_xy(frame, request, chart_type, output, state, *, synthetic=False):
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt

    plans = series_plan(frame, request)
    style_opts = normalize_style(request)
    palette_colors = active_colors(style_opts["palette"])
    line_style_mode = style_opts["line_style_mode"]
    legend_loc = style_opts["legend_loc"]
    rasterize = style_opts["rasterize_data"]
    log_x = bool(request.get("log_x"))
    group = request.get("group")

    is_date_x = pd.api.types.is_datetime64_any_dtype(frame[plans[0]["x"]])
    if log_x and is_date_x:
        raise InputError("日期横坐标不能启用 X 轴对数坐标。")

    curves, skipped = [], 0
    for plan in plans:
        x, y = plan["x"], plan["y"]
        yerr_col = plan.get("yerr")
        cols = [x, y]
        if yerr_col:
            cols.append(yerr_col)
        if group:
            cols.append(group)
        data = frame[cols].copy()
        for field in (x, y):
            if field == x and pd.api.types.is_datetime64_any_dtype(data[x]):
                continue
            converted = pd.to_numeric(data[field], errors="coerce")
            if (converted.isna() & data[field].notna()).any():
                raise InputError(f"字段「{field}」需要数值" + ("或日期。" if field == x else "。"))
            data[field] = converted
        if yerr_col:
            converted_err = pd.to_numeric(data[yerr_col], errors="coerce")
            if (converted_err.isna() & data[yerr_col].notna()).any():
                raise InputError(f"误差列「{yerr_col}」需要数值。")
            if (converted_err.dropna() < 0).any():
                raise InputError(f"误差列「{yerr_col}」不能包含负值。")
            data[yerr_col] = converted_err
        valid = data[x].notna() & data[y].notna() & np.isfinite(data[y])
        if not pd.api.types.is_datetime64_any_dtype(data[x]):
            valid &= np.isfinite(data[x])
        skipped += int((~valid).sum())
        if valid.sum() < 2:
            raise InputError(f"曲线「{plan['label']}」至少需要两行有效坐标。")
        if log_x and (data.loc[valid, x] <= 0).any():
            raise InputError("X 轴开启对数坐标时，要求所有有效 X 值大于零。")
        logarithmic = request.get("log_y_right") if plan["axis"] == "right" else request.get("log_y")
        if logarithmic and (data.loc[valid, y] <= 0).any():
            raise InputError(f"{plan['axis'].replace('left','左').replace('right','右')}纵轴的对数坐标要求有效值大于零。")
        # Retain missing-value breaks in lines rather than joining across data gaps.
        data.loc[~valid, y] = np.nan
        if yerr_col:
            data.loc[~valid, yerr_col] = np.nan
        groups = list(data.groupby(group, sort=False, dropna=False)) if group else [(None, data)]
        for label, values in groups:
            if values[y].notna().any():
                curves.append((plan, label, values))
    if len(curves) > 20:
        raise InputError("分组后曲线超过 20 条，请减少 Y 字段或分组数量。")
    figure, axes = plt.subplots(figsize=SINGLE_SIZE)
    axes._lucidgraph_axis_side = "left"
    right = axes.twinx() if any(p["axis"] == "right" for p in plans) else None
    if right is not None:
        right._lucidgraph_axis_side = "right"
    figure._lucidgraph_curve_count = len(curves)
    figure._lucidgraph_major_grid = bool(style_opts["major_grid"])
    figure._lucidgraph_minor_grid = bool(style_opts["minor_grid"])
    fitting_enabled = any(p["fit"] != "none" for p in plans)
    previous = state["type"]
    state["type"] = chart_type
    try:
        for index, (plan, group_label, values) in enumerate(curves):
            x, y = plan["x"], plan["y"]
            yerr_col = plan.get("yerr")
            current = right if plan["axis"] == "right" else axes
            label = plan["label"]
            if group:
                group_label = "未分组" if pd.isna(group_label) else str(group_label)
                label = str(group_label) if len(plans) == 1 else f"{label} · {group_label}"
            if right is not None:
                label += " [右]" if plan["axis"] == "right" else " [左]"
            color = plan.get("color") if (plan.get("color") and not group) else palette_colors[index % len(palette_colors)]
            marker = MARKERS[(index + index // len(palette_colors)) % len(MARKERS)]
            if chart_type in {"line", "line_scatter"}:
                # Preserve acquisition order within each branch; do not sort temperature.
                ls = _resolve_linestyle(chart_type, index, plan, line_style_mode)
                lines = current.plot(
                    values[x],
                    values[y],
                    linewidth=1.25,
                    color=color,
                    label=label,
                    linestyle=ls,
                    marker=marker if chart_type == "line_scatter" else None,
                    markersize=3.8,
                    markerfacecolor=color,
                    markeredgecolor="white" if chart_type == "line_scatter" else color,
                    markeredgewidth=0.5,
                    solid_capstyle="round",
                    solid_joinstyle="round",
                    antialiased=True,
                    rasterized=rasterize,
                )
                if yerr_col:
                    err_mask = values[y].notna() & values[yerr_col].notna()
                    if err_mask.any():
                        eb = current.errorbar(
                            values.loc[err_mask, x],
                            values.loc[err_mask, y],
                            yerr=values.loc[err_mask, yerr_col],
                            fmt="none",
                            ecolor=color,
                            elinewidth=0.85,
                            capsize=2.4,
                            capthick=0.85,
                            alpha=0.85,
                            zorder=3,
                        )
                        for cap in eb[1]:
                            cap._lucidgraph_is_errorbar = True
                            if rasterize:
                                cap.set_rasterized(True)
                        for bar in eb[2]:
                            if rasterize:
                                bar.set_rasterized(True)
            else:
                pts = current.scatter(
                    values[x],
                    values[y],
                    s=4.0 ** 2,
                    marker=marker,
                    color=color,
                    edgecolors="white",
                    linewidths=0.45,
                    alpha=0.88,
                    label=label,
                    rasterized=rasterize,
                )
                if yerr_col:
                    err_mask = values[y].notna() & values[yerr_col].notna()
                    if err_mask.any():
                        eb = current.errorbar(
                            values.loc[err_mask, x],
                            values.loc[err_mask, y],
                            yerr=values.loc[err_mask, yerr_col],
                            fmt="none",
                            ecolor=color,
                            elinewidth=0.85,
                            capsize=2.4,
                            capthick=0.85,
                            alpha=0.82,
                            zorder=2,
                        )
                        for cap in eb[1]:
                            cap._lucidgraph_is_errorbar = True
                            if rasterize:
                                cap.set_rasterized(True)
                        for bar in eb[2]:
                            if rasterize:
                                bar.set_rasterized(True)
            if plan["fit"] != "none":
                if pd.api.types.is_datetime64_any_dtype(values[x]):
                    raise InputError("拟合需要数值横坐标，请先将日期转换为有明确单位的数值。")
                try:
                    fit_x, fit_y, fit_result = fit_curve(values[x], values[y], plan["fit"])
                except InputError as error:
                    raise InputError(f"曲线「{label}」：{error}") from error
                logarithmic = request.get("log_y_right") if plan["axis"] == "right" else request.get("log_y")
                if logarithmic and (fit_y <= 0).any():
                    raise InputError(f"曲线「{label}」的拟合结果包含非正值，不能显示在对数纵轴上。")
                fit_label = f"{label} · {FIT_TYPES[plan['fit']]}拟合"
                current.plot(
                    fit_x,
                    fit_y,
                    color=color,
                    linestyle="-.",
                    linewidth=1.15,
                    alpha=0.92,
                    dash_capstyle="round",
                    label=fit_label,
                    zorder=4,
                    rasterized=rasterize,
                )
                state.setdefault("fits", []).append({**fit_result, "curve": label, "axis": plan["axis"], "chart_type": chart_type})
        axis_labels = request.get("axis_labels") or {}
        axes.set_xlabel(axis_labels.get("x") or " / ".join(dict.fromkeys(p["x"] for p in plans)))
        for side, current in (("left", axes), ("right", right)):
            if current is not None:
                current.set_ylabel(axis_labels.get(side) or " / ".join(dict.fromkeys(p["y"] for p in plans if p["axis"] == side)))
        if log_x:
            axes.set_xscale("log")
        if request.get("log_y"):
            axes.set_yscale("log")
        if right is not None and request.get("log_y_right"):
            right.set_yscale("log")
        limits = normalize_axis_limits(
            request,
            log_x=log_x,
            log_y=bool(request.get("log_y")),
            log_y_right=bool(request.get("log_y_right")),
            is_date_x=is_date_x,
        )
        if "x" in limits:
            axes.set_xlim(left=limits["x"].get("min"), right=limits["x"].get("max"))
        if "left" in limits:
            axes.set_ylim(bottom=limits["left"].get("min"), top=limits["left"].get("max"))
        if right is not None and "right" in limits:
            right.set_ylim(bottom=limits["right"].get("min"), top=limits["right"].get("max"))
        if legend_loc != "none" and (group or len(plans) > 1 or fitting_enabled or legend_loc != "auto"):
            handles, labels = axes.get_legend_handles_labels()
            if right is not None:
                extra_handles, extra_labels = right.get_legend_handles_labels()
                handles += extra_handles
                labels += extra_labels
            if labels:
                figure._lucidgraph_legend_count = len(labels)
                if legend_loc == "outside_right":
                    axes.legend(
                        handles, labels, frameon=style_opts["legend_frame"], loc="upper left",
                        bbox_to_anchor=(1.03, 1.0), ncol=1,
                        handlelength=1.8, handletextpad=0.5, labelspacing=0.35,
                    )
                elif legend_loc == "outside_bottom" or (legend_loc == "auto" and len(labels) > 4):
                    axes.legend(
                        handles, labels, frameon=style_opts["legend_frame"], loc="upper center",
                        bbox_to_anchor=(.5, -.28 if legend_loc == "outside_bottom" else -.30), ncol=2,
                        handlelength=1.8, handletextpad=0.5, labelspacing=0.35, columnspacing=1.0,
                    )
                else:
                    loc_arg = "best" if legend_loc == "auto" else legend_loc
                    axes.legend(
                        handles, labels, frameon=style_opts["legend_frame"], loc=loc_arg,
                        handlelength=1.8, handletextpad=0.5, labelspacing=0.32,
                    )
        filename = output / {"line": "XY_Line.png", "scatter": "XY_Scatter.png",
                             "line_scatter": "XY_LineScatter.png"}[chart_type]
        figure.savefig(filename)
    finally:
        state["type"] = previous
        plt.close(figure)
    return skipped


def _format_log10_tick(value, _pos):
    rounded = round(value)
    if abs(value - rounded) < 1e-6:
        return f"$10^{{{int(rounded)}}}$"
    return f"{10 ** value:.2g}"


def _extract_unit_from_labels(labels: list[str], axis_title: str) -> tuple[list[str], str]:
    """若所有切片标签都为「数值 + 相同单位」，将单位提升至轴标题、刻度仅保留纯数值。"""
    import re
    pattern = re.compile(r"^\s*([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*([^\d\s].*?)\s*$")
    cleaned_nums = []
    units = set()
    for text in labels:
        match = pattern.match(str(text))
        if not match:
            cleaned_nums = []
            break
        cleaned_nums.append(match.group(1))
        units.add(match.group(2).strip())
    if cleaned_nums and len(units) == 1:
        unit = next(iter(units))
        if unit and unit not in axis_title:
            axis_title = f"{axis_title} ({unit})"
        return cleaned_nums, axis_title
    # 若为纯数字字符串（如 "300.0"），美化为干净数字（"300"）
    pretty = []
    for text in labels:
        s = str(text).strip()
        try:
            v = float(s)
            pretty.append(f"{int(v)}" if v.is_integer() else f"{v:g}")
        except ValueError:
            pretty.append(s)
    return pretty, axis_title


def draw_waterfall3d(frame, request, output, state, *, synthetic=False):
    """绘制 SCI 科研风格 3D 瀑布图（三轴标题带单位、刻度纯数字精准对齐、学术渐变色谱与前景渐进透明）。"""
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from matplotlib import colors as mpl_colors
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    plans = series_plan(frame, request)
    style_opts = normalize_style(request)
    rasterize = style_opts["rasterize_data"]
    group = request.get("group")
    if pd.api.types.is_datetime64_any_dtype(frame[plans[0]["x"]]):
        raise InputError("3D瀑布图需要数值横坐标，请先选择数值类型的 X 字段。")
    log_x = bool(request.get("log_x"))
    logarithmic = bool(request.get("log_y"))

    curves, skipped = [], 0
    for plan in plans:
        x, y = plan["x"], plan["y"]
        data = frame[[x, y] + ([group] if group else [])].copy()
        for field in (x, y):
            converted = pd.to_numeric(data[field], errors="coerce")
            if (converted.isna() & data[field].notna()).any():
                raise InputError(f"3D瀑布图字段「{field}」需要数值。")
            data[field] = converted
        valid = data[x].notna() & data[y].notna() & np.isfinite(data[x]) & np.isfinite(data[y])
        skipped += int((~valid).sum())
        if valid.sum() < 2:
            raise InputError(f"曲线「{plan['label']}」至少需要两行有效坐标。")
        if log_x and (data.loc[valid, x] <= 0).any():
            raise InputError("3D瀑布图开启 X 轴对数坐标时，要求所有有效 X 值大于零。")
        if logarithmic and (data.loc[valid, y] <= 0).any():
            raise InputError("3D瀑布图开启对数坐标时，要求所有有效 Y 值大于零。")
        data.loc[~valid, y] = np.nan
        groups = list(data.groupby(group, sort=False, dropna=False)) if group else [(None, data)]
        for label, values in groups:
            if values[y].notna().any():
                curves.append((plan, label, values))
    if len(curves) > 20:
        raise InputError("分组后曲线超过 20 条，请减少 Y 字段或分组数量。")

    limits = normalize_axis_limits(
        request,
        log_x=log_x,
        log_y=logarithmic,
        log_y_right=False,
        is_date_x=False,
    )

    all_x, all_z = [], []
    slice_data = []
    for index, (plan, group_label, values) in enumerate(curves):
        x_col, y_col = plan["x"], plan["y"]
        x_raw = values[x_col].to_numpy(dtype=float)
        y_arr = values[y_col].to_numpy(dtype=float)
        valid_mask = np.isfinite(x_raw) & np.isfinite(y_arr)
        x_plot = np.full_like(x_raw, np.nan, dtype=float)
        x_plot[valid_mask] = np.log10(x_raw[valid_mask]) if log_x else x_raw[valid_mask]
        z_arr = np.full_like(y_arr, np.nan, dtype=float)
        z_arr[valid_mask] = np.log10(y_arr[valid_mask]) if logarithmic else y_arr[valid_mask]
        all_x.append(x_plot[valid_mask])
        all_z.append(z_arr[valid_mask])
        label = plan["label"]
        if group:
            g_text = "未分组" if pd.isna(group_label) else str(group_label)
            label = g_text if len(plans) == 1 else f"{label} · {g_text}"
        slice_data.append((index, plan, label, x_raw, x_plot, y_arr, z_arr))

    x_concat = np.concatenate(all_x)
    z_concat = np.concatenate(all_z)
    x_min_data, x_max_data = float(np.min(x_concat)), float(np.max(x_concat))
    z_min_data, z_max_data = float(np.min(z_concat)), float(np.max(z_concat))
    z_span = max(z_max_data - z_min_data, 1e-6)
    z_base = 0.0 if (not logarithmic and z_min_data >= 0 and z_min_data <= 0.15 * z_max_data) else (z_min_data - 0.04 * z_span)
    if "left" in limits and "min" in limits["left"]:
        lim_min = limits["left"]["min"]
        z_base = float(np.log10(lim_min)) if logarithmic else float(lim_min)

    figure = plt.figure(figsize=WATERFALL3D_SIZE)
    ax = figure.add_subplot(111, projection="3d")
    figure._lucidgraph_curve_count = len(slice_data)
    figure._lucidgraph_major_grid = bool(style_opts["major_grid"])
    figure._lucidgraph_minor_grid = bool(style_opts["minor_grid"])

    previous = state["type"]
    state["type"] = "waterfall3d"
    try:
        n_slices = len(slice_data)
        palette = waterfall_palette(n_slices, style_opts["cmap"])
        raw_labels = [item[2] for item in slice_data]
        # 曲线粗细随层数自适应微调（遵循 SCI 3D 瀑布图精细线条规范）
        line_width = 1.05 if n_slices <= 6 else (0.92 if n_slices <= 12 else 0.80)
        base_fill_alpha = float(style_opts["waterfall_fill_alpha"])

        # 按视角从后向前绘制，确保前后层叠与前景半透明透视自然无遮挡穿帮
        for index, plan, label, x_raw, x_arr, y_arr, z_arr in reversed(slice_data):
            color = palette[index]
            # 前方曲线（index 较小）采用适度半透明，避免遮挡后方特征峰；后方曲线更凝实
            depth_ratio = (index / (n_slices - 1)) if n_slices > 1 else 1.0
            line_alpha = 0.72 + 0.26 * depth_ratio
            fill_alpha = max(0.0, min(0.90, base_fill_alpha * (0.72 + 0.56 * depth_ratio)))
            rgba_fill = mpl_colors.to_rgba(color, alpha=fill_alpha)
            rgba_edge = mpl_colors.to_rgba(color, alpha=line_alpha)
            y_const = np.full_like(x_arr, float(index), dtype=float)
            zorder_base = (n_slices - index) * 4

            finite = np.isfinite(x_arr) & np.isfinite(z_arr)
            start = None
            first_ok = int(np.argmax(finite))
            for pos in range(len(x_arr) + 1):
                is_ok = pos < len(x_arr) and finite[pos]
                if is_ok and start is None:
                    start = pos
                elif not is_ok and start is not None:
                    seg_x = x_arr[start:pos]
                    seg_z = z_arr[start:pos]
                    seg_y = y_const[start:pos]
                    if len(seg_x) >= 2 and fill_alpha > 1e-4:
                        verts = (
                            [(float(seg_x[0]), float(index), float(z_base))]
                            + [(float(xv), float(index), float(zv)) for xv, zv in zip(seg_x, seg_z)]
                            + [(float(seg_x[-1]), float(index), float(z_base))]
                        )
                        poly = Poly3DCollection(
                            [verts],
                            facecolors=[rgba_fill],
                            edgecolors="none",
                            zorder=zorder_base,
                        )
                        if rasterize:
                            poly.set_rasterized(True)
                        ax.add_collection3d(poly)
                    ax.plot(
                        seg_x,
                        seg_y,
                        seg_z,
                        color=rgba_edge,
                        linewidth=line_width,
                        solid_capstyle="round",
                        solid_joinstyle="round",
                        antialiased=True,
                        label=label if start == first_ok else "_nolegend_",
                        zorder=zorder_base + 1,
                        rasterized=rasterize,
                    )
                    start = None

            if plan["fit"] != "none":
                try:
                    fit_x, fit_y, fit_result = fit_curve(x_raw, y_arr, plan["fit"])
                except InputError as error:
                    raise InputError(f"曲线「{label}」：{error}") from error
                if log_x and (fit_x <= 0).any():
                    raise InputError(f"曲线「{label}」的拟合结果包含非正 X 值，不能显示在对数横轴上。")
                if logarithmic and (fit_y <= 0).any():
                    raise InputError(f"曲线「{label}」的拟合结果包含非正值，不能显示在对数纵轴上。")
                fit_x_plot = np.log10(fit_x) if log_x else fit_x
                fit_z = np.log10(fit_y) if logarithmic else fit_y
                fit_label = f"{label} · {FIT_TYPES[plan['fit']]}拟合"
                ax.plot(
                    fit_x_plot,
                    np.full_like(fit_x_plot, float(index), dtype=float),
                    fit_z,
                    color=color,
                    alpha=min(1.0, line_alpha + 0.08),
                    linestyle="-.",
                    linewidth=max(0.85, line_width - 0.1),
                    dash_capstyle="round",
                    label=fit_label,
                    zorder=zorder_base + 2,
                    rasterized=rasterize,
                )
                state.setdefault("fits", []).append({
                    **fit_result,
                    "curve": label,
                    "axis": "left",
                    "chart_type": "waterfall3d",
                })

        axis_labels = request.get("axis_labels") or {}
        x_title = axis_labels.get("x") or " / ".join(dict.fromkeys(p["x"] for p in plans))
        z_title = axis_labels.get("left") or " / ".join(dict.fromkeys(p["y"] for p in plans))
        y_title_base = group if group else "序列 (Index)"
        tick_labels, y_title = _extract_unit_from_labels(raw_labels, y_title_base)

        # 紧致三轴标题与刻度的距离（与 scientific_style.apply 保持一致）
        ax.set_xlabel(x_title, labelpad=-4.2)
        ax.set_ylabel(y_title, labelpad=-4.0)
        ax.set_zlabel(z_title, labelpad=-2.8)

        y_positions = np.arange(n_slices, dtype=float)
        if n_slices <= 8:
            ax.set_yticks(y_positions)
            ax.set_yticklabels(tick_labels)
        else:
            step = max(1, (n_slices + 5) // 6)
            ticks = y_positions[::step]
            ax.set_yticks(ticks)
            ax.set_yticklabels([tick_labels[int(t)] for t in ticks])
        ax.set_ylim(-0.35, max(0.35, n_slices - 0.65))

        x_low = x_min_data
        x_high = x_max_data
        if "x" in limits:
            if "min" in limits["x"]:
                v = limits["x"]["min"]
                x_low = float(np.log10(v)) if log_x else float(v)
            if "max" in limits["x"]:
                v = limits["x"]["max"]
                x_high = float(np.log10(v)) if log_x else float(v)
        ax.set_xlim(x_low, x_high)
        if log_x and (x_high - x_low) >= 1.2:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        else:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        if log_x:
            ax.xaxis.set_major_formatter(FuncFormatter(_format_log10_tick))

        z_low = z_base
        z_high = z_max_data + 0.08 * z_span
        if "left" in limits:
            if "min" in limits["left"]:
                v = limits["left"]["min"]
                z_low = float(np.log10(v)) if logarithmic else float(v)
            if "max" in limits["left"]:
                v = limits["left"]["max"]
                z_high = float(np.log10(v)) if logarithmic else float(v)
        ax.set_zlim(z_low, z_high)
        if logarithmic and (z_high - z_low) >= 1.2:
            ax.zaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        else:
            ax.zaxis.set_major_locator(MaxNLocator(nbins=5))
        if logarithmic:
            ax.zaxis.set_major_formatter(FuncFormatter(_format_log10_tick))

        ax.view_init(elev=style_opts["waterfall_elev"], azim=style_opts["waterfall_azim"])
        ax.set_box_aspect((1.35, 1.0, 0.80))

        filename = output / "XY_Waterfall3D.png"
        figure.savefig(filename)
    finally:
        state["type"] = previous
        plt.close(figure)
    return skipped

