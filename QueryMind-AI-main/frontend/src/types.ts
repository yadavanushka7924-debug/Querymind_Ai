export interface ValidationCheck {
  name: string;
  passed: boolean;
  message: string;
}

export interface PipelineStep {
  name: string;
  status: 'success' | 'failed' | 'skipped';
  output_summary: string;
  duration_ms: number;
  details?: Record<string, any>;
}

export interface QueryResponse {
  question: string;
  status: 'success' | 'blocked' | 'failed';
  error?: string | null;
  execution_time_ms: number;
  columns: string[];
  rows: Record<string, any>[];
  row_count: number;
  chart: 'bar' | 'line' | 'pie' | 'none' | string;
  explanation: string;
  validation_checks: ValidationCheck[];
  generated_sql: string;
  optimized_sql: string;
  optimization_changes: string[];
  query_plan: string;
  attempts: number;
  nlu?: Record<string, any>;
  retrieved_schema?: string[];
  schema_links?: Record<string, string>;
  value_mappings?: Record<string, any>;
  steps: PipelineStep[];
}

export interface ColumnMetadata {
  name: string;
  type: string;
  is_primary: boolean;
  foreign_key?: string | null;
  description: string;
}

export interface TableMetadata {
  name: string;
  description: string;
  row_count: number;
  columns: ColumnMetadata[];
}

export interface HistoryItem {
  id: number;
  question: string;
  final_sql?: string | null;
  status: 'success' | 'blocked' | 'failed';
  row_count: number;
  time_taken_ms: number;
  timestamp: string;
  chart_type?: string | null;
  explanation?: string | null;
  error?: string | null;
}

export interface HealthInfo {
  database_connected: boolean;
  vector_store_ready: boolean;
  llm_key_present: boolean;
  model: string;
  dialect: string;
}
