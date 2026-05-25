"""Core name generation logic integrating gushi_namer and get_chinese_name."""

from __future__ import annotations

import html
import json
import random
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

# Regex patterns
CHINESE_RE = re.compile(r"[一-鿿]")
SINGLE_CHAR_RE = re.compile(r"^[一-鿿]$")
SENTENCE_SPLIT_RE = re.compile(r"[！。？；!?\n\r]+")
PUNC_RE = re.compile(r"[<>《》！*\(\^\)\$%~!@#…&%￥—\+=、。，？；''\"\"：·`\s　]")
TAG_RE = re.compile(r"<[^>]+>")

DEFAULT_EXCLUDED_WORDS = (
    "胸鬼懒禽鸟鸡我邪罪凶丑仇鼠蟋蟀淫秽妹狐鸡鸭蝇悔鱼肉苦犬吠窥血丧饥女搔父母昏狗蟊疾病痛"
    "死潦哀痒害蛇牲妇狸鹅穴畜烂兽靡爪氓劫鬣螽毛婚姻匪婆羞辱"
)

GET_CHINESE_NAME_DATABASES = {
    "gcn_sj": {"repo": "get_chinese_name", "display": "诗经"},
    "gcn_ts": {"repo": "get_chinese_name", "display": "唐诗"},
}

GUSHI_NAMER_DATABASES = {
    "gsn_sj": {"repo": "gushi_namer", "display": "诗经", "book_file": "shijing"},
    "gsn_cc": {"repo": "gushi_namer", "display": "楚辞", "book_file": "chuci"},
    "gsn_ts": {"repo": "gushi_namer", "display": "唐诗", "book_file": "tangshi"},
    "gsn_sc": {"repo": "gushi_namer", "display": "宋词", "book_file": "songci"},
    "gsn_yf": {"repo": "gushi_namer", "display": "乐府", "book_file": "yuefu"},
    "gsn_gs": {"repo": "gushi_namer", "display": "古诗", "book_file": "gushi"},
    "gsn_cf": {"repo": "gushi_namer", "display": "辞赋", "book_file": "cifu"},
}

ALL_DATABASES = {**GET_CHINESE_NAME_DATABASES, **GUSHI_NAMER_DATABASES}


def read_json(path: Path) -> dict | list:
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
    # Pinyin filtering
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


def resolve_data_dir() -> Path:
    """Resolve the shared data directory (works in dev and PyInstaller)."""
    # When running from PyInstaller, sys._MEIPASS points to the temp extraction dir
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
        candidates = [
            base / "data",
            base / "backend" / "data",
        ]
    else:
        candidates = [
            Path(__file__).parent.parent.parent / "data",
            Path(__file__).parent.parent / "data",
            Path.cwd() / "data",
        ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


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
    data_dir = resolve_data_dir()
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

    # 诗经 JSON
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
                    try_add(
                        clean[i: i + given_length],
                        sentence, sentence, source_library,
                        source_database_code="gcn_sj",
                        title=title, book=book,
                    )

    # 唐诗 JSON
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
    data_dir = resolve_data_dir() / "json"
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
        raise ValueError(f"未知数据库缩写: {token}")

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
    enable_eval: bool = True,
    enable_rank: bool = True,
    top_n: int = 100,
) -> dict:
    """Main generation entry point."""
    if seed is None:
        seed = random.randint(1, 10**9)

    data_dir = resolve_data_dir()
    selected_db_list = parse_database_selection(databases or ["all"])
    selected_db_set = set(selected_db_list)

    # Load data files
    allowed_names = load_allowed_name_set(
        data_dir / "Chinese_Names.dat",
        gender_filter=gender,
        given_length=given_length,
    )
    stroke_map = load_stroke_map(data_dir / "stoke.dat")
    excluded_set = load_excluded_chars(data_dir / "excluded_chars.txt")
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

    # Evaluation
    if enable_eval:
        try:
            from app.evaluator import SimpleEvaluator
            evaluator = SimpleEvaluator()
            for item in combined:
                item["evaluation"] = evaluator.evaluate(item.get("full_name", ""))
        except Exception:
            pass

    # Ranking
    if enable_rank and enable_eval:
        def rank_key(item):
            eval_data = item.get("evaluation")
            if eval_data and "metrics" in eval_data:
                return eval_data["metrics"].get("name_uniqueness", 0)
            return 0
        combined.sort(key=rank_key, reverse=True)
        combined = combined[:top_n]

    # Add rank score
    for item in combined:
        eval_data = item.get("evaluation")
        if eval_data and "metrics" in eval_data:
            item["rank_score"] = eval_data["metrics"].get("name_uniqueness", 0)

    settings = {
        "surname": surname,
        "gender": gender,
        "given_length": given_length,
        "count": count,
        "seed": seed,
        "excluded": excluded,
        "selected_databases": selected_db_list,
        "enable_eval": enable_eval,
        "enable_rank": enable_rank,
        "top_n": top_n,
    }

    return {
        "settings": settings,
        "candidates": combined,
        "total_generated": len(get_rows) + len(gushi_rows),
        "total_after_rank": len(combined),
    }
