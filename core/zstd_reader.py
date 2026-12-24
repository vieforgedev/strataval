"""Hardened zero-dependency streaming reader for .jsonl.zst GRID feeds."""

from __future__ import annotations

import importlib
import json
import math
import os
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

MAX_LINE_BYTES = 16 * 1024 * 1024  # 16 MiB anti-decompression-bomb cap per JSON line


def resolve_stl_data_dir(explicit: str | Path | None = None) -> Path | None:
    """Locate an external clone of stl-hackathon-2026-grid-starter without embedding host paths."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env_dir = os.environ.get("STL_DATA_DIR", "").strip()
    if env_dir:
        candidates.append(Path(env_dir))
    repo_parent = Path(__file__).resolve().parent.parent.parent
    candidates.append(repo_parent / "stl-hackathon-2026-grid-starter")
    for cand in candidates:
        if (cand / "val" / "series.csv").is_file():
            return cand
    return None


def _reject_nonfinite(tok: str) -> Any:
    raise ValueError(f"Non-finite JSON numeric constant rejected: {tok}")


def _strict_float(tok: str) -> float:
    val = float(tok)
    if not math.isfinite(val):
        raise ValueError(f"Non-finite JSON float overflow rejected: {tok}")
    return val


def _decode_json_line(raw: bytes | str) -> dict[str, Any]:
    if isinstance(raw, bytes):
        if len(raw) > MAX_LINE_BYTES:
            raise ValueError(f"JSONL line exceeds {MAX_LINE_BYTES} byte safety cap")
        text = raw.decode("utf-8")
    else:
        if len(raw.encode("utf-8")) > MAX_LINE_BYTES:
            raise ValueError(f"JSONL line exceeds {MAX_LINE_BYTES} byte safety cap")
        text = raw
    parsed = json.loads(text, parse_constant=_reject_nonfinite, parse_float=_strict_float)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object envelope per JSONL line")
    return parsed


def _read_bounded_lines(stream: Any, max_line_bytes: int = MAX_LINE_BYTES) -> Iterator[bytes]:
    limit = max(1, int(max_line_bytes))
    while True:
        chunk = stream.readline(limit + 1)
        if not chunk:
            break
        raw = chunk.encode("utf-8") if isinstance(chunk, str) else chunk
        if len(raw) > limit:
            raise ValueError(f"Decompressed JSONL line exceeds {limit} byte limit")
        yield raw


def _find_zstd_cli(extra_bin: str | Path | None = None) -> str | None:
    if extra_bin is not None and Path(extra_bin).is_file():
        return str(extra_bin)
    found = shutil.which("zstd")
    return found


def stream_jsonl_zst(path: Path, zstd_bin: str | Path | None = None) -> Iterator[dict[str, Any]]:
    """Stream JSON objects from a .jsonl.zst file using a 3-tier stdlib-first fallback.

    Tier 1: Python 3.14+ ``compression.zstd``.
    Tier 2: Optional ``zstandard`` package if installed in the local environment.
    Tier 3: Official ``zstd`` CLI subprocess (``shell=False``) with guaranteed cleanup.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Feed not found: {path}")

    # Tier 1: Python 3.14+ stdlib compression.zstd
    try:
        comp_zstd = importlib.import_module("compression.zstd")
        with comp_zstd.open(path, "rb") as fh:
            for raw in _read_bounded_lines(fh):
                if raw.strip():
                    yield _decode_json_line(raw)
        return
    except ModuleNotFoundError:
        pass

    # Tier 2: Optional zstandard library
    try:
        zstd_mod = importlib.import_module("zstandard")
        with path.open("rb") as fh, zstd_mod.ZstdDecompressor().stream_reader(fh) as reader:
            buf = b""
            while True:
                data = reader.read(65536)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if len(line) > MAX_LINE_BYTES:
                        raise ValueError(f"Decompressed JSONL line exceeds {MAX_LINE_BYTES} byte limit")
                    if line.strip():
                        yield _decode_json_line(line)
                if len(buf) > MAX_LINE_BYTES:
                    raise ValueError(f"Decompressed JSONL line exceeds {MAX_LINE_BYTES} byte limit")
            if buf.strip():
                yield _decode_json_line(buf)
        return
    except ModuleNotFoundError:
        pass

    # Tier 3: Official zstd CLI
    exe = _find_zstd_cli(zstd_bin)
    if exe is None:
        raise RuntimeError("No zstd decoder available (need Python 3.14+, zstandard, or zstd CLI).")

    proc = subprocess.Popen(  # noqa: S603
        [exe, "-dc", "--", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        shell=False,
    )
    assert proc.stdout is not None
    completed = False
    try:
        for raw in _read_bounded_lines(proc.stdout):
            if raw.strip():
                yield _decode_json_line(raw)
        completed = True
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        if completed and proc.returncode not in (0, None):
            raise RuntimeError(f"zstd CLI failed with exit code {proc.returncode} for {path.name}")
