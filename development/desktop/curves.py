"""Shared validation for one coordinate system with multiple curves/axes."""
import math
import re
from .data import InputError
from .fitting import FIT_TYPES
from .style_options import CURVE_LINESTYLES

AXIS_TITLES = {"x": "X 轴", "left": "左 Y 轴", "right": "右 Y 轴"}
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def normalize_axis_limits(request, *, log_x=False, log_y=False, log_y_right=False, is_date_x=False):
    """解析并校验可选的坐标轴显示范围（留空则自动缩放）。"""
    raw = request.get("axis_limits") or {}
    if not isinstance(raw, dict):
        raise InputError("坐标轴范围配置无效。")
    cleaned = {}
    for axis_key, title in AXIS_TITLES.items():
        pair = raw.get(axis_key)
        if not pair:
            continue
        if not isinstance(pair, dict):
            raise InputError(f"{title}范围配置无效。")
        bounds = {}
        for bound_key, label in (("min", "最小值"), ("max", "最大值")):
            val = pair.get(bound_key)
            if val is None or (isinstance(val, str) and not val.strip()):
                continue
            try:
                num = float(val)
            except (TypeError, ValueError) as error:
                raise InputError(f"{title}{label}必须为有效数字。") from error
            if not math.isfinite(num):
                raise InputError(f"{title}{label}必须为有限数值。")
            bounds[bound_key] = num
        if not bounds:
            continue
        if axis_key == "x" and is_date_x:
            raise InputError("日期横坐标暂不支持手动输入数值范围，请留空以自动缩放。")
        if "min" in bounds and "max" in bounds and bounds["min"] >= bounds["max"]:
            raise InputError(f"{title}最小值必须小于最大值。")
        if axis_key == "x" and log_x and any(v <= 0 for v in bounds.values()):
            raise InputError("X 轴开启对数坐标时，坐标范围必须大于零。")
        if axis_key == "left" and log_y and any(v <= 0 for v in bounds.values()):
            raise InputError("左 Y 轴开启对数坐标时，坐标范围必须大于零。")
        if axis_key == "right" and log_y_right and any(v <= 0 for v in bounds.values()):
            raise InputError("右 Y 轴开启对数坐标时，坐标范围必须大于零。")
        cleaned[axis_key] = bounds
    return cleaned


def series_plan(frame, request):
    raw = request.get("series")
    if raw is None:
        raw = [{"x": request.get("x"), "y": request.get("y"), "axis": "left"}]
    if not isinstance(raw, list) or not 1 <= len(raw) <= 20:
        raise InputError("请设置 1～20 条曲线。")
    group = request.get("group")
    plans, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            raise InputError("曲线设置无效。")
        x, y, side = item.get("x"), item.get("y"), item.get("axis", "left")
        if side not in ("left", "right") or not x or not y or x == y or x not in frame or y not in frame:
            raise InputError("请选择不同且已勾选的 X、Y 字段及有效纵轴。")
        if group and (group not in frame or group in (x, y)):
            raise InputError("分组字段必须独立于每条曲线的横、纵坐标，并包含在分析字段中。")
        key = x, y, side
        if key in seen:
            raise InputError("曲线设置重复，请删除重复项。")
        seen.add(key)
        fit = item.get("fit", request.get("fit", "none"))
        if fit not in FIT_TYPES:
            raise InputError("拟合类型无效，请重新选择。")
        yerr = str(item.get("yerr") or "").strip()
        if yerr:
            if yerr not in frame or yerr in (x, y) or (group and yerr == group):
                raise InputError(f"误差列「{yerr}」必须已勾选且独立于 X、Y 及分组字段。")
        color = str(item.get("color") or "").strip()
        if color and not _HEX_COLOR_RE.match(color):
            raise InputError(f"曲线颜色格式无效：{color}。")
        linestyle = str(item.get("linestyle") or "auto").strip()
        if linestyle not in CURVE_LINESTYLES:
            raise InputError("曲线线型无效，请重新选择。")
        plan = {
            "x": x,
            "y": y,
            "axis": side,
            "label": str(item.get("label") or y).strip() or y,
            "fit": fit,
        }
        if yerr:
            plan["yerr"] = yerr
        if color:
            plan["color"] = color
        if linestyle != "auto":
            plan["linestyle"] = linestyle
        plans.append(plan)
    if not any(p["axis"] == "left" for p in plans):
        raise InputError("请至少将一条曲线设为左纵轴。")
    import pandas as pd
    date_axes = [pd.api.types.is_datetime64_any_dtype(frame[p["x"]]) for p in plans]
    if any(date_axes) and not all(date_axes):
        raise InputError("同一坐标系的横坐标不能混用日期和普通数值。")
    return plans
