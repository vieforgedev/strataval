"""Architectural, clean-room MIT, XSS, stdlib-only & anti-cheat fitness tests for StrataVal."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STDLIB_NAMES = set(sys.stdlib_module_names) | {"core"}
FORBIDDEN_JS_SINKS = re.compile(r"\b(innerHTML|outerHTML|insertAdjacentHTML|document\.write)\b")
FORBIDDEN_DATA_EXTS = {".zst", ".jsonl", ".parquet", ".sqlite", ".duckdb"}
RAW_SERIES_ID_PAT = re.compile(r"events_\d{6,}_grid\.jsonl\.zst")


def _iter_python_sources() -> list[Path]:
    files = list((REPO_ROOT / "core").glob("*.py"))
    srv = REPO_ROOT / "server.py"
    if srv.is_file():
        files.append(srv)
    return files


def test_core_and_server_are_100pct_python_stdlib() -> None:
    violations: list[str] = []
    for path in _iter_python_sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in STDLIB_NAMES:
                        violations.append(f"{path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0 or not node.module:
                    continue
                top = node.module.split(".")[0]
                if top not in STDLIB_NAMES:
                    violations.append(f"{path.name}: from {node.module}")
    assert not violations, f"Non-stdlib runtime imports found: {violations}"


def test_web_app_js_has_zero_xss_html_sinks() -> None:
    js_path = REPO_ROOT / "web" / "app.js"
    src = js_path.read_text(encoding="utf-8")
    matches = FORBIDDEN_JS_SINKS.findall(src)
    assert not matches, f"Forbidden XSS HTML sinks found in web/app.js: {matches}"


def test_dockerfile_copies_required_runtime_assets() -> None:
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY core/ ./core/" in df
    assert "COPY web/ ./web/" in df
    assert "COPY server.py ./server.py" in df
    assert "USER appuser" in df
    assert "HEALTHCHECK" in df


def test_zero_raw_grid_data_or_series_ids_in_repo() -> None:
    bad_files: list[str] = []
    for p in REPO_ROOT.rglob("*"):
        if ".git" in p.parts or "__pycache__" in p.parts or ".pytest_cache" in p.parts or ".mypy_cache" in p.parts:
            continue
        if not p.is_file():
            continue
        if p.suffix.lower() in FORBIDDEN_DATA_EXTS or p.name == "series.csv":
            bad_files.append(str(p.relative_to(REPO_ROOT)))
        if p.suffix.lower() in {".json", ".md", ".py", ".js", ".html", ".css"}:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if p.name != "test_architecture_fitness.py" and RAW_SERIES_ID_PAT.search(txt):
                bad_files.append(f"raw_ref:{p.relative_to(REPO_ROOT)}")
    assert not bad_files, f"Clean-room GRID leak detected: {bad_files}"


def test_tests_contain_zero_anti_cheat_patterns() -> None:
    test_dir = REPO_ROOT / "tests"
    bad: list[str] = []
    for p in test_dir.glob("test_*.py"):
        if p.name == "test_architecture_fitness.py":
            continue
        txt = p.read_text(encoding="utf-8")
        if re.search(r"^\s*assert\s+True\s*$", txt, re.MULTILINE):
            bad.append(f"{p.name}: assert True")
        if "pytest.mark.xfail" in txt or "pytest.mark.skip" in txt:
            bad.append(f"{p.name}: skip/xfail marker")
    assert not bad, f"Anti-cheat violations: {bad}"
