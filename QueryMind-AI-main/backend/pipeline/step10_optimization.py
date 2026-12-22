"""Step 10: Query Optimization and Execution Plan Generation."""
import time
from typing import Dict, Any, Tuple, List
from sqlalchemy import text
from database import engine, get_dialect_name
from pipeline.step08_sql_validation import validate_sql_query
from llm_service import optimize_query_and_explain


def get_query_execution_plan(sql: str) -> str:
    """Fetch database EXPLAIN execution plan."""
    dialect = get_dialect_name()
    # Remove trailing semicolons for wrapping
    clean_sql = sql.strip().rstrip(";")

    explain_cmd = "EXPLAIN QUERY PLAN " if dialect == "sqlite" else "EXPLAIN "
    full_cmd = f"{explain_cmd}{clean_sql}"

    try:
        with engine.connect() as conn:
            rows = conn.execute(text(full_cmd)).fetchall()
            lines = []
            for r in rows:
                if dialect == "sqlite":
                    # (id, parent, notused, detail)
                    detail = r[-1] if len(r) > 3 else str(r)
                    lines.append(f"-- {detail}")
                else:
                    lines.append(" | ".join(str(item) for item in r))
            return "\n".join(lines) if lines else "-- No query plan details available."
    except Exception as e:
        return f"-- EXPLAIN unavailable: {str(e)}"


def process_query_optimization(
    question: str,
    original_sql: str,
    sample_rows: List[Dict[str, Any]] = None,
    row_count: int = 0
) -> Tuple[str, List[str], str, Dict[str, Any], Dict[str, Any]]:
    """Optimize the SQL query, re-validate it, and generate the EXPLAIN query plan.

    Returns:
    (optimized_sql, changes_list, query_plan_text, opt_explain_meta, step_trace)
    """
    start_time = time.time()
    dialect = get_dialect_name()

    # Step A: Get original query plan
    query_plan = get_query_execution_plan(original_sql)

    # Step B: LLM call for optimization and explanation
    opt_result = optimize_query_and_explain(
        question=question,
        original_sql=original_sql,
        dialect=dialect,
        query_plan=query_plan,
        sample_rows=sample_rows or [],
        row_count=row_count
    )

    suggested_sql = opt_result.get("optimized_sql", original_sql)
    changes = opt_result.get("changes", ["No modifications needed."])

    # Step C: Re-validate the optimized SQL
    is_valid, is_sec, _, _, _ = validate_sql_query(suggested_sql)
    final_sql = suggested_sql
    if not is_valid or is_sec:
        # Fallback to original verified SQL
        final_sql = original_sql
        changes.append("Optimized suggestion failed validation gates; safely fell back to original query.")
    else:
        # Refresh query plan if SQL changed
        if final_sql.strip() != original_sql.strip():
            query_plan = get_query_execution_plan(final_sql)

    duration_ms = round((time.time() - start_time) * 1000, 2)
    step_trace = {
        "name": "Step 10: Query Optimization",
        "status": "success",
        "output_summary": f"Optimization complete ({len(changes)} changes noted). Execution plan captured.",
        "duration_ms": duration_ms,
        "details": {
            "original_sql": original_sql,
            "optimized_sql": final_sql,
            "changes": changes,
            "query_plan": query_plan
        }
    }

    return final_sql, changes, query_plan, opt_result, step_trace
