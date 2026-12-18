"""End-to-end tests using actual AutoViz in new processes, not mocked charts."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from PIL import Image

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--exe", help="Verify a frozen executable instead of the development entry point")
parser.add_argument("--quick", action="store_true")
args = parser.parse_args()
command = [args.exe] if args.exe else [sys.executable, str(root / "app.py")]
suite = root / "work" / ("frozen-verification" if args.exe else "core-verification") / time.strftime("%Y%m%d-%H%M%S")
suite.mkdir(parents=True, exist_ok=True)
cases = [("numeric", "01_numeric.csv", {}, True),
         ("mixed", "02_中文混合数据.csv", {}, True),
         ("gbk", "03_GBK分号.csv", {}, True),
         ("excel", "04_多工作表.xlsx", {"sheet": "混合数据"}, True),
         ("target_sample", "01_numeric.csv", {"target": "sales", "max_rows": 50}, True),
         ("empty", "05_empty.csv", {}, False),
         ("constant", "06_constant.csv", {}, False),
         ("text", "07_long_text.csv", {}, False)]
if args.quick:
    cases = [cases[1], cases[-2]]
records = []
for name, filename, extra, expected_success in cases:
    job = suite / name
    job.mkdir()
    source = root / "tests" / "fixtures" / filename
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    request = {"source": str(source), **extra}
    request_path = job / "request.json"
    request_path.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    env = os.environ.copy()
    if args.exe:
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "MPLCONFIGDIR"):
            env.pop(key, None)
        env["PATH"] = str(Path(env.get("SystemRoot", "C:/Windows")) / "System32")
        env["PYTHONNOUSERSITE"] = "1"
    started = time.monotonic()
    process = subprocess.run([*command, "--worker", str(request_path)], cwd=job, env=env,
                             timeout=180, capture_output=True, creationflags=0x08000000)
    try:
        result = json.loads((job / "result.json").read_text(encoding="utf-8"))
        success = result["state"] == "success"
        assert success == expected_success, result
        assert (process.returncode == 0) == expected_success, process.returncode
        assert hashlib.sha256(source.read_bytes()).hexdigest() == before, "Source changed"
        if success:
            assert result["engine"] == "AutoViz"
            assert result["charts"]
            for chart in result["charts"]:
                with Image.open(job / chart["png"]) as image:
                    assert image.width > 100 and image.height > 100
                    image.verify()
                assert chart["svg"], chart
                ET.parse(job / chart["svg"])
            if name == "target_sample":
                assert result["input"]["analyzed_rows"] == 50
                assert result["notes"]
            assert "Glyph" not in (job / "worker.log").read_text(encoding="utf-8"), "Missing glyph warning"
            if name == "mixed":
                assert result["input"]["inferred_dates"] == ["日期"]
            if args.exe:
                assert result["runtime"]["frozen"]
                internal = str(Path(args.exe).resolve().parent / "_internal").lower()
                for key in ("autoviz_origin", "pandas_origin", "matplotlib_origin"):
                    assert result["runtime"][key].lower().startswith(internal), result["runtime"]
        elif name == "text":
            assert "长文本" in result["message"]
        record = {"case": name, "passed": True, "expected_success": expected_success,
                  "chart_count": len(result.get("charts", [])), "seconds": round(time.monotonic() - started, 2),
                  "message": result.get("message"), "job": str(job)}
    except Exception as error:
        record = {"case": name, "passed": False, "error": str(error), "job": str(job)}
    records.append(record)
    print(json.dumps(record, ensure_ascii=False), flush=True)
    if not record["passed"]:
        break
report = {"executable": command, "suite": str(suite), "passed": all(item["passed"] for item in records), "cases": records}
(suite / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Report:", suite / "report.json", flush=True)
raise SystemExit(0 if report["passed"] else 1)
