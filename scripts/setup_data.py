#!/usr/bin/env python3
"""Copy data files from the three original projects into get_name/data/."""

from __future__ import annotations

import shutil
from pathlib import Path


def main():
    root = Path(__file__).parent.parent
    data_dir = root / "data"
    data_dir.mkdir(exist_ok=True)

    # Source directories
    gushi_namer = root.parent / "name" / "gushi" / "gushi_namer"
    get_chinese_name = root.parent / "name" / "get" / "get_chinese_name"
    poetic = root.parent / "name" / "poetic" / "poetic-chinese-names"

    # 1. Copy gushi_namer JSON files
    src_json = gushi_namer / "public" / "json"
    dst_json = data_dir / "json"
    if src_json.exists():
        dst_json.mkdir(exist_ok=True)
        for f in src_json.glob("*.json"):
            shutil.copy2(f, dst_json / f.name)
            print(f"Copied {f.name}")

    # 2. Copy get_chinese_name data files
    src_data = get_chinese_name / "data"
    if src_data.exists():
        # Stroke data
        stroke_src = get_chinese_name / "stoke.dat"
        if stroke_src.exists():
            shutil.copy2(stroke_src, data_dir / "stoke.dat")
            print("Copied stoke.dat")

        # Chinese names validation file
        names_src = get_chinese_name / "Chinese_Names.dat"
        if names_src.exists():
            shutil.copy2(names_src, data_dir / "Chinese_Names.dat")
            print("Copied Chinese_Names.dat")

        # 诗经
        sj_src = src_data / "诗经" / "shijing.json"
        sj_dst = data_dir / "诗经"
        sj_dst.mkdir(exist_ok=True)
        if sj_src.exists():
            shutil.copy2(sj_src, sj_dst / "shijing.json")
            print("Copied 诗经/shijing.json")

        # 唐诗
        ts_src = src_data / "唐诗"
        ts_dst = data_dir / "唐诗"
        ts_dst.mkdir(exist_ok=True)
        if ts_src.exists():
            for f in ts_src.glob("poet.tang.*.json"):
                shutil.copy2(f, ts_dst / f.name)
            print("Copied 唐诗/*.json")

    # 3. Copy excluded chars from poetic-chinese-names
    excluded_src = poetic / "configs" / "excluded_chars.txt"
    if excluded_src.exists():
        shutil.copy2(excluded_src, data_dir / "excluded_chars.txt")
        print("Copied excluded_chars.txt")

    print(f"\nData setup complete. Files in: {data_dir}")


if __name__ == "__main__":
    main()
