from pathlib import Path
from importlib import metadata
import re

root = Path(__file__).resolve().parents[1]
application = root.parent if root.name == "development" else root
out = application / "licenses"
out.mkdir(parents=True, exist_ok=True)
rows = ["LucidGraph - third-party component inventory", "Generated from requirements.lock. License files are retained alongside this inventory.", ""]
for distribution in sorted(metadata.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower()):
    name = distribution.metadata.get("Name", "unknown")
    license_label = distribution.metadata.get("License-Expression") or distribution.metadata.get("License") or "See included license files / upstream project"
    rows.append(f"{name} {distribution.version}\n{license_label}\n")
    for file in distribution.files or []:
        path = Path(str(file))
        if not re.search(r"^(licen[cs]e|copying|notice|copyright)", path.name, re.IGNORECASE):
            continue
        source = distribution.locate_file(file)
        if not source.is_file() or source.stat().st_size > 2 * 1024 * 1024:
            continue
        target = out / name / path
        # Only retain relative package paths; a distribution's scripts may use '..'.
        if ".." in path.parts:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
(out / "THIRD_PARTY_NOTICES.txt").write_text("\n".join(rows), encoding="utf-8")
print(f"Inventoried {len(list(metadata.distributions()))} distributions")
