import { useState, useCallback } from 'react';
import { Sparkles, Heart, Trash2, Download } from 'lucide-react';
import type { GeneratedName, GenerateParams } from './types';
import { generateNames } from './utils/api';
import ControlPanel from './components/ControlPanel';
import NameCard from './components/NameCard';

function App() {
  const [names, setNames] = useState<GeneratedName[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [favorites, setFavorites] = useState<Set<string>>(() => {
    const saved = localStorage.getItem('get_name_favorites');
    return new Set(saved ? JSON.parse(saved) : []);
  });
  const [showFavorites, setShowFavorites] = useState(false);
  const [stats, setStats] = useState<{ total: number; ranked: number } | null>(null);

  const saveFavorites = (next: Set<string>) => {
    setFavorites(next);
    localStorage.setItem('get_name_favorites', JSON.stringify([...next]));
  };

  const toggleFavorite = useCallback((fullName: string) => {
    setFavorites((prev) => {
      const next = new Set(prev);
      if (next.has(fullName)) {
        next.delete(fullName);
      } else {
        next.add(fullName);
      }
      localStorage.setItem('get_name_favorites', JSON.stringify([...next]));
      return next;
    });
  }, []);

  const clearFavorites = () => {
    if (confirm('确定清空所有收藏吗？')) {
      saveFavorites(new Set());
    }
  };

  const exportFavorites = () => {
    const favList = names.filter((n) => favorites.has(n.full_name));
    if (favList.length === 0) {
      alert('没有可导出的收藏');
      return;
    }
    const data = JSON.stringify(favList, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `favorites_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleGenerate = async (params: GenerateParams) => {
    setLoading(true);
    setError(null);
    try {
      const res = await generateNames(params);
      setNames(res.candidates);
      setStats({ total: res.total_generated, ranked: res.total_after_rank });
      setShowFavorites(false);
    } catch (err: any) {
      setError(err.message || '生成失败');
    } finally {
      setLoading(false);
    }
  };

  const displayNames = showFavorites
    ? names.filter((n) => favorites.has(n.full_name))
    : names;

  return (
    <div className="min-h-screen bg-matsu-bg text-matsu-text font-serif selection:bg-matsu-primary/30">
      <div className="max-w-5xl mx-auto px-4 py-6">
        {/* Header */}
        <header className="text-center mb-8">
          <h1 className="text-3xl md:text-4xl font-bold text-matsu-primary tracking-tight flex items-center justify-center gap-2 mb-2">
            <Sparkles className="w-7 h-7" />
            get_name
          </h1>
          <p className="text-matsu-text/70 text-sm">
            翻阅经典，与一个好名字不期而遇
          </p>
          <p className="text-matsu-text/50 text-xs mt-1">
            整合诗经 · 楚辞 · 唐诗 · 宋词 · 乐府 · 古诗 · 辞赋
          </p>
        </header>

        {/* Control Panel */}
        <ControlPanel onGenerate={handleGenerate} loading={loading} />

        {/* Stats */}
        {stats && !showFavorites && (
          <div className="text-center text-xs text-matsu-text/50 mt-3">
            生成 {stats.total} 条，排序后保留 {stats.ranked} 条
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-center text-sm">
            {error}
          </div>
        )}

        {/* Toolbar */}
        {names.length > 0 && (
          <div className="flex justify-center items-center gap-4 mt-6 mb-4">
            <button
              onClick={() => setShowFavorites(false)}
              className={`text-sm px-4 py-1.5 rounded-full border transition-colors ${
                !showFavorites
                  ? 'bg-matsu-primary text-white border-matsu-primary'
                  : 'bg-white/60 text-matsu-text border-matsu-border hover:border-matsu-primary'
              }`}
            >
              全部结果 ({names.length})
            </button>
            <button
              onClick={() => setShowFavorites(true)}
              className={`text-sm px-4 py-1.5 rounded-full border transition-colors flex items-center gap-1 ${
                showFavorites
                  ? 'bg-matsu-primary text-white border-matsu-primary'
                  : 'bg-white/60 text-matsu-text border-matsu-border hover:border-matsu-primary'
              }`}
            >
              <Heart className="w-3.5 h-3.5" />
              收藏 ({favorites.size})
            </button>
            {favorites.size > 0 && (
              <>
                <button
                  onClick={exportFavorites}
                  className="text-sm px-3 py-1.5 rounded-full border border-matsu-border bg-white/60 hover:border-matsu-primary transition-colors flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" />
                  导出
                </button>
                <button
                  onClick={clearFavorites}
                  className="text-sm px-3 py-1.5 rounded-full border border-matsu-border bg-white/60 hover:border-red-400 hover:text-red-500 transition-colors flex items-center gap-1"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  清空
                </button>
              </>
            )}
          </div>
        )}

        {/* Name Cards Grid */}
        {displayNames.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {displayNames.map((name, index) => (
              <NameCard
                key={`${name.full_name}-${index}`}
                data={name}
                familyName={name.full_name[0]}
                index={index}
                isFavorited={favorites.has(name.full_name)}
                onToggleFavorite={() => toggleFavorite(name.full_name)}
              />
            ))}
          </div>
        ) : (
          !loading &&
          names.length === 0 && (
            <div className="text-center text-matsu-text/40 mt-16 text-sm">
              点击「起名」开始生成
            </div>
          )
        )}

        {showFavorites && displayNames.length === 0 && (
          <div className="text-center text-matsu-text/40 mt-16 text-sm">
            暂无收藏，点击名字卡片上的爱心收藏
          </div>
        )}

        {/* Footer */}
        <footer className="mt-16 text-center text-matsu-text/40 text-xs space-y-1">
          <p>© {new Date().getFullYear()} get_name | 诗词数据来源于开源项目</p>
          <p>整合 gushi_namer + get_chinese_name + poetic-chinese-names</p>
        </footer>
      </div>
    </div>
  );
}

export default App;
