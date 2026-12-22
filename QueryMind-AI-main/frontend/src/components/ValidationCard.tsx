import React from 'react';
import { CheckCircle2, XCircle, ShieldAlert } from 'lucide-react';
import type { ValidationCheck } from '../types';

interface ValidationCardProps {
  checks: ValidationCheck[];
  status: string;
  error?: string | null;
}

const CHECK_ICONS: Record<string, React.ReactNode> = {
  'SQL Parser': '🔍',
  'Syntax Check': '📐',
  'Schema Check': '🗂️',
  'Permission Check': '🔑',
  'Read-only / Allowed Operations': '🛡️',
  'Safe Execution': '✅',
};

export const ValidationCard: React.FC<ValidationCardProps> = ({ checks, status, error }) => {
  const isBlocked = status === 'blocked';

  return (
    <div className={`bg-white rounded-xl shadow-soft border p-4 ${
      isBlocked ? 'border-red-300' : 'border-surface-border'
    }`}>
      <div className="flex items-center gap-2 mb-3">
        {isBlocked ? (
          <ShieldAlert size={16} className="text-red-500" />
        ) : (
          <CheckCircle2 size={16} className="text-accent" />
        )}
        <h2 className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
          Security & Validation
        </h2>
      </div>

      {/* Security block banner */}
      {isBlocked && error && (
        <div className="mb-3 p-3 rounded-lg bg-red-50 border border-red-200 flex items-start gap-2">
          <ShieldAlert className="text-red-500 flex-shrink-0 mt-0.5" size={16} />
          <div>
            <p className="text-xs font-semibold text-red-700">Query Blocked by Security Gatekeeper</p>
            <p className="text-xs text-red-600 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {/* Checks grid */}
      {checks.length === 0 ? (
        <p className="text-xs text-slate-400 italic">No validation checks run yet.</p>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
          {checks.map((chk, idx) => (
            <div
              key={idx}
              className={`flex items-start gap-2 p-2 rounded-lg text-xs border transition-all
                ${chk.passed
                  ? 'bg-accent/5 border-accent/20'
                  : 'bg-red-50 border-red-200'
                }
              `}
            >
              <span className="text-sm leading-none mt-0.5">
                {CHECK_ICONS[chk.name] ?? (chk.passed ? '✅' : '❌')}
              </span>
              <div className="min-w-0">
                <div className="flex items-center gap-1">
                  {chk.passed
                    ? <CheckCircle2 size={10} className="text-accent flex-shrink-0" />
                    : <XCircle size={10} className="text-red-500 flex-shrink-0" />
                  }
                  <span className={`font-semibold truncate ${chk.passed ? 'text-slate-700' : 'text-red-700'}`}>
                    {chk.name}
                  </span>
                </div>
                <p className={`text-[10px] mt-0.5 leading-snug line-clamp-2 ${
                  chk.passed ? 'text-slate-500' : 'text-red-600'
                }`}>
                  {chk.message}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
