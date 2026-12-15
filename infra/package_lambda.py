"""Package backend/src and backend/catalog/exercises.json into build/lambda.zip."""

from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
DEFAULT_OUTPUT = ROOT_DIR / "build" / "lambda.zip"


def package_lambda(output_path: Path = DEFAULT_OUTPUT) -> Path:
    """Create a deployment zip with src/*.py and catalog/exercises.json at archive root."""
    src_dir = BACKEND_DIR / "src"
    catalog_file = BACKEND_DIR / "catalog" / "exercises.json"

    if not src_dir.is_dir():
        raise FileNotFoundError(f"Missing backend source directory: {src_dir}")
    if not catalog_file.is_file():
        raise FileNotFoundError(f"Missing catalog file: {catalog_file}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for py_file in sorted(src_dir.glob("*.py")):
            zf.write(py_file, arcname=f"src/{py_file.name}")
        zf.write(catalog_file, arcname="catalog/exercises.json")

    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Package FitPilot AI Lambda code.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    zip_path = package_lambda(args.output)
    print(f"Created Lambda package at {zip_path}")
