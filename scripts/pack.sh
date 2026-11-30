#!/usr/bin/env bash
# Build the submission archive <n>-<login>.zip with one top-level folder <n>-<login>/:
# the code in git (without docs/), the report as report.pdf, and the trained models and
# logs of runs/ as results/. <n> is the number of the assignment variant.
# The archive must stay under the 5 MB limit of the faculty system. So the logs in it
# are rounded to 6 significant digits, and the figures are left out: the report holds
# them, and train.plot draws them again from results/.
# Usage: scripts/pack.sh <n> <login>
set -euo pipefail
cd "$(dirname "$0")/.."

if [ $# -ne 2 ]; then
    echo "usage: scripts/pack.sh <n> <login>" >&2
    exit 1
fi

uv run python - "$1-$2.zip" << 'EOF'
import subprocess
import sys
import zipfile
from pathlib import Path

LIMIT_MB = 5


def rounded(csv: str) -> str:
    """Return the CSV text with each decimal number cut to 6 significant digits."""

    def cell(text: str) -> str:
        if "." not in text and "e" not in text:
            return text  # whole numbers, such as the steps, stay exact
        try:
            return f"{float(text):.6g}"
        except ValueError:
            return text

    return "\n".join(",".join(map(cell, line.split(","))) for line in csv.splitlines()) + "\n"


archive = sys.argv[1]
root = Path(Path(archive).stem)  # the one top-level folder in the archive
code = subprocess.run(
    ["git", "ls-files"], capture_output=True, text=True, check=True
).stdout.split()
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zip_file:
    for path in code:
        if not path.startswith("docs/"):  # the report source; the PDF goes in below
            zip_file.write(path, root / path)
    # No training run writes to results/, so a test run cannot replace the models.
    for path in sorted(Path("runs").rglob("*")):
        if not path.is_file() or path.parent.name == "plots":
            continue
        name = root / "results" / Path(*path.parts[1:])
        if path.suffix == ".csv":
            zip_file.writestr(str(name), rounded(path.read_text()))
        else:
            zip_file.write(path, name)
    zip_file.write("docs/report/report.pdf", root / "report.pdf")
size = Path(archive).stat().st_size / 1e6
print(f"wrote {archive}: {len(zip_file.namelist())} files, {size:.1f} MB")
if size >= LIMIT_MB:
    sys.exit(f"error: the archive is over the {LIMIT_MB} MB limit of the faculty system")
EOF
