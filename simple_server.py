#!/usr/bin/env python3
"""Simplified get_name server using only Python stdlib + pypinyin.

Runs without FastAPI, uvicorn, or any external web framework.
"""

from __future__ import annotations

import html
import json
import os
import random
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set
from urllib.parse import parse_qs, urlparse

# When running from PyInstaller, data is in sys._MEIPASS
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).parent

DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = BASE_DIR / "simple_frontend"

# Regex patterns
CHINESE_RE = re.compile(r"[一-鿿]")
SINGLE_CHAR_RE = re.compile(r"^[一-鿿]$")
SENTENCE_SPLIT_RE = re.compile(r"[！。？；!?\n\r]+")
PUNC_RE = re.compile(r"[<>《》！*\(\^\)\$%~!@#…&%￥—\+=、。，？；''\"\"：·`\s　]")
TAG_RE = re.compile(r"<[^>]+>")

GET_CHINESE_NAME_DATABASES = {
    "gcn_sj": {"display": "诗经"},
    "gcn_ts": {"display": "唐诗"},
}

GUSHI_NAMER_DATABASES = {
    "gsn_sj": {"display": "诗经", "book_file": "shijing"},
    "gsn_cc": {"display": "楚辞", "book_file": "chuci"},
    "gsn_ts": {"display": "唐诗", "book_file": "tangshi"},
    "gsn_sc": {"display": "宋词", "book_file": "songci"},
    "gsn_yf": {"display": "乐府", "book_file": "yuefu"},
    "gsn_gs": {"display": "古诗", "book_file": "gushi"},
    "gsn_cf": {"display": "辞赋", "book_file": "cifu"},
}

ALL_DATABASES = {**GET_CHINESE_NAME_DATABASES, **GUSHI_NAMER_DATABASES}


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def iter_json_files(directory: Path, pattern: str) -> Iterable[Path]:
    yield from sorted(directory.glob(pattern))


def clean_text(text: str) -> str:
    text = html.unescape(text)
    text = TAG_RE.sub("", text)
    return text


def split_sentences(text: str) -> List[str]:
    text = clean_text(text)
    chunks = [s.strip() for s in SENTENCE_SPLIT_RE.split(text)]
    return [s for s in chunks if len(s) >= 2]


def clean_sentence_for_name(sentence: str) -> str:
    sentence = clean_text(sentence)
    sentence = sentence.replace("（", "").replace("）", "")
    sentence = sentence.replace("(", "").replace(")", "")
    sentence = PUNC_RE.sub("", sentence)
    return sentence


def load_stroke_map(path: Path) -> Dict[str, int]:
    m: Dict[str, int] = {}
    if not path.exists():
        return m
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) != 3:
                continue
            ch = parts[1]
            try:
                stroke = int(parts[2])
            except ValueError:
                continue
            m[ch] = stroke
    return m


def load_allowed_name_set(path: Path, gender_filter: str, given_length: int) -> Set[str]:
    if not path.exists():
        return set()
    genders: Dict[str, str] = {}
    with path.open("r", encoding="utf-8-sig") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            parts = line.split(",")
            if len(parts) < 2:
                continue
            name = parts[0].strip()
            name_gender = parts[1].strip()
            if not name:
                continue
            if name in genders:
                if genders[name] != name_gender or name_gender == "未知":
                    genders[name] = "双"
            else:
                genders[name] = name_gender
    if gender_filter == "不限":
        return {k for k in genders if len(k) == given_length}
    return {k for k, v in genders.items() if v == gender_filter and len(k) == given_length}


