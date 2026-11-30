#!/usr/bin/env bash
# Build the submission archive <n>-<login>.zip with one top-level folder <n>-<login>/:
# the code in git, the report as report.pdf, and the trained models, logs and figures
# of runs/ as results/. <n> is the number of the assignment variant.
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

archive = sys.argv[1]
root = Path(Path(archive).stem)  # the one top-level folder in the archive
code = subprocess.run(
    ["git", "ls-files"], capture_output=True, text=True, check=True
).stdout.split()
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zip_file:
    for path in code:
        zip_file.write(path, root / path)
    # No training run writes to results/, so a test run cannot replace the models.
    for path in sorted(Path("runs").rglob("*")):
        if path.is_file():
            zip_file.write(path, root / "results" / Path(*path.parts[1:]))
    zip_file.write("docs/report/report.pdf", root / "report.pdf")
size = Path(archive).stat().st_size / 1e6
print(f"wrote {archive}: {len(zip_file.namelist())} files, {size:.1f} MB")
EOF
