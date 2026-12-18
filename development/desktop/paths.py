from pathlib import Path
import os
import sys


def source_root() -> Path:
    return Path(__file__).resolve().parents[1]


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    root = source_root()
    return root.parent if root.name == "development" else root


def resource_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", source_root()))


def data_root() -> Path:
    path = app_root() / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def prepare_runtime() -> None:
    cache = data_root() / "cache" / "matplotlib"
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(cache)
    os.environ["MPLBACKEND"] = "Agg"
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
