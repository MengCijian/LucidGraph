"""Single entry point for both the desktop UI and the isolated plotting worker."""
import argparse
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Draft")
    parser.add_argument("--worker")
    parser.add_argument("--probe", help="Run the actual AutoViz core on a CSV/XLSX file")
    parser.add_argument("--out")
    parser.add_argument("--sheet", default=0)
    parser.add_argument("--target", default="")
    parser.add_argument("--max-rows", type=int, default=10000)
    parser.add_argument("--ui-smoke", help="Render the real Qt window and save a screenshot")
    parser.add_argument("--sample")
    args = parser.parse_args()
    if args.worker:
        from desktop.engine import worker
        return worker(args.worker)
    if args.probe:
        from desktop.engine import run_job
        if not args.out:
            parser.error("--probe requires --out")
        result = run_job({"source": args.probe, "sheet": args.sheet, "target": args.target,
                          "max_rows": args.max_rows}, Path(args.out).resolve())
        return 0 if result["state"] == "success" else 1
    from desktop.ui import launch
    return launch(args)


if __name__ == "__main__":
    raise SystemExit(main())
