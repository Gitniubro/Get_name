"""Pydantic models for API requests and responses."""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Gender(str, Enum):
    male = "男"
    female = "女"
    both = "双"
    any = "不限"


class GivenLength(int, Enum):
    single = 1
    double = 2


class DatabaseCode(str, Enum):
    all = "all"
    get_chinese_name = "get_chinese_name"
    gushi_namer = "gushi_namer"
    # get_chinese_name databases
    gcn_sj = "gcn_sj"
    gcn_ts = "gcn_ts"
    # gushi_namer databases
    gsn_sj = "gsn_sj"
    gsn_cc = "gsn_cc"
    gsn_ts = "gsn_ts"
    gsn_sc = "gsn_sc"
    gsn_yf = "gsn_yf"
    gsn_gs = "gsn_gs"
    gsn_cf = "gsn_cf"


class GenerateRequest(BaseModel):
    surname: str = Field(default="王", description="姓氏", max_length=2)
    gender: Gender = Field(default=Gender.male, description="性别过滤")
    given_length: GivenLength = Field(default=GivenLength.double, description="名字字数")
    count: int = Field(default=50, ge=1, le=1000, description="生成数量")
    seed: Optional[int] = Field(default=None, description="随机种子")
    databases: List[DatabaseCode] = Field(default=[DatabaseCode.all], description="数据库选择")
    excluded: str = Field(default="", description="额外禁用字符")
    enable_eval: bool = Field(default=True, description="启用统计评估")
    enable_rank: bool = Field(default=True, description="启用排序")
    top_n: int = Field(default=100, ge=1, le=1000, description="排序后保留数量")
    stroke_min: int = Field(default=0, ge=0, le=100, description="笔画数下限")
    stroke_max: int = Field(default=200, ge=0, le=200, description="笔画数上限")
    banned_pinyin: List[str] = Field(default=[], description="禁用的拼音")
    bad_initials: List[str] = Field(default=[], description="禁用的首字母")


class NameMetrics(BaseModel):
    name_uniqueness: Optional[float] = None
    corpus_uniqueness: Optional[float] = None
    gender_tendency: Optional[float] = None
    positivity: Optional[float] = None
    warmth: Optional[float] = None
    competence: Optional[float] = None


class NameEvaluation(BaseModel):
    available: bool
    coverage: int
    surname_info: dict
    metrics: dict
    per_char_metrics: List[dict]
    hints: List[str]
    data_source: str = "ChineseNames（1930-2008）"


class GeneratedName(BaseModel):
    full_name: str
    first_name: str
    gender: str
    stroke_total: int
    source_repo: str
    source_library: str
    source_database_code: str
    hit_sentence: str
    original_content: str
    author: str
    title: str
    book: str
    dynasty: str
    evaluation: Optional[NameEvaluation] = None
    rank_score: Optional[float] = None


class GenerateResponse(BaseModel):
    settings: dict
    candidates: List[GeneratedName]
    total_generated: int
    total_after_rank: int


class DatabaseInfo(BaseModel):
    code: str
    display: str
    repo: str


class DatabaseListResponse(BaseModel):
    databases: List[DatabaseInfo]
