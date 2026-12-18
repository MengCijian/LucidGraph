"""Acceptance tests for actual requested plot families, PNG/SVG, and provenance."""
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
parser.add_argument("--exe")
args = parser.parse_args()
command = [args.exe] if args.exe else [sys.executable, str(root / "app.py")]
suite = root / "work" / ("selected-frozen" if args.exe else "selected-source") / time.strftime("%Y%m%d-%H%M%S")
suite.mkdir(parents=True)
application = root.parent if root.name == "development" else root
source = application / "samples/VO2_热滞回线_模拟.csv"
before = hashlib.sha256(source.read_bytes()).hexdigest()
base = {"source": str(source), "x": "温度（°C）", "y": "电阻（Ω）", "group": "过程", "log_y": True}
cases = [(kind, [kind], True) for kind in ("line", "scatter", "line_scatter", "waterfall3d", "distribution", "heatmap")]
cases += [("three_xy", ["line", "scatter", "line_scatter"], True), ("two_eda", ["distribution", "heatmap"], True), ("empty_selection", [], False)]
records = []
for name, choices, expected in cases:
    job = suite / name
    job.mkdir()
    request = {**base, "chart_types": choices}
    path = job / "request.json"
    path.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    env = os.environ.copy()
    if args.exe:
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "MPLCONFIGDIR"):
            env.pop(key, None)
        env["PATH"] = str(Path(env.get("SystemRoot", "C:/Windows")) / "System32")
    process = subprocess.run([*command, "--worker", str(path)], cwd=job, env=env, timeout=120,
                             capture_output=True, creationflags=0x08000000)
    try:
        result = json.loads((job / "result.json").read_text(encoding="utf-8"))
        assert (result["state"] == "success") == expected, result
        assert (process.returncode == 0) == expected
        if expected:
            assert result["input"]["synthetic_data"] is True
            assert result["input"]["chart_types"] == choices
            assert {chart["type"] for chart in result["charts"]} == set(choices)
            assert all(call["type"] in choices for call in result["autoviz_draw_calls"])
            if set(choices) <= {"line", "scatter", "line_scatter", "waterfall3d"}:
                assert result["autoviz_draw_calls"] == [], "Unselected AutoViz drawing functions executed"
                assert len(result["charts"]) == len(choices)
            for chart in result["charts"]:
                with Image.open(job / chart["png"]) as image:
                    style = chart["style"]
                    assert style["dpi"] == 600 and style["template"] == "SCI_90x70"
                    expected_pixels = [int(mm / 25.4 * 600) for mm in style["page_mm"]]
                    assert all(abs(a - b) <= 1 for a, b in zip(image.size, expected_pixels)), (image.size, style)
                    assert abs(image.info["dpi"][0] - 600) < 1
                    image.verify()
                svg = ET.parse(job / chart["svg"]).getroot()
                assert abs(float(svg.attrib["width"].removesuffix("pt")) - style["page_mm"][0] / 25.4 * 72) < .01
            assert len(list((job / "charts").rglob("*.png"))) == len(result["charts"])
        else:
            assert "至少勾选" in result["message"]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == before
        record = {"case": name, "passed": True, "selected": choices, "charts": len(result.get("charts", [])), "job": str(job)}
    except Exception as error:
        record = {"case": name, "passed": False, "error": str(error), "job": str(job)}
    records.append(record)
    print(json.dumps(record, ensure_ascii=False), flush=True)
    if not record["passed"]:
        break
report = {"passed": all(record["passed"] for record in records), "executable": command, "cases": records}
(suite / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Report:", suite / "report.json", flush=True)
raise SystemExit(0 if report["passed"] else 1)
