import { useState } from 'react';
import { Sparkles, Settings2, ChevronDown, ChevronUp } from 'lucide-react';
import type { GenerateParams } from '../types';

const DATABASE_GROUPS = {
  get_chinese_name: [
    { code: 'gcn_sj', display: '诗经' },
    { code: 'gcn_ts', display: '唐诗' },
  ],
  gushi_namer: [
    { code: 'gsn_sj', display: '诗经' },
    { code: 'gsn_cc', display: '楚辞' },
    { code: 'gsn_ts', display: '唐诗' },
    { code: 'gsn_sc', display: '宋词' },
    { code: 'gsn_yf', display: '乐府' },
    { code: 'gsn_gs', display: '古诗' },
    { code: 'gsn_cf', display: '辞赋' },
  ],
};

interface Props {
  onGenerate: (params: GenerateParams) => void;
  loading: boolean;
}

export default function ControlPanel({ onGenerate, loading }: Props) {
  const [surname, setSurname] = useState('王');
  const [gender, setGender] = useState<'男' | '女' | '双' | '不限'>('男');
  const [givenLength, setGivenLength] = useState<1 | 2>(2);
  const [count, setCount] = useState(50);
  const [selectedDbs, setSelectedDbs] = useState<string[]>(['all']);
  const [excluded, setExcluded] = useState('');
  const [strokeMin, setStrokeMin] = useState(0);
  const [strokeMax, setStrokeMax] = useState(200);
  const [enableEval, setEnableEval] = useState(true);
  const [enableRank, setEnableRank] = useState(true);
  const [topN, setTopN] = useState(100);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const toggleDb = (code: string) => {
    if (code === 'all') {
      setSelectedDbs(['all']);
      return;
    }
    setSelectedDbs((prev) => {
      const next = prev.filter((c) => c !== 'all');
      if (next.includes(code)) {
        const filtered = next.filter((c) => c !== code);
        return filtered.length === 0 ? ['all'] : filtered;
      }
      return [...next, code];
    });
  };

  const handleGenerate = () => {
    onGenerate({
      surname: surname.trim() || '王',
      gender,
      given_length: givenLength,
      count,
      databases: selectedDbs,
      excluded,
      stroke_min: strokeMin,
      stroke_max: strokeMax,
      banned_pinyin: [],
      bad_initials: [],
      enable_eval: enableEval,
      enable_rank: enableRank,
      top_n: topN,
    });
  };

  return (
    <div className="bg-matsu-card/50 rounded-2xl p-5 md:p-6 border border-matsu-border backdrop-blur-sm space-y-4">
      <div className="flex flex-wrap items-end gap-4 justify-center">
        {/* 姓氏 */}
        <div className="flex flex-col items-center">
          <label className="text-xs text-matsu-text/60 mb-1">姓氏</label>
          <input
            type="text"
            value={surname}
            onChange={(e) => setSurname(e.target.value.slice(0, 2))}
            className="w-16 text-center text-xl font-bold bg-white/60 border border-matsu-border rounded-lg px-2 py-1 focus:outline-none focus:border-matsu-primary"
          />
        </div>

        {/* 性别 */}
        <div className="flex flex-col items-center">
          <label className="text-xs text-matsu-text/60 mb-1">性别</label>
          <select
            value={gender}
            onChange={(e) => setGender(e.target.value as typeof gender)}
            className="bg-white/60 border border-matsu-border rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:border-matsu-primary"
          >
            <option value="男">男</option>
            <option value="女">女</option>
            <option value="双">双</option>
            <option value="不限">不限</option>
          </select>
        </div>

        {/* 字数 */}
        <div className="flex flex-col items-center">
          <label className="text-xs text-matsu-text/60 mb-1">字数</label>
          <select
            value={givenLength}
            onChange={(e) => setGivenLength(Number(e.target.value) as 1 | 2)}
            className="bg-white/60 border border-matsu-border rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:border-matsu-primary"
          >
            <option value={2}>双字</option>
            <option value={1}>单字</option>
          </select>
        </div>

        {/* 数量 */}
        <div className="flex flex-col items-center">
          <label className="text-xs text-matsu-text/60 mb-1">数量</label>
          <input
            type="number"
            min={1}
            max={1000}
            value={count}
            onChange={(e) => setCount(Math.max(1, Math.min(1000, Number(e.target.value))))}
            className="w-20 text-center bg-white/60 border border-matsu-border rounded-lg px-2 py-1.5 text-sm focus:outline-none focus:border-matsu-primary"
          />
        </div>

        {/* 生成按钮 */}
        <button
          onClick={handleGenerate}
          disabled={loading}
          className="px-6 py-2 bg-matsu-primary hover:bg-matsu-primaryHover text-white rounded-full font-bold text-base shadow-md transition-all transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100 flex items-center gap-2 h-[42px]"
        >
          {loading ? '生成中...' : '起名'}
          {!loading && <Sparkles className="w-4 h-4" />}
        </button>
      </div>

      {/* 数据库选择 */}
      <div className="flex flex-wrap justify-center gap-2">
        <button
          onClick={() => toggleDb('all')}
          className={`px-3 py-1 rounded-full text-sm border transition-colors ${
            selectedDbs.includes('all')
              ? 'bg-matsu-primary text-white border-matsu-primary'
              : 'bg-white/60 text-matsu-text border-matsu-border hover:border-matsu-primary'
          }`}
        >
          全部
        </button>
        {Object.entries(DATABASE_GROUPS).map(([repo, dbs]) =>
          dbs.map((db) => (
            <button
              key={db.code}
              onClick={() => toggleDb(db.code)}
              className={`px-3 py-1 rounded-full text-sm border transition-colors ${
                selectedDbs.includes(db.code)
                  ? 'bg-matsu-primary text-white border-matsu-primary'
                  : 'bg-white/60 text-matsu-text border-matsu-border hover:border-matsu-primary'
              }`}
            >
              {db.display}
              <span className="text-xs opacity-60 ml-1">
                {repo === 'get_chinese_name' ? '(精)' : '(广)'}
              </span>
            </button>
          ))
        )}
      </div>

      {/* 高级选项 */}
      <div className="flex justify-center">
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="flex items-center gap-1 text-sm text-matsu-text/60 hover:text-matsu-primary transition-colors"
        >
          <Settings2 className="w-4 h-4" />
          高级选项
          {showAdvanced ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>
      </div>

      {showAdvanced && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 pt-2 border-t border-matsu-border/50">
          <div className="flex flex-col">
            <label className="text-xs text-matsu-text/60 mb-1">禁用字</label>
            <input
              type="text"
              value={excluded}
              onChange={(e) => setExcluded(e.target.value)}
              placeholder="输入要禁用的字"
              className="bg-white/60 border border-matsu-border rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:border-matsu-primary"
            />
          </div>

          <div className="flex flex-col">
            <label className="text-xs text-matsu-text/60 mb-1">笔画范围</label>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={0}
                max={200}
                value={strokeMin}
                onChange={(e) => setStrokeMin(Number(e.target.value))}
                className="w-16 text-center bg-white/60 border border-matsu-border rounded-lg px-2 py-1.5 text-sm"
              />
              <span className="text-matsu-text/40">-</span>
              <input
                type="number"
                min={0}
                max={200}
                value={strokeMax}
                onChange={(e) => setStrokeMax(Number(e.target.value))}
                className="w-16 text-center bg-white/60 border border-matsu-border rounded-lg px-2 py-1.5 text-sm"
              />
            </div>
          </div>

          <div className="flex flex-col">
            <label className="text-xs text-matsu-text/60 mb-1">排序保留数</label>
            <input
              type="number"
              min={1}
              max={1000}
              value={topN}
              onChange={(e) => setTopN(Math.max(1, Number(e.target.value)))}
              className="w-20 bg-white/60 border border-matsu-border rounded-lg px-3 py-1.5 text-sm"
            />
          </div>

          <div className="flex items-end gap-4">
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={enableEval}
                onChange={(e) => setEnableEval(e.target.checked)}
                className="accent-matsu-primary"
              />
              统计评估
            </label>
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={enableRank}
                onChange={(e) => setEnableRank(e.target.checked)}
                className="accent-matsu-primary"
              />
              排序
            </label>
          </div>
        </div>
      )}
    </div>
  );
}
