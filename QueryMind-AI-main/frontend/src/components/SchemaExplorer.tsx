import React, { useState } from 'react';
import { ChevronDown, ChevronRight, Database, Key, Link2 } from 'lucide-react';
import type { TableMetadata } from '../types';

interface SchemaExplorerProps {
  tables: TableMetadata[];
  isLoading: boolean;
}

const TYPE_BADGE: Record<string, string> = {
  INTEGER: 'bg-blue-50 text-blue-700',
  FLOAT: 'bg-purple-50 text-purple-700',
  VARCHAR: 'bg-green-50 text-green-700',
  TEXT: 'bg-green-50 text-green-700',
  DATE: 'bg-orange-50 text-orange-700',
  DATETIME: 'bg-orange-50 text-orange-700',
  BOOLEAN: 'bg-red-50 text-red-700',
};

function getTypeColor(type: string): string {
  for (const [key, cls] of Object.entries(TYPE_BADGE)) {
    if (type.toUpperCase().startsWith(key)) return cls;
  }
  return 'bg-slate-100 text-slate-500';
}

function shortType(type: string): string {
  if (type.includes('(')) return type.split('(')[0].toUpperCase();
  return type.toUpperCase().replace('VARCHAR', 'TEXT');
}

export const SchemaExplorer: React.FC<SchemaExplorerProps> = ({ tables, isLoading }) => {
  const [expanded, setExpanded] = useState<Set<string>>(new Set());

  const toggle = (name: string) => setExpanded(prev => {
    const next = new Set(prev);
    next.has(name) ? next.delete(name) : next.add(name);
    return next;
  });

  if (isLoading) {
    return (
      <div className="p-3 space-y-2 animate-pulse">
        {[1, 2, 3].map(i => (
          <div key={i} className="h-9 bg-slate-100 rounded-lg" />
        ))}
      </div>
    );
  }

  if (!tables.length) {
    return <p className="text-xs text-slate-400 p-3">No tables found.</p>;
  }

  return (
    <div className="space-y-1">
      {tables.map(table => {
        const isOpen = expanded.has(table.name);
        return (
          <div key={table.name} className="rounded-lg overflow-hidden border border-slate-100">
            <button
              onClick={() => toggle(table.name)}
              className="w-full flex items-center justify-between px-3 py-2 text-left hover:bg-slate-50 transition-colors"
            >
              <div className="flex items-center gap-2 min-w-0">
                <Database size={12} className="text-navy-700 flex-shrink-0" />
                <span className="text-xs font-semibold text-navy-900 truncate">{table.name}</span>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0 ml-2">
                <span className="text-[10px] text-slate-400">{table.row_count.toLocaleString()} rows</span>
                {isOpen ? <ChevronDown size={12} className="text-slate-400" /> : <ChevronRight size={12} className="text-slate-400" />}
              </div>
            </button>

            {isOpen && (
              <div className="bg-slate-50 border-t border-slate-100 py-1">
                {table.columns.map(col => (
                  <div key={col.name} className="flex items-center gap-2 px-3 py-1">
                    {col.is_primary
                      ? <Key size={10} className="text-yellow-500 flex-shrink-0" />
                      : col.foreign_key
                        ? <Link2 size={10} className="text-brandpurple flex-shrink-0" />
                        : <span className="w-2.5 flex-shrink-0" />
                    }
                    <span className={`text-[10px] font-medium ${col.is_primary ? 'text-yellow-700' : 'text-slate-700'}`}>
                      {col.name}
                    </span>
                    <span className={`ml-auto px-1 py-0.5 rounded text-[9px] font-medium ${getTypeColor(col.type)}`}>
                      {shortType(col.type)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
