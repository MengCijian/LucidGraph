# Build in the pinned Windows x64 Python 3.11 environment.
from pathlib import Path
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

root = Path(SPECPATH)
debug = os.environ.get("LUCIDGRAPH_DEBUG") == "1"
bundle_name = "LucidGraphDebug" if debug else "LucidGraph"

datas = [(str(root / "assets"), "assets")]
datas += collect_data_files("autoviz")
datas += copy_metadata("autoviz")

hidden = [
    "openpyxl",
    "pandas_dq",
    "backports.tarfile",
    "matplotlib.backends.backend_svg",
    "matplotlib.backends.backend_pdf",
    "matplotlib.backends.backend_ps",
    "PIL.TiffImagePlugin",
    "PIL.JpegImagePlugin",
    "mpl_toolkits.mplot3d",
    "mpl_toolkits.mplot3d.art3d",
]
hidden += collect_submodules("autoviz")

# 排除离线桌面绘图未使用的重型可视化/交互式/NLP/ML/网络扩展依赖
excludes = [
    "tkinter", "pytest", "notebook", "jupyterlab",
    "IPython", "ipykernel", "ipywidgets", "jedi", "parso",
    "prompt_toolkit", "pygments", "wcwidth", "stack_data",
    "executing", "asttokens", "pure_eval", "traitlets",
    "matplotlib_inline", "decorator",
    "bokeh", "panel", "holoviews", "hvplot", "colorcet",
    "pyviz_comms", "param", "xyzservices", "tornado", "narwhals",
    "bleach", "markdown", "markdown_it", "mdit_py_plugins",
    "linkify_it", "webencodings",
    "yaml", "fsspec", "click", "tqdm",
    "xgboost", "wordcloud", "textblob", "emoji", "nltk", "regex",
    "statsmodels", "patsy", "formulaic", "interface_meta", "wrapt",
    "pyamg", "xlrd",
    "requests", "urllib3", "certifi", "charset_normalizer", "idna",
    "PyInstaller", "setuptools", "pkg_resources", "distutils",
    "PySide6.QtNetwork",
]

a = Analysis(
    [str(root / "app.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={"matplotlib": {"backends": ["Agg", "svg", "pdf", "ps"]}},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)


def _keep_data(entry):
    dest = entry[0].replace("\\", "/").lower()
    if dest.startswith("pyside6/translations/"):
        return ("_zh_cn." in dest) or ("_en." in dest)
    if dest.startswith("matplotlib/mpl-data/sample_data/"):
        return False
    return True


def _keep_binary(entry):
    dest = entry[0].replace("\\", "/").lower()
    if dest.startswith("pyside6/plugins/tls/") or dest.startswith("pyside6/plugins/networkinformation/"):
        return False
    if dest in ("pyside6/qt6network.dll", "pyside6/qtnetwork.pyd"):
        return False
    return True


a.datas = [entry for entry in a.datas if _keep_data(entry)]
a.binaries = [entry for entry in a.binaries if _keep_binary(entry)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=bundle_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=debug,
    version=str(root / "assets" / "version_info.txt"),
    icon=str(root / "assets" / "app.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name=bundle_name)
