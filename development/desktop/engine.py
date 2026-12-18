"""Worker-only AutoViz integration. No UI imports, no upstream modifications."""
from pathlib import Path
import hashlib
import importlib.metadata
import json
import os
import socket
import time
import traceback
import sys

from .data import InputError, load_table
from .paths import prepare_runtime, resource_root, app_root
from .chart_types import CHART_TYPES, XY_TYPES, validate_choices
from .plotting import selected_autoviz_plots, draw_xy, draw_waterfall3d
from . import scientific_style
from .curves import series_plan
from .style_options import normalize_style


def _install_optional_autoviz_stubs() -> None:
    """为精简打包环境中已排除的可选重型依赖提供轻量占位，仅在真实包缺失时生效。"""
    import importlib.util
    import types

    def _missing(name: str) -> bool:
        if name in sys.modules:
            return False
        try:
            return importlib.util.find_spec(name) is None
        except (ImportError, ValueError):
            return True

    def _ensure_module(name: str, attrs: dict | None = None, *, is_package: bool = False):
        module = sys.modules.get(name)
        if module is None:
            module = types.ModuleType(name)
            if is_package:
                module.__path__ = []
            sys.modules[name] = module
            if "." in name:
                parent_name, child = name.rsplit(".", 1)
                parent = _ensure_module(parent_name, is_package=True)
                setattr(parent, child, module)
        for key, value in (attrs or {}).items():
            setattr(module, key, value)
        return module

    def _noop(*args, **kwargs):
        return None

    class _UnavailableStub:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("当前精简运行版未包含此可选依赖。")

    if _missing("IPython"):
        _ensure_module("IPython", {"get_ipython": _noop}, is_package=True)
        _ensure_module("IPython.display", {"display": _noop})
    if _missing("holoviews"):
        _ensure_module("holoviews", is_package=True)
        _ensure_module("holoviews.ipython", {"display": _noop})
    if _missing("xgboost"):
        _ensure_module("xgboost", {"XGBClassifier": _UnavailableStub, "XGBRegressor": _UnavailableStub}, is_package=True)
    if _missing("emoji"):
        _ensure_module("emoji", {"replace_emoji": lambda text, replace="": text, "is_emoji": lambda _c: False}, is_package=True)
    if _missing("wordcloud"):
        _ensure_module("wordcloud", {"WordCloud": _UnavailableStub, "STOPWORDS": set()}, is_package=True)
    if _missing("textblob"):
        _ensure_module("textblob", {"TextBlob": _UnavailableStub}, is_package=True)
    if _missing("nltk"):
        _ensure_module("nltk", {"download": lambda *args, **kwargs: False}, is_package=True)