def load_excluded_chars(path: Path) -> Set[str]:
    excluded: Set[str] = set()
    if not path.exists():
        return excluded
    with path.open("r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            excluded.update(ch for ch in line if CHINESE_RE.match(ch))
    return excluded


def stroke_total(name: str, stroke_map: Dict[str, int]) -> int:
    return sum(stroke_map.get(ch, 0) for ch in name)


def is_valid_name(
    name: str,
    allowed_names: Set[str],
    excluded: Set[str],
    given_length: int,
    stroke_map: Optional[Dict[str, int]] = None,
    stroke_range: Optional[tuple[int, int]] = None,
    banned_pinyin: Optional[List[str]] = None,
    bad_initials: Optional[List[str]] = None,
) -> bool:
    if len(name) != given_length:
        return False
    if given_length == 1:
        if not SINGLE_CHAR_RE.match(name):
            return False
    elif not all(CHINESE_RE.match(ch) for ch in name):
        return False
    if allowed_names and name not in allowed_names:
        return False
    if any(ch in excluded for ch in name):
        return False
    if stroke_map and stroke_range:
        total = stroke_total(name, stroke_map)
        if total < stroke_range[0] or total > stroke_range[1]:
            return False
    if banned_pinyin or bad_initials:
        try:
            from pypinyin import lazy_pinyin, pinyin, Style
            if banned_pinyin:
                py_list = lazy_pinyin(name)
                if any(p in banned_pinyin for p in py_list):
                    return False
            if bad_initials:
                initials = pinyin(name, style=Style.FIRST_LETTER)
                flat = [item[0] for item in initials]
                if any(i.lower() in [b.lower() for b in bad_initials] for i in flat):
                    return False
        except ImportError:
            pass
    return True


def generate_from_get_chinese_name(
    surname: str,
    gender: str,
    given_length: int,
    selected_databases: Set[str],
    count: int,
    allowed_names: Set[str],
    excluded: Set[str],
    stroke_map: Dict[str, int],
    seed: int,
    stroke_range: Optional[tuple[int, int]] = None,
    banned_pinyin: Optional[List[str]] = None,
    bad_initials: Optional[List[str]] = None,
) -> List[dict]:
    rng = random.Random(seed)
    data_dir = DATA_DIR
    results: Dict[str, dict] = {}

    def try_add(name: str, sentence: str, original: str, source_library: str,
                source_database_code: str, title: str = "", book: str = "",
                author: str = "", dynasty: str = ""):
        if name in results:
            return
        if not is_valid_name(name, allowed_names, excluded, given_length,
                            stroke_map, stroke_range, banned_pinyin, bad_initials):
            return
        results[name] = {
            "full_name": f"{surname}{name}",
            "first_name": name,
            "gender": gender,
            "stroke_total": stroke_total(name, stroke_map),
            "source_repo": "get_chinese_name",
            "source_library": source_library,
            "source_database_code": source_database_code,
            "hit_sentence": sentence,
            "original_content": original,
            "author": author,
            "title": title,
            "book": book,
            "dynasty": dynasty,
        }

    shijing_path = data_dir / "诗经" / "shijing.json"
    if "gcn_sj" in selected_databases and shijing_path.exists():
        shijing = read_json(shijing_path)
        for item in shijing:
            title = str(item.get("title", ""))
            chapter = str(item.get("chapter", ""))
            section = str(item.get("section", ""))
            book = "诗经"
            source_library = f"诗经/{chapter}/{section}".strip("/")
            for para in item.get("content", []) or []:
                sentence = str(para)
                clean = clean_sentence_for_name(sentence)
                for i in range(len(clean) - given_length + 1):
                    try_add(clean[i: i + given_length], sentence, sentence,
                            source_library, "gcn_sj", title=title, book=book)

    tang_dir = data_dir / "唐诗"
    if "gcn_ts" in selected_databases and tang_dir.exists():
        for f in iter_json_files(tang_dir, "poet.tang.*.json"):
            data = read_json(f)
            for item in data:
                title = str(item.get("title", ""))
                author = str(item.get("author", ""))
                for para in item.get("paragraphs", []) or []:
                    sentence = str(para)
                    clean = clean_sentence_for_name(sentence)
                    for i in range(len(clean) - given_length + 1):
                        n = clean[i: i + given_length]
                        if n in results:
                            continue
                        if not is_valid_name(n, allowed_names, excluded, given_length,
                                            stroke_map, stroke_range, banned_pinyin, bad_initials):
                            continue
                        results[n] = {
                            "full_name": f"{surname}{n}",
                            "first_name": n,
                            "gender": gender,
                            "stroke_total": stroke_total(n, stroke_map),
                            "source_repo": "get_chinese_name",
                            "source_library": "唐诗",
                            "source_database_code": "gcn_ts",
                            "hit_sentence": sentence,
                            "original_content": sentence,
                            "author": author,
                            "title": title,
                            "book": "唐诗",
                            "dynasty": "唐",
                        }

    items = list(results.values())
    rng.shuffle(items)
    return items[:count]


def generate_from_gushi_namer(
    surname: str,
    gender: str,
    given_length: int,
    selected_databases: Set[str],
    count: int,
    allowed_names: Set[str],
    excluded: Set[str],
    stroke_map: Dict[str, int],
    seed: int,
    stroke_range: Optional[tuple[int, int]] = None,
    banned_pinyin: Optional[List[str]] = None,
    bad_initials: Optional[List[str]] = None,
) -> List[dict]:
    rng = random.Random(seed)
    data_dir = DATA_DIR / "json"
    selected_meta = [
        GUSHI_NAMER_DATABASES[code]
        for code in sorted(selected_databases)
        if code in GUSHI_NAMER_DATABASES
    ]

    passages: List[dict] = []
    for meta in selected_meta:
        db_code = next(
            code for code, db in GUSHI_NAMER_DATABASES.items()
            if db["book_file"] == meta["book_file"]
        )
        book_file = meta["book_file"]
        p = data_dir / f"{book_file}.json"
        if not p.exists():
            continue
        data = read_json(p)
        for item in data:
            content = item.get("content")
            if not content:
                continue
            passages.append({
                "book_file": book_file,
                "db_code": db_code,
                "book": str(item.get("book", "")),
                "title": str(item.get("title", "")),
                "author": str(item.get("author", "")),
                "dynasty": str(item.get("dynasty", "")),
                "content": str(content),
            })

    if not passages:
        return []

    results: Dict[str, dict] = {}
    max_attempts = 300000
    attempts = 0

    while len(results) < count and attempts < max_attempts:
        attempts += 1
        p = rng.choice(passages)
        sents = split_sentences(p["content"])
        if not sents:
            continue
        sent = rng.choice(sents)
        clean = clean_sentence_for_name(sent)
        if len(clean) < given_length:
            continue
        if given_length == 1:
            name = clean[rng.randrange(len(clean))]
        else:
            i = rng.randrange(len(clean))
            j = rng.randrange(len(clean))
            if i == j:
                continue
            if i > j:
                i, j = j, i
            name = clean[i] + clean[j]
        if name in results:
            continue
        if not is_valid_name(name, allowed_names, excluded, given_length,
                            stroke_map, stroke_range, banned_pinyin, bad_initials):
            continue

        results[name] = {
            "full_name": f"{surname}{name}",
            "first_name": name,
            "gender": gender,
            "stroke_total": stroke_total(name, stroke_map),
            "source_repo": "gushi_namer",
            "source_library": p["book"] or GUSHI_NAMER_DATABASES[p["db_code"]]["display"],
            "source_database_code": p["db_code"],
            "hit_sentence": sent,
            "original_content": clean_text(p["content"]),
            "author": p["author"],
            "title": p["title"],
            "book": p["book"],
            "dynasty": p["dynasty"],
        }

    return list(results.values())[:count]


def parse_database_selection(values: List[str]) -> List[str]:
    tokens: List[str] = []
    for value in values:
        for part in value.split(","):
            token = part.strip()
            if token:
                tokens.append(token)

    selected: Set[str] = set()
    for token in tokens:
        if token == "all":
            selected.update(ALL_DATABASES.keys())
            continue
        if token == "get_chinese_name":
            selected.update(GET_CHINESE_NAME_DATABASES.keys())
            continue
        if token == "gushi_namer":
            selected.update(GUSHI_NAMER_DATABASES.keys())
            continue
        if token in ALL_DATABASES:
            selected.add(token)
            continue

    if not selected:
        selected.update(ALL_DATABASES.keys())
    return sorted(selected)


def generate_names(
    surname: str = "王",
    gender: str = "男",
    given_length: int = 2,
    count: int = 50,
    seed: Optional[int] = None,
    databases: Optional[List[str]] = None,
    excluded: str = "",
    stroke_min: int = 0,
    stroke_max: int = 200,
    banned_pinyin: Optional[List[str]] = None,
    bad_initials: Optional[List[str]] = None,
) -> dict:
    if seed is None:
        seed = random.randint(1, 10**9)

    selected_db_list = parse_database_selection(databases or ["all"])
    selected_db_set = set(selected_db_list)

    allowed_names = load_allowed_name_set(
        DATA_DIR / "Chinese_Names.dat",
        gender_filter=gender,
        given_length=given_length,
    )
    stroke_map = load_stroke_map(DATA_DIR / "stoke.dat")
    excluded_set = load_excluded_chars(DATA_DIR / "excluded_chars.txt")
    if excluded:
        excluded_set.update(ch for ch in excluded if CHINESE_RE.match(ch))

    stroke_range = (stroke_min, stroke_max)

    get_rows = generate_from_get_chinese_name(
        surname=surname, gender=gender, given_length=given_length,
        selected_databases=selected_db_set, count=count,
        allowed_names=allowed_names, excluded=excluded_set,
        stroke_map=stroke_map, seed=seed,
        stroke_range=stroke_range, banned_pinyin=banned_pinyin,
        bad_initials=bad_initials,
    )
    gushi_rows = generate_from_gushi_namer(
        surname=surname, gender=gender, given_length=given_length,
        selected_databases=selected_db_set, count=count,
        allowed_names=allowed_names, excluded=excluded_set,
        stroke_map=stroke_map, seed=seed + 1,
        stroke_range=stroke_range, banned_pinyin=banned_pinyin,
        bad_initials=bad_initials,
    )

    combined = get_rows + gushi_rows
    random.Random(seed + 2).shuffle(combined)
    combined = combined[:count]

    settings = {
        "surname": surname,
        "gender": gender,
        "given_length": given_length,
        "count": count,
        "seed": seed,
        "excluded": excluded,
        "selected_databases": selected_db_list,
    }

    return {
        "settings": settings,
        "candidates": combined,
        "total_generated": len(get_rows) + len(gushi_rows),
        "total_after_rank": len(combined),
    }


class RequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the name generation API."""

    def log_message(self, format, *args):
        pass  # Suppress request logs

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str):
        if not path.exists():
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._send_file(FRONTEND_DIR / "index.html", "text/html; charset=utf-8")
            return

        if path == "/names/databases":
            databases = [
                {"code": code, "display": meta["display"], "repo": "get_chinese_name" if code.startswith("gcn_") else "gushi_namer"}
                for code, meta in ALL_DATABASES.items()
            ]
            self._send_json({"databases": databases})
            return

        # Serve static frontend files
        if path.startswith("/"):
            file_path = FRONTEND_DIR / path.lstrip("/")
            if file_path.exists() and file_path.is_file():
                ext = file_path.suffix.lower()
                content_types = {
                    ".html": "text/html; charset=utf-8",
                    ".css": "text/css; charset=utf-8",
                    ".js": "application/javascript; charset=utf-8",
                    ".json": "application/json; charset=utf-8",
                    ".png": "image/png",
                    ".jpg": "image/jpeg",
                    ".svg": "image/svg+xml",
                }
                self._send_file(file_path, content_types.get(ext, "application/octet-stream"))
                return

        self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/names/generate":
            content_length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(content_length)
            try:
                body = raw.decode("utf-8")
            except UnicodeDecodeError:
                body = raw.decode("utf-8", errors="replace")
            try:
                params = json.loads(body)
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON"}, 400)
                return

            result = generate_names(
                surname=params.get("surname", "王"),
                gender=params.get("gender", "男"),
                given_length=params.get("given_length", 2),
                count=min(params.get("count", 50), 1000),
                seed=params.get("seed"),
                databases=params.get("databases", ["all"]),
                excluded=params.get("excluded", ""),
                stroke_min=params.get("stroke_min", 0),
                stroke_max=params.get("stroke_max", 200),
                banned_pinyin=params.get("banned_pinyin", []),
                bad_initials=params.get("bad_initials", []),
            )
            self._send_json(result)
            return

        self.send_error(404)


def open_browser(port: int = 8000, delay: float = 2.0):
    import time
    time.sleep(delay)
    url = f"http://127.0.0.1:{port}"
    print(f"Opening browser: {url}")
    webbrowser.open(url)


def main():
    port = 8000

    if not DATA_DIR.exists():
        print(f"ERROR: Data directory not found at {DATA_DIR}")
        print("Please ensure data files are included.")
        input("Press Enter to exit...")
        sys.exit(1)

    # Open browser in background
    browser_thread = threading.Thread(target=open_browser, args=(port, 2.5), daemon=True)
    browser_thread.start()

    print("=" * 50)
    print("get_name - 中文古诗文起名")
    print("=" * 50)
    print(f"Server starting at http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop")
    print("=" * 50)

    server = HTTPServer(("127.0.0.1", port), RequestHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
