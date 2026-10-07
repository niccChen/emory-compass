"""Expose scripts/ as importable modules for tests."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "build_sources", Path(__file__).resolve().parents[1] / "scripts/build_sources.py")
build_sources = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_sources)
