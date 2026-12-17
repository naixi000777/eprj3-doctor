# -*- coding: utf-8 -*-
"""TOML loading for quality-gate verification tools.

This module is used only by ``scripts/competition`` validation code; it is not
imported by the ``eprj3_doctor`` runtime and is not part of the wheel's
runtime dependency graph.

Python 3.11+ uses the standard library ``tomllib``. Python 3.10 uses the
pure-Python ``tomli`` backport from the validation-only requirements file
``scripts/competition/requirements-verify-py310.txt``. Offline Python 3.10
validation needs a pre-fetched ``tomli`` wheel in a local wheelhouse.
"""
from __future__ import annotations

from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: no stdlib tomllib
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "Python 3.10 quality-gate tools require the validation-only tomli backport. "
            "Install it with: python -m pip install -r "
            "scripts/competition/requirements-verify-py310.txt "
            "(the eprj3_doctor runtime keeps zero third-party dependencies)."
        ) from exc


def load_path(path: Path | str) -> dict:
    """Parse a complete TOML file using tomllib (3.11+) or tomli (3.10)."""
    with Path(path).open("rb") as fh:
        return tomllib.load(fh)