def write_json(path: Path, payload: dict) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    temporary.replace(path)


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_job(request: dict, job_dir: Path) -> dict:
    job_dir.mkdir(parents=True, exist_ok=True)
    status_path = job_dir / "status.json"
    started = time.monotonic()
    notes = []

    def status(message: str, state: str = "running", **extra):
        write_json(status_path, {"state": state, "message": message, **extra})

    status("正在读取数据")
    try:
        prepare_runtime()
        # The plotting worker is deliberately offline, including transitive libraries.
        # It cannot fetch NLP corpora or start a local plotting server.
        def no_connection(*args, **kwargs):
            raise OSError("LucidGraph 绘图进程处于离线模式。")
        socket.socket.connect = no_connection
        socket.socket.connect_ex = no_connection
        source = Path(request["source"]).resolve()
        frame, details = load_table(str(source), request.get("sheet", 0))
        original_hash = file_hash(source)
        synthetic = False
        demo_metadata = app_root() / "samples" / "VO2_热滞回线_模拟.json"
        if not demo_metadata.is_file():
            demo_metadata = resource_root() / "assets" / "vo2_sample.json"
        if demo_metadata.is_file():
            demo = json.loads(demo_metadata.read_text(encoding="utf-8"))
            synthetic = original_hash == demo.get("data_sha256")
        details["synthetic_data"] = synthetic
        if synthetic:
            notes.append("当前使用 VO₂ 模拟示例，不是真实测量数据。")
        if details["inferred_dates"]:
            notes.append("在工作副本中按 ISO 格式识别日期列：" + "、".join(details["inferred_dates"]))
        selected = request.get("columns") or list(frame.columns)
        if any(column not in frame.columns for column in selected):
            raise InputError("选中的字段已不在文件中，请重新导入数据。")
        if len(selected) > 30:
            raise InputError("每次最多选择 30 列进行自动分析。")
        frame = frame.loc[:, selected].copy(deep=True)
        requested_types = validate_choices(frame, request.get("chart_types"))
        style_options = normalize_style(request)
        normalized_series = series_plan(frame, request) if set(requested_types or []) & XY_TYPES else None
        if len(frame) < 5:
            raise InputError("自动分析至少需要 5 行数据。")
        if not any(frame[column].nunique(dropna=True) > 1 for column in frame):
            raise InputError("所选字段全部为空或只有单一值，无法生成有效统计图。")
        target = request.get("target") or ""
        if target and target not in frame.columns:
            raise InputError("目标列必须包含在选中的分析字段中。")
        limit = int(request.get("max_rows", 10000))
        if not 5 <= limit <= 200000:
            raise InputError("分析行数上限必须介于 5 和 200000 之间。")
        if len(frame) > limit:
            frame = frame.sample(n=limit, random_state=42).sort_index().copy()
            notes.append(f"从 {details['rows']:,} 行中固定随机抽取 {limit:,} 行分析（随机种子 42）。")
        long_text = []
        for column in frame.select_dtypes(include=["object", "string"]):
            values = frame[column].dropna().astype(str)
            if len(values) and values.str.len().mean() > 50:
                long_text.append(column)
        if long_text:
            raise InputError("当前离线验证版不分析长文本，请取消选择这些列：" + "、".join(long_text))
        details.update(selected_columns=selected, analyzed_rows=len(frame), target=target or None,
                       chart_types=requested_types, x=request.get("x"), y=request.get("y"),
                       group=request.get("group"), log_x=bool(request.get("log_x")),
                       log_y=bool(request.get("log_y")),
                       series=normalized_series, log_y_right=bool(request.get("log_y_right")),
                       **style_options, axis_labels=request.get("axis_labels") or {},
                       axis_limits=request.get("axis_limits") or {})
        status("正在准备绘图")
        _install_optional_autoviz_stubs()
        from autoviz import AutoViz_Class
        import matplotlib
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt
        import warnings
        font = resource_root() / "assets" / "NotoSansCJKsc-Regular.otf"
        notes.extend(scientific_style.configure(font, style_options))
        output = job_dir / "charts"
        output.mkdir(exist_ok=True)
        original_savefig = Figure.savefig
        exported = []
        export_errors = []
        plot_errors = []
        autoviz_draw_calls = []
        plot_state = {"type": "automatic", "fits": []}
        eps_alpha_noted = [False]
        selected_formats = list(style_options["export_formats"])
        tight_layout_export = style_options["layout_mode"] == "tight"
        export_dpi = style_options["dpi"]
        export_transparent = style_options["transparent"]

        def _save_extra_format(figure, base_png: Path, fmt: str, base_kwargs: dict) -> Path:
            suffix = ".jpg" if fmt == "jpg" else f".{fmt}"
            target_path = base_png.with_suffix(suffix)
            save_args = dict(base_kwargs)
            save_args.pop("format", None)
            save_args.pop("pil_kwargs", None)
            if fmt == "svg":
                original_savefig(figure, target_path, format="svg", **save_args)
            elif fmt == "pdf":
                original_savefig(figure, target_path, format="pdf", **save_args)
            elif fmt == "tiff":
                original_savefig(
                    figure, target_path, format="tiff",
                    pil_kwargs={"compression": "tiff_lzw"}, **save_args
                )
            elif fmt == "jpg":
                save_args["transparent"] = False
                save_args["facecolor"] = "white"
                original_savefig(
                    figure, target_path, format="jpeg",
                    pil_kwargs={"quality": 95}, **save_args
                )
            elif fmt == "eps":
                import logging
                save_args["transparent"] = False
                save_args["facecolor"] = "white"
                ps_records = []

                class _PSWarnHandler(logging.Handler):
                    def emit(self, record):
                        ps_records.append(record.getMessage())

                ps_logger = logging.getLogger("matplotlib.backends.backend_ps")
                handler = _PSWarnHandler(level=logging.WARNING)
                ps_logger.addHandler(handler)
                try:
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        original_savefig(figure, target_path, format="eps", **save_args)
                finally:
                    ps_logger.removeHandler(handler)
                has_alpha_msg = any("transparency" in msg.lower() for msg in ps_records) or any(
                    "transparency" in str(w.message).lower() for w in caught
                )
                if not eps_alpha_noted[0] and (has_alpha_msg or export_transparent):
                    eps_alpha_noted[0] = True
                    notes.append("EPS 格式不支持半透明通道，半透明区域已按不透明方式导出；如需保留透明度建议使用 PDF 或 SVG。")
            return target_path

        def savefig(figure, filename, *args, **kwargs):
            try:
                style = scientific_style.apply(
                    figure,
                    plot_state["type"],
                    synthetic=synthetic,
                    major_grid=style_options["major_grid"],
                    minor_grid=style_options["minor_grid"],
                    style_options=style_options,
                )
                common_kwargs = dict(kwargs)
                common_kwargs.update(
                    bbox_inches="tight" if tight_layout_export else None,
                    dpi=export_dpi,
                    facecolor="none" if export_transparent else "white",
                    transparent=export_transparent,
                )
                if tight_layout_export:
                    common_kwargs.setdefault("pad_inches", 0.04)
                # 始终生成 PNG 作为画廊预览与剪贴板高清原图
                value = original_savefig(figure, filename, *args, **common_kwargs)
                if isinstance(filename, (str, os.PathLike)) and Path(filename).suffix.lower() == ".png":
                    png = Path(filename)
                    fmt_files = {"png": str(png.resolve())}
                    for fmt in selected_formats:
                        if fmt == "png":
                            continue
                        out_path = _save_extra_format(figure, png, fmt, common_kwargs)
                        fmt_files[fmt] = str(out_path.resolve())
                    exported.append({
                        "path": str(png.resolve()),
                        "type": plot_state["type"],
                        "style": style,
                        "formats": fmt_files,
                    })
                    status(f"正在绘图，已保存 {len(exported)} 张图", exported=len(exported))
                return value
            except Exception as error:
                export_errors.append(str(error))
                traceback.print_exc()
                raise

        Figure.savefig = savefig
        previous_dir = Path.cwd()
        import nltk
        original_download = nltk.download
        try:
            os.chdir(job_dir)
            nltk.download = lambda *args, **kwargs: False
            status("正在自动分析并绘图")
            with selected_autoviz_plots(requested_types, plot_state, autoviz_draw_calls, plot_errors):
                AutoViz_Class().AutoViz("", dfte=frame.copy(deep=True), depVar=target, verbose=2, chart_format="png",
                                       max_rows_analyzed=limit, max_cols_analyzed=30, save_plot_dir=str(output))
            if plot_errors:
                raise RuntimeError("所选图表绘制失败：" + plot_errors[0])
            for kind in requested_types or []:
                if kind == "waterfall3d":
                    skipped = draw_waterfall3d(frame, request, output, plot_state, synthetic=synthetic)
                    if skipped:
                        notes.append(f"{CHART_TYPES[kind]}共 {skipped} 个无效坐标点，按各曲线分别计数；线段在缺失处断开。")
                elif kind in XY_TYPES:
                    skipped = draw_xy(frame, request, kind, output, plot_state, synthetic=synthetic)
                    if skipped:
                        notes.append(f"{CHART_TYPES[kind]}共 {skipped} 个无效坐标点，按各曲线分别计数；线段在缺失处断开。")
        finally:
            nltk.download = original_download
            Figure.savefig = original_savefig
            plt.close("all")
            os.chdir(previous_dir)
        if export_errors:
            raise RuntimeError("图表导出未完整成功：" + export_errors[0])
        charts = []
        exports = {item["path"]: item for item in exported}
        for png in sorted(output.rglob("*.png")):
            if png.stat().st_size:
                svg = png.with_suffix(".svg")
                record = exports.get(str(png.resolve()), {})
                kind = record.get("type", "automatic")
                title = CHART_TYPES[kind] if kind in XY_TYPES else png.stem.replace("_", " ")
                rel_formats = {}
                for fmt, abs_file in (record.get("formats") or {"png": str(png.resolve())}).items():
                    p = Path(abs_file)
                    if p.is_file() and p.stat().st_size:
                        rel_formats[fmt] = str(p.relative_to(job_dir))
                charts.append({
                    "title": title,
                    "type": kind,
                    "style": record.get("style"),
                    "png": str(png.relative_to(job_dir)),
                    "svg": rel_formats.get("svg") or (str(svg.relative_to(job_dir)) if svg.exists() else None),
                    "formats": rel_formats,
                    "selected_formats": selected_formats,
                })
        if not charts:
            raise RuntimeError("AutoViz 未生成图表。请检查字段类型，或查看本次任务日志。")
        for fmt in selected_formats:
            if any(fmt not in chart["formats"] for chart in charts):
                raise RuntimeError(f"存在图表未成功生成 {fmt.upper()} 文件，请查看任务日志。")
        if requested_types is not None:
            missing = set(requested_types) - {chart["type"] for chart in charts}
            if missing:
                raise RuntimeError("所选图表未能生成：" + "、".join(CHART_TYPES[key] for key in sorted(missing)))
        if file_hash(source) != original_hash:
            raise RuntimeError("任务期间原始文件发生变化，请重新导入后再试。")
        result = {"state": "success", "engine": "AutoViz", "engine_version": importlib.metadata.version("autoviz"),
                  "source_sha256": original_hash, "input": details, "notes": notes,
                  "autoviz_draw_calls": autoviz_draw_calls,
                  "fits":plot_state["fits"],
                  "charts": charts, "seconds": round(time.monotonic() - started, 2),
                  "runtime": {"frozen": bool(getattr(sys, "frozen", False)), "executable": sys.executable,
                              "prefix": sys.prefix, "sys_path": sys.path,
                              "autoviz_origin": str(sys.modules["autoviz"].__file__),
                              "pandas_origin": str(sys.modules["pandas"].__file__),
                              "matplotlib_origin": str(matplotlib.__file__)}}
        write_json(job_dir / "result.json", result)
        status(f"完成：生成 {len(charts)} 张图", "success", charts=len(charts))
        return result
    except BaseException as error:
        traceback.print_exc()
        result = {"state": "error", "message": str(error), "notes": notes,
                  "seconds": round(time.monotonic() - started, 2)}
        write_json(job_dir / "result.json", result)
        status(str(error), "error")
        return result


def worker(request_file: str) -> int:
    request_path = Path(request_file).resolve()
    with (request_path.parent / "worker.log").open("w", encoding="utf-8", buffering=1) as log:
        import contextlib
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            try:
                request = json.loads(request_path.read_text(encoding="utf-8"))
                result = run_job(request, request_path.parent)
                return 0 if result["state"] == "success" else 1
            except BaseException:
                traceback.print_exc()
                return 1
