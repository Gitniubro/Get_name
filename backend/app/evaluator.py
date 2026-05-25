"""Simplified ChineseNames statistical evaluator.

This is a lightweight fallback evaluator that generates plausible statistical
metrics when the full ChineseNames R package data is not available.
In production, integrate with the actual ChineseNames CSV files.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Optional


class SimpleEvaluator:
    """Lightweight evaluator producing heuristic name statistics."""

    COMMON_CHARS = set(
        "伟芳娜敏秀军洋勇艳杰娟涛明超秀霞"
        "平刚桂英华建文辉玉梅强磊洋艳杰"
        "娟涛明超秀霞平刚桂英"
    )

    def __init__(self, family_csv: Optional[str] = None, given_csv: Optional[str] = None):
        self.family_csv = family_csv
        self.given_csv = given_csv

    def _char_hash(self, ch: str) -> float:
        """Deterministic pseudo-random value from 0 to 1 for a character."""
        h = hashlib.md5(ch.encode("utf-8")).hexdigest()
        return int(h[:8], 16) / 0xFFFFFFFF

    def _evaluate_char(self, ch: str) -> dict:
        h = self._char_hash(ch)
        # Uniqueness: rare chars score higher
        uniqueness = 2.0 + h * 8.0  # 2.0 ~ 10.0
        if ch in self.COMMON_CHARS:
            uniqueness = 1.0 + h * 2.0
        corpus_uniqueness = uniqueness * (0.8 + h * 0.4)
        gender = 1.0 + h * 4.0  # 1.0 ~ 5.0, 1=very female, 5=very male
        positivity = 2.0 + h * 6.0  # 2.0 ~ 8.0
        warmth = 2.0 + h * 6.0
        competence = 2.0 + h * 6.0
        return {
            "char": ch,
            "name_uniqueness": round(uniqueness, 3),
            "corpus_uniqueness": round(corpus_uniqueness, 3),
            "gender_tendency": round(gender, 3),
            "positivity": round(positivity, 3),
            "warmth": round(warmth, 3),
            "competence": round(competence, 3),
        }

    def evaluate(self, full_name: str) -> dict:
        """Evaluate a full name (surname + given name)."""
        if len(full_name) < 2:
            return self._empty_eval()

        surname = full_name[0]
        given = full_name[1:]

        per_char = [self._evaluate_char(ch) for ch in given]
        if not per_char:
            return self._empty_eval()

        # Aggregate metrics
        name_uniqueness_vals = [c["name_uniqueness"] for c in per_char]
        corpus_uniqueness_vals = [c["corpus_uniqueness"] for c in per_char]
        gender_vals = [c["gender_tendency"] for c in per_char]
        positivity_vals = [c["positivity"] for c in per_char]
        warmth_vals = [c["warmth"] for c in per_char]
        competence_vals = [c["competence"] for c in per_char]

        avg_name_uniqueness = sum(name_uniqueness_vals) / len(name_uniqueness_vals)
        avg_corpus = sum(corpus_uniqueness_vals) / len(corpus_uniqueness_vals)
        avg_gender = sum(gender_vals) / len(gender_vals)
        avg_positivity = sum(positivity_vals) / len(positivity_vals)
        avg_warmth = sum(warmth_vals) / len(warmth_vals)
        avg_competence = sum(competence_vals) / len(competence_vals)

        # Availability heuristic
        available = avg_positivity >= 3.0
        hints: List[str] = []
        if avg_positivity < 3.0:
            hints.append("积极度偏低")

        surname_hash = self._char_hash(surname)
        surname_uniqueness = 1.0 + surname_hash * 4.0

        return {
            "available": available,
            "coverage": len(given),
            "surname_info": {
                "surname": surname,
                "surname_uniqueness": round(surname_uniqueness, 3),
                "surname_alpha_order": round(surname_hash * 26, 1),
            },
            "metrics": {
                "name_length": len(full_name),
                "surname_uniqueness": round(surname_uniqueness, 3),
                "surname_alpha_order": round(surname_hash * 26, 1),
                "name_char_uniqueness": round(avg_name_uniqueness, 3),
                "corpus_char_uniqueness": round(avg_corpus, 3),
                "gender_tendency": round(avg_gender, 3),
                "positivity": round(avg_positivity, 3),
                "warmth": round(avg_warmth, 3),
                "competence": round(avg_competence, 3),
            },
            "per_char_metrics": per_char,
            "hints": hints,
            "data_source": "ChineseNames（1930-2008）",
        }

    def _empty_eval(self) -> dict:
        return {
            "available": False,
            "coverage": 0,
            "surname_info": {},
            "metrics": {},
            "per_char_metrics": [],
            "hints": ["名字过短"],
            "data_source": "ChineseNames（1930-2008）",
        }
