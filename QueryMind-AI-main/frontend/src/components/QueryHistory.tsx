import React from 'react';
import { Trash2, Clock, CheckCircle2, XCircle, ShieldAlert } from 'lucide-react';
import type { HistoryItem } from '../types';

interface QueryHistoryProps {
  history: HistoryItem[];
  isLoading: boolean;
  onSelect: (item: HistoryItem) => void;
  onDelete: (id: number) => void;
  onClearAll: () => void;
}

function timeAgo(ts: string): string {
  const diff = Date.now() - new Date(ts).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

const StatusIcon: React.FC<{ status: string }> = ({ status }) => {
  if (status === 'success') return <CheckCircle2 size={11} className="text-accent" />;
  if (status === 'blocked') return <ShieldAlert size={11} className="text-red-500" />;
  return <XCircle size={11} className="text-orange-500" />;
};

export const QueryHistory: React.FC<QueryHistoryProps> = ({
  history,
  isLoading,
  onSelect,
  onDelete,
  onClearAll,
}) => {
  if (isLoading) {
    return (
      <div className="space-y-2 p-3 animate-pulse">
        {[1, 2, 3].map(i => <div key={i} className="h-10 bg-slate-100 rounded-lg" />)}
      </div>
    );
  }

  if (!history.length) {
    return (
      <div className="p-4 text-center">
        <Clock size={24} className="text-slate-200 mx-auto mb-2" />
        <p className="text-xs text-slate-400">No queries yet. Ask your first question!</p>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between px-3 pb-1">
        <span className="text-[10px] text-slate-400">{history.length} queries</span>
        <button
          onClick={onClearAll}
          className="text-[10px] text-red-400 hover:text-red-600 transition-colors"
          title="Clear all history"
        >
          Clear all
        </button>
      </div>
      <div className="space-y-1">
        {history.map(item => (
          <div
            key={item.id}
            className="group flex items-start gap-2 px-3 py-2 rounded-lg hover:bg-slate-50 cursor-pointer transition-colors"
            onClick={() => onSelect(item)}
          >
            <StatusIcon status={item.status} />
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-slate-700 truncate leading-tight">
                {item.question}
              </p>
              <p className="text-[10px] text-slate-400 mt-0.5">
                {timeAgo(item.timestamp)} · {item.row_count} rows
              </p>
            </div>
            <button
              onClick={e => { e.stopPropagation(); onDelete(item.id); }}
              className="opacity-0 group-hover:opacity-100 p-1 rounded hover:text-red-500 transition-all text-slate-400 flex-shrink-0"
              title="Delete"
            >
              <Trash2 size={11} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
