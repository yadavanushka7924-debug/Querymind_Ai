import React from 'react';
import { CheckCircle2, XCircle, AlertTriangle, Minus } from 'lucide-react';
import type { PipelineStep } from '../types';

interface PipelineTrackerProps {
  steps: PipelineStep[];
  activeStep: number | null;
  onStepClick: (index: number) => void;
  isLoading: boolean;
  currentlyRunning: number;
}

const STEP_LABELS = [
  'Input',
  'NLU',
  'Embed',
  'Retrieval',
  'Schema Link',
  'Value Map',
  'SQL Gen',
  'Validate',
  'Correct',
  'Optimize',
  'Execute',
  'Result',
];

const StatusIcon: React.FC<{ status: string; size?: number }> = ({ status, size = 16 }) => {
  if (status === 'success') return <CheckCircle2 size={size} className="text-accent" />;
  if (status === 'failed') return <XCircle size={size} className="text-red-500" />;
  if (status === 'skipped') return <Minus size={size} className="text-slate-400" />;
  return <AlertTriangle size={size} className="text-yellow-500 animate-pulse" />;
};

export const PipelineTracker: React.FC<PipelineTrackerProps> = ({
  steps,
  activeStep,
  onStepClick,
  isLoading,
  currentlyRunning,
}) => {
  return (
    <div className="bg-white rounded-xl shadow-soft border border-surface-border p-4">
      <h2 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
        12-Step Pipeline
      </h2>

      {/* Stepper */}
      <div className="flex items-center gap-0 overflow-x-auto pb-2">
        {STEP_LABELS.map((label, idx) => {
          const step = steps[idx];
          const isActive = activeStep === idx;
          const isRunning = isLoading && currentlyRunning === idx;
          const status: string = step?.status ?? (isRunning ? 'running' : 'pending');

          return (
            <React.Fragment key={idx}>
              <button
                onClick={() => step && onStepClick(idx)}
                disabled={!step}
                className={`flex flex-col items-center min-w-[52px] px-1 py-1 rounded-lg transition-all
                  ${isActive ? 'bg-navy-50 ring-2 ring-navy-900/20' : ''}
                  ${step ? 'cursor-pointer hover:bg-slate-50' : 'cursor-default opacity-40'}
                `}
                title={step?.output_summary ?? label}
              >
                <div className={`w-7 h-7 rounded-full flex items-center justify-center mb-1 transition-all
                  ${status === 'success' ? 'bg-accent/10' : ''}
                  ${status === 'failed' ? 'bg-red-50' : ''}
                  ${status === 'skipped' ? 'bg-slate-100' : ''}
                  ${status === 'running' ? 'bg-yellow-50 ring-2 ring-yellow-400 animate-pulse' : ''}
                  ${status === 'pending' ? 'bg-slate-100' : ''}
                `}>
                  {status === 'pending' ? (
                    <span className="text-xs text-slate-400 font-semibold">{idx + 1}</span>
                  ) : (
                    <StatusIcon status={status} size={14} />
                  )}
                </div>
                <span className="text-[9px] font-medium text-slate-600 text-center leading-tight whitespace-nowrap">
                  {label}
                </span>
                {step?.duration_ms != null && step.duration_ms > 0 && (
                  <span className="text-[8px] text-slate-400 mt-0.5">
                    {step.duration_ms < 1000
                      ? `${step.duration_ms.toFixed(0)}ms`
                      : `${(step.duration_ms / 1000).toFixed(1)}s`}
                  </span>
                )}
              </button>
              {idx < STEP_LABELS.length - 1 && (
                <div className={`h-px w-3 flex-shrink-0 ${
                  idx < steps.length - 1 && steps[idx]?.status === 'success'
                    ? 'bg-accent/40'
                    : 'bg-slate-200'
                }`} />
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* Detail panel for the clicked step */}
      {activeStep !== null && steps[activeStep] && (
        <div className="mt-3 p-3 bg-slate-50 rounded-lg border border-slate-200 text-sm">
          <div className="flex items-start gap-2">
            <StatusIcon status={steps[activeStep].status} size={15} />
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-navy-900 text-xs">{steps[activeStep].name}</p>
              <p className="text-slate-600 text-xs mt-0.5">{steps[activeStep].output_summary}</p>
              {steps[activeStep].details && (
                <details className="mt-1">
                  <summary className="text-xs text-navy-700 cursor-pointer hover:text-navy-900 font-medium">
                    View details
                  </summary>
                  <pre className="mt-1 text-[10px] font-mono text-slate-700 overflow-x-auto max-h-32 p-2 bg-white rounded border border-slate-200">
                    {JSON.stringify(steps[activeStep].details, null, 2)}
                  </pre>
                </details>
              )}
            </div>
            <span className="text-[10px] text-slate-400 whitespace-nowrap">
              {steps[activeStep].duration_ms > 0 ? `${steps[activeStep].duration_ms.toFixed(1)}ms` : '—'}
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
