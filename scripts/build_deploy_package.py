#!/usr/bin/env python3
"""Build a zip package for upload to a new Databricks workspace."""

from __future__ import annotations

import argparse
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

# Folders and files required for notebook deploy
INCLUDE_DIRS = [
    "databricks",
    "dashboard",
    "alerts",
    "app",
    "genie",
    "notebooks",
    "src",
    "config",
    "docs",
]
INCLUDE_FILES = [
    "databricks.yml",
    "README.md",
]

EXCLUDE_PARTS = {
    ".git",
    "__pycache__",
    ".generated",
    ".databricks",
    "dist",
    ".pyc",
    "app.yaml",  # rendered per-env; template is included
}


def should_include(path: Path) -> bool:
    parts = set(path.parts)
    if parts & EXCLUDE_PARTS:
        return False
    if path.name.startswith(".") and path.name not in (".streamlit",):
        return False
    if path.name == "app.yaml":
        return False
    return True


def build_zip(output: Path | None = None) -> Path:
    DIST.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    out = output or DIST / f"ATC-Dashboard-deploy-{stamp}.zip"

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in INCLUDE_FILES:
            src = ROOT / name
            if src.exists():
                zf.write(src, f"ATC-Dashboard/{name}")

        for dir_name in INCLUDE_DIRS:
            base = ROOT / dir_name
            if not base.exists():
                continue
            for path in base.rglob("*"):
                if not path.is_file() or not should_include(path.relative_to(ROOT)):
                    continue
                arc = Path("ATC-Dashboard") / path.relative_to(ROOT)
                zf.write(path, arc.as_posix())

    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Build ATC notebook deploy zip")
    parser.add_argument("-o", "--output", help="Output zip path")
    args = parser.parse_args()
    out = build_zip(Path(args.output) if args.output else None)
    print(f"Created: {out}")
    print(f"Size: {out.stat().st_size / 1024 / 1024:.2f} MB")
    print("\nNext steps:")
    print("  1. Upload zip to Databricks workspace (Workspace → Import → Upload)")
    print("  2. Unzip to e.g. /Workspace/Users/<you>/ATC-Dashboard")
    print("  3. Open notebooks/99_deploy_full_stack → set widgets → Run All")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
