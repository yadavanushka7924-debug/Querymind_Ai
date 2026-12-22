import React, { useState } from 'react';
import { Copy, Check, ChevronDown, ChevronUp, Zap } from 'lucide-react';

interface SQLCardProps {
  generatedSql: string;
  optimizedSql: string;
  optimizationChanges: string[];
  queryPlan: string;
}

function highlight(sql: string): string {
  const keywords = [
    'SELECT','FROM','WHERE','JOIN','LEFT','RIGHT','INNER','OUTER','ON','GROUP BY',
    'ORDER BY','HAVING','LIMIT','OFFSET','AS','AND','OR','NOT','IN','LIKE','IS',
    'NULL','COUNT','SUM','AVG','MAX','MIN','DISTINCT','WITH','UNION','CASE','WHEN',
    'THEN','ELSE','END','ROUND','STRFTIME','EXTRACT','DATE_FORMAT','TO_CHAR',
    'MONTH','YEAR','INSERT','UPDATE','DELETE','DROP','CREATE','ALTER','TRUNCATE',
    'EXISTS','BETWEEN','ASC','DESC','BY',
  ];
  let result = sql
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // strings in yellow
  result = result.replace(/'([^']*)'/g, '<span style="color:#F9A825">\'$1\'</span>');

  // comments in grey
  result = result.replace(/(--[^\n]*)/g, '<span style="color:#78909C;font-style:italic">$1</span>');

  // numbers
  result = result.replace(/\b(\d+)\b(?!<\/span>)/g, '<span style="color:#66BB6A">$1</span>');

  // keywords
  keywords.forEach(kw => {
    result = result.replace(
      new RegExp(`\\b(${kw})\\b(?![^<>]*>)`, 'gi'),
      '<span style="color:#42A5F5;font-weight:600">$1</span>'
    );
  });

  return result;
}

export const SQLCard: React.FC<SQLCardProps> = ({
  generatedSql,
  optimizedSql,
  optimizationChanges,
  queryPlan,
}) => {
  const [view, setView] = useState<'optimized' | 'original'>('optimized');
  const [copied, setCopied] = useState(false);
  const [showPlan, setShowPlan] = useState(false);

  const displaySql = view === 'optimized' ? (optimizedSql || generatedSql) : generatedSql;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(displaySql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {}
  };

  if (!generatedSql) return null;

  return (
    <div className="bg-white rounded-xl shadow-soft border border-surface-border overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-surface-border bg-navy-950">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Generated SQL</span>
          {/* Toggle */}
          {optimizedSql && optimizedSql !== generatedSql && (
            <div className="flex rounded-md overflow-hidden border border-navy-800 ml-2">
              <button
                onClick={() => setView('optimized')}
                className={`px-2 py-0.5 text-[10px] font-medium transition-colors
                  ${view === 'optimized' ? 'bg-accent text-white' : 'text-slate-400 hover:text-white'}`}
              >
                <Zap size={9} className="inline mr-0.5" />Optimized
              </button>
              <button
                onClick={() => setView('original')}
                className={`px-2 py-0.5 text-[10px] font-medium transition-colors
                  ${view === 'original' ? 'bg-slate-600 text-white' : 'text-slate-400 hover:text-white'}`}
              >
                Original
              </button>
            </div>
          )}
        </div>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1 text-xs text-slate-400 hover:text-white transition-colors px-2 py-1 rounded-md hover:bg-navy-800"
          title="Copy SQL"
        >
          {copied ? <Check size={12} className="text-accent" /> : <Copy size={12} />}
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>

      {/* Code block */}
      <div className="bg-[#0D1117] overflow-x-auto">
        <pre
          className="p-4 text-xs font-mono text-slate-300 leading-relaxed whitespace-pre-wrap"
          dangerouslySetInnerHTML={{ __html: highlight(displaySql) }}
        />
      </div>

      {/* Optimization changes */}
      {optimizationChanges.length > 0 && (
        <div className="px-4 py-3 bg-slate-50 border-t border-surface-border">
          <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
            Optimization Notes
          </p>
          <ul className="space-y-0.5">
            {optimizationChanges.map((c, i) => (
              <li key={i} className="flex items-start gap-1.5 text-xs text-slate-600">
                <Zap size={10} className="text-accent flex-shrink-0 mt-0.5" />
                {c}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Query plan toggle */}
      {queryPlan && (
        <div className="border-t border-surface-border">
          <button
            onClick={() => setShowPlan(v => !v)}
            className="w-full flex items-center justify-between px-4 py-2.5 text-xs text-slate-500 hover:bg-slate-50 transition-colors"
          >
            <span className="font-medium">Query Execution Plan</span>
            {showPlan ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
          {showPlan && (
            <pre className="px-4 pb-3 text-[10px] font-mono text-slate-500 leading-relaxed whitespace-pre-wrap border-t border-dashed border-slate-200 bg-slate-50">
              {queryPlan}
            </pre>
          )}
        </div>
      )}
    </div>
  );
};
