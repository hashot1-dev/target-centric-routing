"""Refresh the offline archive after a successful audit."""

import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
output = subprocess.check_output([sys.executable, str(root / "audit.py")])
(root / "expected.txt").write_bytes(output)
files = [
    "README.md",
    "audit.py",
    "verify.py",
    "test_verification.py",
    "extract_verification.py",
    "verification_scenes.csv",
    "verification_reviews.csv",
    "verification_rollouts.csv",
    "extract.py",
    "package.py",
    "sources.json",
    "expected.txt",
    "spatial.csv",
    "localization.csv",
    "counterfactual.csv",
    "center_ablation.csv",
    "paired_intervention.csv",
    "object.csv",
    "horizon.csv",
]
(root.parent / "docs/assets").mkdir(parents=True, exist_ok=True)
with ZipFile(root.parent / "docs/assets/results.zip", "w") as archive:
    for name in files:
        archive.writestr(
            ZipInfo("results/" + name),
            (root / name).read_bytes(),
            compress_type=ZIP_DEFLATED,
        )
