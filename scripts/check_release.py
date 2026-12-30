"""Reject mistagged builds before granting any publishing permissions."""

import re
import sys
import tomllib
from pathlib import Path


def check_release(tag: str, project_version: str, runtime_version: str) -> None:
    if not re.fullmatch(r"v(0|[1-9][0-9]*)([.](0|[1-9][0-9]*)){2}", tag):
        raise ValueError("Expected a stable vX.Y.Z release tag")
    if tag != f"v{project_version}" or project_version != runtime_version:
        raise ValueError("Tag, pyproject.toml and tapaal.__version__ must match")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    from tapaal import __version__

    with (root / "pyproject.toml").open("rb") as project:
        check_release(sys.argv[1], tomllib.load(project)["project"]["version"], __version__)
