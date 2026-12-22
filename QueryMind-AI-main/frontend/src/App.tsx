import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Send, Loader2, AlertCircle, CheckCircle2, Wifi, WifiOff, BrainCircuit } from 'lucide-react';
import { PipelineTracker } from './components/PipelineTracker';
import { ValidationCard } from './components/ValidationCard';
import { SQLCard } from './components/SQLCard';
import { ResultsCard } from './components/ResultsCard';
import { SchemaExplorer } from './components/SchemaExplorer';
import { QueryHistory as QueryHistoryPanel } from './components/QueryHistory';
import { postQuery, getSchema, getHistory, deleteHistoryItem, clearHistory, getHealth } from './api';
import type { QueryResponse, TableMetadata, HistoryItem, HealthInfo } from './types';
import './index.css';

const EXAMPLES = [
  'Show me the top 5 products by sales in January',
  'Which 5 customers spent the most in January?',
  'Total revenue by category',
  'Monthly revenue trend for 2026',
  'How many orders were cancelled?',
  'Delete all customers',
];

export default function App() {
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeStep, setActiveStep] = useState<number | null>(null);
  const [currentStepRunning, setCurrentStepRunning] = useState(0);

  const [schema, setSchema] = useState<TableMetadata[]>([]);
  const [schemaLoading, setSchemaLoading] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [health, setHealth] = useState<HealthInfo | null>(null);

  const [sidebarTab, setSidebarTab] = useState<'history' | 'schema'>('history');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Load schema, history, health on mount
  useEffect(() => {
    setSchemaLoading(true);
    getSchema().then(setSchema).catch(console.error).finally(() => setSchemaLoading(false));
    setHistoryLoading(true);
    getHistory().then(setHistory).catch(console.error).finally(() => setHistoryLoading(false));
    getHealth().then(setHealth).catch(console.error);
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const h = await getHistory();
      setHistory(h);
    } catch (e) {
      console.error(e);
    }
  }, []);

  const handleSubmit = useCallback(async (q?: string) => {
    const qText = (q ?? question).trim();
    if (!qText || isLoading) return;
    setQuestion(qText);
    setIsLoading(true);
    setResult(null);
    setError(null);
    setActiveStep(null);
    setCurrentStepRunning(0);

    // Simulate step progress ticks while waiting
    const ticker = setInterval(() => {
      setCurrentStepRunning(prev => Math.min(prev + 1, 11));
    }, 600);

    try {
      const res = await postQuery(qText);
      setResult(res);
      if (res.steps?.length) setActiveStep(res.steps.length - 1);
      await refreshHistory();
    } catch (e: any) {
      setError(e.message ?? 'An unexpected error occurred. Is the backend running?');
    } finally {
      clearInterval(ticker);
      setCurrentStepRunning(0);
      setIsLoading(false);
    }
  }, [question, isLoading, refreshHistory]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleHistorySelect = useCallback(async (item: HistoryItem) => {
    setQuestion(item.question);
    if (item.final_sql) {
      await handleSubmit(item.question);
    }
  }, [handleSubmit]);

  const handleDeleteHistory = useCallback(async (id: number) => {
    try {
      await deleteHistoryItem(id);
      setHistory(h => h.filter(x => x.id !== id));
    } catch (e) { console.error(e); }
  }, []);

  const handleClearHistory = useCallback(async () => {
    try {
      await clearHistory();
      setHistory([]);
    } catch (e) { console.error(e); }
  }, []);

  return (
    <div className="flex flex-col min-h-screen bg-surface-bg">
      {/* ─── Header ─────────────────────────────────────────────── */}
      <header className="bg-navy-950 border-b border-navy-800 sticky top-0 z-30 shadow-sm">
        <div className="max-w-[1600px] mx-auto px-4 py-2.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-1.5 bg-accent/20 rounded-lg">
              <BrainCircuit size={20} className="text-accent" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white leading-none">
                QUERYMIND <span className="text-accent">AI</span>
              </h1>
              <p className="text-[10px] text-slate-400 leading-none mt-0.5">
                Ask in Natural Language. Let AI Handle the SQL.
              </p>
            </div>
          </div>

          {/* Health status */}
          <div className="flex items-center gap-3">
            {health && (
              <div className="hidden sm:flex items-center gap-3 text-[10px]">
                <span className={`flex items-center gap-1 ${health.database_connected ? 'text-accent' : 'text-red-400'}`}>
                  {health.database_connected ? <CheckCircle2 size={11} /> : <AlertCircle size={11} />}
                  DB
                </span>
                <span className={`flex items-center gap-1 ${health.vector_store_ready ? 'text-accent' : 'text-red-400'}`}>
                  {health.vector_store_ready ? <CheckCircle2 size={11} /> : <AlertCircle size={11} />}
                  Vector
                </span>
                <span className={`flex items-center gap-1 ${health.llm_key_present ? 'text-accent' : 'text-yellow-400'}`}>
                  {health.llm_key_present ? <Wifi size={11} /> : <WifiOff size={11} />}
                  {health.llm_key_present ? health.model : 'Key Missing'}
                </span>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* API key warning */}
      {health && !health.llm_key_present && (
        <div className="bg-yellow-50 border-b border-yellow-200 px-4 py-2 text-xs text-yellow-800 flex items-center gap-2">
          <AlertCircle size={13} className="flex-shrink-0 text-yellow-600" />
          <span>
            <b>Gemini API key not configured.</b> The app is running in fallback (rule-based) mode for SQL generation.
            Add your free key to <code className="bg-yellow-100 px-1 rounded">backend/.env</code> →&nbsp;
            <code className="bg-yellow-100 px-1 rounded">GEMINI_API_KEY=your_key_here</code> then restart the backend.
            Get a free key at <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noreferrer" className="underline text-yellow-700 hover:text-yellow-900">aistudio.google.com</a>.
          </span>
        </div>
      )}

      <div className="flex flex-1 max-w-[1600px] mx-auto w-full gap-4 p-4">
        {/* ─── Left Sidebar ─────────────────────────────────────── */}
        <aside className="hidden lg:flex flex-col w-72 flex-shrink-0 gap-3">
          {/* Sidebar tabs */}
          <div className="flex rounded-lg overflow-hidden border border-surface-border bg-white shadow-soft">
            {(['history', 'schema'] as const).map(tab => (
              <button
                key={tab}
                onClick={() => setSidebarTab(tab)}
                className={`flex-1 py-2 text-xs font-semibold capitalize transition-colors
                  ${sidebarTab === tab ? 'bg-navy-950 text-white' : 'text-slate-500 hover:text-slate-700'}`}
              >
                {tab === 'history' ? '🕒 History' : '🗂️ Schema'}
              </button>
            ))}
          </div>

          <div className="bg-white rounded-xl shadow-soft border border-surface-border flex-1 overflow-y-auto max-h-[calc(100vh-180px)]">
            {sidebarTab === 'history' ? (
              <QueryHistoryPanel
                history={history}
                isLoading={historyLoading}
                onSelect={handleHistorySelect}
                onDelete={handleDeleteHistory}
                onClearAll={handleClearHistory}
              />
            ) : (
              <div className="p-3">
                <SchemaExplorer tables={schema} isLoading={schemaLoading} />
              </div>
            )}
          </div>
        </aside>

        {/* ─── Main Content ─────────────────────────────────────── */}
        <main className="flex-1 min-w-0 flex flex-col gap-4">
          {/* Question Input */}
          <div className="bg-white rounded-xl shadow-soft border border-surface-border p-4">
            {/* Example chips */}
            <div className="flex flex-wrap gap-2 mb-3">
              {EXAMPLES.map(ex => (
                <button
                  key={ex}
                  onClick={() => handleSubmit(ex)}
                  disabled={isLoading}
                  className="px-3 py-1.5 rounded-full text-xs border border-surface-border text-slate-600 hover:border-accent hover:text-accent hover:bg-accent/5 transition-all disabled:opacity-40 truncate max-w-[260px]"
                  title={ex}
                >
                  {ex}
                </button>
              ))}
            </div>

            {/* Text input */}
            <div className="relative">
              <textarea
                ref={textareaRef}
                value={question}
                onChange={e => setQuestion(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question in plain English… e.g. 'Show monthly revenue trend for 2026'"
                rows={3}
                maxLength={500}
                className="w-full px-4 py-3 pr-14 rounded-xl border-2 border-surface-border focus:border-accent focus:outline-none resize-none text-sm text-slate-800 placeholder-slate-400 leading-relaxed transition-colors"
              />
              <button
                onClick={() => handleSubmit()}
                disabled={isLoading || !question.trim()}
                className="absolute right-3 bottom-3 p-2.5 rounded-lg bg-accent hover:bg-accent-hover text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all shadow-sm hover:shadow"
                title="Ask (Enter)"
              >
                {isLoading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
              </button>
              <span className="absolute right-14 bottom-4 text-[10px] text-slate-300">
                {question.length}/500
              </span>
            </div>
          </div>

          {/* Error state (backend unreachable) */}
          {error && !result && (
            <div className="p-4 bg-red-50 rounded-xl border border-red-200 flex items-start gap-2 text-sm">
              <AlertCircle size={16} className="text-red-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-red-700">Error</p>
                <p className="text-red-600 mt-0.5">{error}</p>
                <p className="text-xs text-red-400 mt-1">Make sure the backend is running: <code className="bg-red-100 px-1 rounded">cd querymind-ai/backend && python -m uvicorn main:app --reload</code></p>
              </div>
            </div>
          )}

          {/* Loading shimmer */}
          {isLoading && (
            <div className="bg-white rounded-xl shadow-soft border border-surface-border p-4 animate-pulse space-y-2">
              <div className="h-3 bg-slate-100 rounded w-1/4" />
              <div className="h-3 bg-slate-100 rounded w-3/4" />
              <div className="h-3 bg-slate-100 rounded w-1/2" />
            </div>
          )}

          {/* Pipeline Tracker */}
          {(isLoading || result) && (
            <PipelineTracker
              steps={result?.steps ?? []}
              activeStep={activeStep}
              onStepClick={setActiveStep}
              isLoading={isLoading}
              currentlyRunning={currentStepRunning}
            />
          )}

          {/* Results */}
          {result && (
            <>
              {/* SQL Card */}
              {(result.generated_sql || result.optimized_sql) && (
                <SQLCard
                  generatedSql={result.generated_sql}
                  optimizedSql={result.optimized_sql}
                  optimizationChanges={result.optimization_changes ?? []}
                  queryPlan={result.query_plan}
                />
              )}

              {/* Validation Card */}
              <ValidationCard
                checks={result.validation_checks ?? []}
                status={result.status}
                error={result.error}
              />

              {/* Results Card (only when success) */}
              {result.status === 'success' && result.row_count >= 0 && (
                <ResultsCard result={result} />
              )}

              {/* Failure message (non-block) */}
              {result.status === 'failed' && result.error && (
                <div className="p-4 bg-orange-50 rounded-xl border border-orange-200 flex items-start gap-2 text-sm">
                  <AlertCircle size={16} className="text-orange-500 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold text-orange-700">Could Not Generate a Valid Query</p>
                    <p className="text-orange-600 mt-0.5">{result.explanation || result.error}</p>
                  </div>
                </div>
              )}
            </>
          )}

          {/* Empty state */}
          {!isLoading && !result && !error && (
            <div className="flex-1 flex flex-col items-center justify-center py-20 text-center">
              <div className="p-5 bg-navy-50 rounded-2xl mb-4">
                <BrainCircuit size={40} className="text-navy-900/30" />
              </div>
              <h2 className="text-lg font-semibold text-slate-700 mb-1">Ask your first question</h2>
              <p className="text-sm text-slate-400 max-w-sm">
                Type a plain-English question about the e-commerce data above, or click one of the example chips to try a demo.
              </p>
            </div>
          )}
        </main>
      </div>

      {/* Footer */}
      <footer className="border-t border-surface-border py-3 px-6 text-center text-[10px] text-slate-400">
        QueryMind AI · Built by <span className="font-semibold text-slate-500">The Defaulters</span> (Abhishek Yadav · Arpita Thakur · Anushka Yadav · Anmol Kumar) · Powered by Google Gemini & ChromaDB
      </footer>
    </div>
  );
}
