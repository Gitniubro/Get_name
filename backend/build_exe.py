#!/usr/bin/env python3
"""Build Windows EXE using PyInstaller."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def main():
    backend_dir = Path(__file__).parent
    root_dir = backend_dir.parent
    dist_dir = root_dir / "dist"
    build_dir = root_dir / "build"

    # Clean previous builds
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    if build_dir.exists():
        shutil.rmtree(build_dir)

    # Build frontend first
    frontend_dir = root_dir / "frontend"
    print("Building frontend...")
    subprocess.run(["pnpm", "install"], cwd=frontend_dir, check=True)
    subprocess.run(["pnpm", "build"], cwd=frontend_dir, check=True)

    # Ensure data directory exists in backend for PyInstaller to collect
    data_src = root_dir / "data"
    data_dst = backend_dir / "data"
    if data_dst.exists():
        shutil.rmtree(data_dst)
    if data_src.exists():
        shutil.copytree(data_src, data_dst)

    # PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "get_name",
        "--onefile",
        "--windowed",
        "--add-data", f"{backend_dir / 'data'};data",
        "--add-data", f"{frontend_dir / 'dist'};frontend/dist",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websocket.auto",
        "--hidden-import", "pydantic.deprecated.decorator",
        "--hidden-import", "pydantic_core",
        "--hidden-import", "fastapi",
        "--hidden-import", "starlette",
        "--hidden-import", "jieba",
        "--hidden-import", "opencc",
        "--hidden-import", "pypinyin",
        str(backend_dir / "launcher.py"),
    ]

    print("Building EXE with PyInstaller...")
    subprocess.run(cmd, cwd=root_dir, check=True)

    # Clean up copied data
    if data_dst.exists():
        shutil.rmtree(data_dst)

    print(f"\nEXE built at: {dist_dir / 'get_name.exe'}")
    print("Double-click get_name.exe to run.")


if __name__ == "__main__":
    main()
