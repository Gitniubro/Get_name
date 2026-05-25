import { Heart } from 'lucide-react';
import type { GeneratedName } from '../types';

interface Props {
  data: GeneratedName;
  familyName: string;
  index: number;
  isFavorited: boolean;
  onToggleFavorite: () => void;
}

export default function NameCard({ data, familyName, index, isFavorited, onToggleFavorite }: Props) {
  const { first_name, hit_sentence, book, title, author, dynasty, evaluation, rank_score } = data;

  const highlightSentence = () => {
    const chars = first_name.split('');
    return (
      <span>
        {hit_sentence.split('').map((char, i) => {
          const isNameChar = chars.includes(char);
          return (
            <span key={i} className={isNameChar ? 'text-matsu-primary font-bold' : ''}>
              {char}
            </span>
          );
        })}
      </span>
    );
  };

  return (
    <div
      className="bg-matsu-card rounded-xl p-5 shadow-md border border-matsu-border hover:border-matsu-primary transition-all duration-300 flex flex-col justify-between h-full relative animate-fade-in-up"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <button
        onClick={onToggleFavorite}
        className="absolute top-3 right-3 p-2 rounded-full hover:bg-matsu-primary/10 transition-colors"
        aria-label={isFavorited ? '取消收藏' : '收藏'}
      >
        <Heart
          className={`w-5 h-5 transition-all duration-300 ${
            isFavorited
              ? 'fill-matsu-primary text-matsu-primary scale-110'
              : 'text-matsu-border hover:text-matsu-primary'
          }`}
        />
      </button>

      <div className="text-center mb-3">
        <h3 className="text-3xl font-serif font-bold text-matsu-text">
          {familyName}{first_name}
        </h3>
        {rank_score !== undefined && (
          <span className="text-xs text-matsu-primary/70">独特性: {rank_score.toFixed(1)}</span>
        )}
      </div>

      <div className="text-center space-y-2">
        <p className="text-matsu-text text-base font-serif leading-relaxed">
          「{highlightSentence()}」
        </p>

        <div className="text-xs text-matsu-text/60 border-t border-matsu-border pt-2 mt-2">
          <p className="mb-1">
            {dynasty && <span className="text-matsu-primary/80">[{dynasty}]</span>} {author}
          </p>
          <p>
            《{title}》 • {book}
          </p>
        </div>

        {evaluation && evaluation.metrics && (
          <div className="text-xs text-matsu-text/50 bg-matsu-bg/60 rounded-lg p-2 mt-2">
            <div className="flex flex-wrap justify-center gap-x-3 gap-y-1">
              {Object.entries(evaluation.metrics).slice(3, 8).map(([k, v]) => (
                <span key={k}>
                  {k.replace(/_/g, '')}: {typeof v === 'number' ? v.toFixed(2) : v}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
