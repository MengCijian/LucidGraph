"""Shared, explicit chart choices for the UI and worker protocol."""
from .data import InputError

CHART_TYPES = {
    "line": "折线图",
    "scatter": "散点图",
    "line_scatter": "点线图",
    "waterfall3d": "3D瀑布图",
    "distribution": "分布图",
    "heatmap": "相关性热力图",
}
XY_TYPES = {"line", "scatter", "line_scatter", "waterfall3d"}


def availability(frame) -> dict[str, bool]:
    numeric = len(frame.select_dtypes(include="number").columns)
    dates = len(frame.select_dtypes(include=["datetime", "datetimetz"]).columns)
    categorical = len(frame.columns) - numeric - dates
    xy = numeric >= 2 or (numeric >= 1 and dates >= 1)
    return {
        "line": xy,
        "scatter": xy,
        "line_scatter": xy,
        "waterfall3d": numeric >= 2,
        "distribution": numeric + categorical > 0,
        "heatmap": numeric >= 2,
    }


def validate_choices(frame, requested):
    if requested is None:
        return None  # Compatibility with pre-selector command-line requests.
    if not isinstance(requested, list) or not requested:
        raise InputError("请至少勾选一种图表类型。")
    if len(set(requested)) != len(requested) or any(key not in CHART_TYPES for key in requested):
        raise InputError("图表类型无效，请重新选择。")
    enabled = availability(frame)
    for key in requested:
        if not enabled[key]:
            raise InputError(f"当前字段不满足「{CHART_TYPES[key]}」的数据要求。")
    return list(requested)
