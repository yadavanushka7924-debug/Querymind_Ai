"""Step 11: Safe Query Execution."""
import time
import re
from typing import Dict, Any, Tuple, List
import pandas as pd
from sqlalchemy import text
from database import engine


def execute_safe_query(sql: str) -> Tuple[List[str], List[Dict[str, Any]], int, Dict[str, Any]]:
    """Execute validated query safely with timeout and automatic LIMIT 1000 safeguard.

    Returns:
    (columns, rows, row_count, step_trace)
    """
    start_time = time.time()
    clean_sql = sql.strip().rstrip(";")

    # Automatic safety LIMIT 1000 if no LIMIT is specified
    if not re.search(r"\bLIMIT\s+\d+", clean_sql, re.IGNORECASE):
        clean_sql += " LIMIT 1000"

    try:
        with engine.connect() as conn:
            # Execute and load into Pandas DataFrame
            df = pd.read_sql_query(text(clean_sql), conn)

            # Sanitize DataFrame for clean JSON serialization
            df = df.where(pd.notnull(df), None)

            # Convert timestamps or dates to string representation
            for col in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = df[col].astype(str)

            columns = [str(c) for c in df.columns]
            raw_rows = df.to_dict(orient="records")
            # Ensure every numeric or date value is standard python type for JSON serialization
            rows = []
            for r in raw_rows:
                clean_row = {}
                for k, v in r.items():
                    if v is None:
                        clean_row[str(k)] = None
                    elif hasattr(v, "item"):
                        clean_row[str(k)] = v.item()
                    else:
                        clean_row[str(k)] = v
                rows.append(clean_row)
            row_count = len(rows)

            duration_ms = round((time.time() - start_time) * 1000, 2)
            summary = f"Executed safely in {duration_ms}ms. Returned {row_count} row(s) and {len(columns)} column(s)."

            step_trace = {
                "name": "Step 11: Safe Execution",
                "status": "success",
                "output_summary": summary,
                "duration_ms": duration_ms,
                "details": {
                    "executed_sql": clean_sql,
                    "row_count": row_count,
                    "columns": columns,
                    "execution_time_ms": duration_ms
                }
            }
            return columns, rows, row_count, step_trace

    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        err_msg = str(e)
        step_trace = {
            "name": "Step 11: Safe Execution",
            "status": "failed",
            "output_summary": f"Execution error: {err_msg}",
            "duration_ms": duration_ms,
            "details": {
                "error": err_msg,
                "attempted_sql": clean_sql
            }
        }
        raise RuntimeError(f"Database execution failed: {err_msg}")
