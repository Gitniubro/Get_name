export interface GeneratedName {
  full_name: string;
  first_name: string;
  gender: string;
  stroke_total: number;
  source_repo: string;
  source_library: string;
  source_database_code: string;
  hit_sentence: string;
  original_content: string;
  author: string;
  title: string;
  book: string;
  dynasty: string;
  evaluation?: NameEvaluation;
  rank_score?: number;
}

export interface NameEvaluation {
  available: boolean;
  coverage: number;
  surname_info: Record<string, unknown>;
  metrics: Record<string, unknown>;
  per_char_metrics: Record<string, unknown>[];
  hints: string[];
  data_source: string;
}

export interface GenerateParams {
  surname: string;
  gender: '男' | '女' | '双' | '不限';
  given_length: 1 | 2;
  count: number;
  seed?: number;
  databases: string[];
  excluded: string;
  stroke_min: number;
  stroke_max: number;
  banned_pinyin: string[];
  bad_initials: string[];
  enable_eval: boolean;
  enable_rank: boolean;
  top_n: number;
}

export interface GenerateResponse {
  settings: Record<string, unknown>;
  candidates: GeneratedName[];
  total_generated: number;
  total_after_rank: number;
}
