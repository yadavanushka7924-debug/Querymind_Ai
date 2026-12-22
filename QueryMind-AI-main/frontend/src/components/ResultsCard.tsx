import React, { useState, useMemo } from 'react';
import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, Tooltip,
  XAxis, YAxis, CartesianGrid, Legend, ResponsiveContainer,
} from 'recharts';
import { Download, BarChart2, LineChart as LineIcon, PieChart as PieIcon, Table2 } from 'lucide-react';
import type { QueryResponse } from '../types';

const COLORS = ['#1FA463', '#4B2E9E', '#0B1F4B', '#F59E0B', '#EF4444', '#06B6D4', '#8B5CF6', '#EC4899'];

interface ResultsCardProps {
  result: QueryResponse;
}

type TabType = 'table' | 'chart' | 'explanation';
type ChartType = 'bar' | 'line' | 'pie';

function formatValue(val: any): string {
  if (val === null || val === undefined) return '—';
  if (typeof val === 'number') return val.toLocaleString('en-IN', { maximumFractionDigits: 2 });
  return String(val);
}

function downloadCSV(columns: string[], rows: Record<string, any>[]) {
  const header = columns.join(',');
  const body = rows.map(r => columns.map(c => JSON.stringify(formatValue(r[c]))).join(','));
  const csv = [header, ...body].join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'querymind_results.csv';
  a.click();
  URL.revokeObjectURL(url);
}

const ROWS_PER_PAGE = 15;

export const ResultsCard: React.FC<ResultsCardProps> = ({ result }) => {
  const [tab, setTab] = useState<TabType>('table');
  const [chartType, setChartType] = useState<ChartType>(
    (result.chart === 'line' ? 'line' : result.chart === 'pie' ? 'pie' : 'bar') as ChartType
  );
  const [page, setPage] = useState(0);
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');

  const { columns, rows, row_count, chart, explanation, execution_time_ms, attempts } = result;

  // Sort logic
  const sortedRows = useMemo(() => {
    if (!sortCol) return rows;
    return [...rows].sort((a, b) => {
      const av = a[sortCol], bv = b[sortCol];
      const cmp = typeof av === 'number' && typeof bv === 'number'
        ? av - bv
        : String(av).localeCompare(String(bv));
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [rows, sortCol, sortDir]);

  const pageRows = sortedRows.slice(page * ROWS_PER_PAGE, (page + 1) * ROWS_PER_PAGE);
  const totalPages = Math.ceil(sortedRows.length / ROWS_PER_PAGE);

  const handleSort = (col: string) => {
    if (sortCol === col) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortCol(col); setSortDir('desc'); }
  };

  // Chart data preparation
  const chartData = useMemo(() => {
    return rows.slice(0, 50).map(r => {
      const entry: Record<string, any> = {};
      columns.forEach(c => { entry[c] = r[c]; });
      return entry;
    });
  }, [rows, columns]);

  const numericCols = columns.filter(c => rows[0] && typeof rows[0][c] === 'number');
  const labelCol = columns.find(c => typeof rows[0]?.[c] === 'string') ?? columns[0];
  const valueCol = numericCols[0] ?? columns[1];

  const renderChart = () => {
    if (!rows.length || !valueCol) return (
      <p className="text-sm text-slate-400 text-center py-10">No numeric data to chart.</p>
    );

    if (chartType === 'line') {
      return (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={chartData} margin={{ top: 5, right: 20, left: 10, bottom: 40 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey={labelCol} tick={{ fontSize: 11 }} angle={-30} textAnchor="end" />
            <YAxis tick={{ fontSize: 11 }} tickFormatter={v => typeof v === 'number' ? v.toLocaleString('en-IN') : v} />
            <Tooltip formatter={(v: any) => typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : v} />
            <Legend />
            {numericCols.slice(0, 3).map((col, i) => (
              <Line key={col} type="monotone" dataKey={col} stroke={COLORS[i]} strokeWidth={2} dot={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      );
    }

    if (chartType === 'pie') {
      return (
        <ResponsiveContainer width="100%" height={280}>
          <PieChart>
            <Pie data={chartData} dataKey={valueCol} nameKey={labelCol} cx="50%" cy="50%" outerRadius={100} label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(1)}%`} labelLine={false}>
              {chartData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip formatter={(v: any) => typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : v} />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      );
    }

    // Bar (default)
    return (
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={chartData} margin={{ top: 5, right: 20, left: 10, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey={labelCol} tick={{ fontSize: 11 }} angle={-30} textAnchor="end" />
          <YAxis tick={{ fontSize: 11 }} tickFormatter={v => typeof v === 'number' ? v.toLocaleString('en-IN') : v} />
          <Tooltip formatter={(v: any) => typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : v} />
          <Legend />
          {numericCols.slice(0, 3).map((col, i) => (
            <Bar key={col} dataKey={col} fill={COLORS[i]} radius={[4, 4, 0, 0]} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    );
  };

  return (
    <div className="bg-white rounded-xl shadow-soft border border-surface-border overflow-hidden">
      {/* Stats row */}
      <div className="flex items-center gap-4 px-4 py-2.5 bg-gradient-to-r from-navy-950 to-navy-800 text-white text-xs">
        <span className="flex items-center gap-1.5">
          <span className="text-slate-400">Rows</span>
          <span className="font-semibold text-accent">{row_count.toLocaleString()}</span>
        </span>
        <span className="text-slate-600">|</span>
        <span className="flex items-center gap-1.5">
          <span className="text-slate-400">Time</span>
          <span className="font-semibold text-white">{execution_time_ms < 1000 ? `${execution_time_ms.toFixed(0)}ms` : `${(execution_time_ms/1000).toFixed(1)}s`}</span>
        </span>
        {attempts > 1 && (
          <>
            <span className="text-slate-600">|</span>
            <span className="flex items-center gap-1.5">
              <span className="text-slate-400">Corrections</span>
              <span className="font-semibold text-yellow-400">{attempts - 1}</span>
            </span>
          </>
        )}
      </div>

      {/* Tabs */}
      <div className="flex border-b border-surface-border">
        {(['table', 'chart', 'explanation'] as TabType[]).map(t => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-5 py-2.5 text-xs font-semibold capitalize transition-colors border-b-2 -mb-px
              ${tab === t ? 'border-accent text-accent' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
          >
            {t === 'table' ? '📊 Table' : t === 'chart' ? '📈 Chart' : '💬 Explanation'}
          </button>
        ))}
        {tab === 'table' && rows.length > 0 && (
          <button
            onClick={() => downloadCSV(columns, rows)}
            className="ml-auto mr-3 my-1.5 flex items-center gap-1 text-xs text-slate-500 hover:text-accent px-2 py-1 rounded transition-colors"
            title="Export CSV"
          >
            <Download size={12} /> CSV
          </button>
        )}
        {tab === 'chart' && (
          <div className="ml-auto flex items-center gap-1 mr-3 my-1.5">
            {(['bar', 'line', 'pie'] as ChartType[]).map(ct => {
              const Icon = ct === 'bar' ? BarChart2 : ct === 'line' ? LineIcon : PieIcon;
              return (
                <button
                  key={ct}
                  onClick={() => setChartType(ct)}
                  title={ct.charAt(0).toUpperCase() + ct.slice(1) + ' chart'}
                  className={`p-1.5 rounded-md transition-colors ${chartType === ct ? 'bg-accent text-white' : 'text-slate-400 hover:text-slate-700'}`}
                >
                  <Icon size={13} />
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Content */}
      <div>
        {/* Table */}
        {tab === 'table' && (
          <div className="overflow-x-auto">
            {rows.length === 0 ? (
              <p className="text-sm text-slate-400 text-center py-10">No results returned.</p>
            ) : (
              <>
                <table className="w-full text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-50 border-b border-surface-border">
                      {columns.map(col => (
                        <th
                          key={col}
                          onClick={() => handleSort(col)}
                          className="text-left px-4 py-2.5 font-semibold text-slate-600 cursor-pointer select-none hover:text-navy-900 whitespace-nowrap"
                        >
                          {col}
                          {sortCol === col && (
                            <span className="ml-1 text-accent">{sortDir === 'asc' ? '↑' : '↓'}</span>
                          )}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {pageRows.map((row, ri) => (
                      <tr key={ri} className="border-b border-slate-100 hover:bg-slate-50 transition-colors">
                        {columns.map(col => (
                          <td key={col} className="px-4 py-2 text-slate-700 whitespace-nowrap max-w-[200px] truncate">
                            {typeof row[col] === 'number'
                              ? row[col].toLocaleString('en-IN', { maximumFractionDigits: 2 })
                              : formatValue(row[col])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex items-center justify-between px-4 py-2 border-t border-surface-border bg-slate-50">
                    <span className="text-xs text-slate-400">
                      Showing {page * ROWS_PER_PAGE + 1}–{Math.min((page + 1) * ROWS_PER_PAGE, row_count)} of {row_count} rows
                    </span>
                    <div className="flex gap-1">
                      <button onClick={() => setPage(p => Math.max(0, p - 1))} disabled={page === 0}
                        className="px-2 py-1 text-xs rounded border border-slate-200 disabled:opacity-30 hover:bg-slate-100">←</button>
                      <span className="px-2 py-1 text-xs">{page + 1}/{totalPages}</span>
                      <button onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))} disabled={page === totalPages - 1}
                        className="px-2 py-1 text-xs rounded border border-slate-200 disabled:opacity-30 hover:bg-slate-100">→</button>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* Chart */}
        {tab === 'chart' && (
          <div className="p-4">
            {chart === 'none' && rows.length <= 1
              ? <p className="text-sm text-slate-400 text-center py-10">Chart not available for this result type.</p>
              : renderChart()
            }
          </div>
        )}

        {/* Explanation */}
        {tab === 'explanation' && (
          <div className="p-5">
            <div className="flex items-start gap-3">
              <div className="p-2 bg-accent/10 rounded-lg flex-shrink-0">
                <span className="text-lg">🤖</span>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{explanation}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
