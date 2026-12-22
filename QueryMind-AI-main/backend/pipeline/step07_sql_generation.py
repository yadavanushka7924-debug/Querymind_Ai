"""Step 7: LLM SQL Generation."""
import time
from typing import Dict, Any, Tuple
from llm_service import generate_sql
from database import get_dialect_name


def process_sql_generation(
    question: str,
    nlu_data: Dict[str, Any],
    schema_info: Dict[str, Any],
    schema_links: Dict[str, str],
    value_mappings: Dict[str, Any]
) -> Tuple[str, Dict[str, Any]]:
    """Generate SQL query utilizing the question, NLU, retrieved schema, links, mappings and database dialect."""
    start_time = time.time()
    dialect = get_dialect_name()
    try:
        sql = generate_sql(
            question=question,
            nlu_data=nlu_data,
            schema_info=schema_info,
            schema_links=schema_links,
            value_mappings=value_mappings,
            dialect=dialect
        )
        duration_ms = round((time.time() - start_time) * 1000, 2)
        one_line_sql = " ".join(sql.split())
        summary = f"Generated {dialect.upper()} query ({len(sql)} chars): {one_line_sql[:60]}..."
        step_trace = {
            "name": "Step 7: LLM SQL Generation",
            "status": "success",
            "output_summary": summary,
            "duration_ms": duration_ms,
            "details": {
                "generated_sql": sql,
                "dialect": dialect
            }
        }
        return sql, step_trace
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 7: LLM SQL Generation",
            "status": "failed",
            "output_summary": f"SQL generation failed: {str(e)}",
            "duration_ms": duration_ms,
            "details": {"error": str(e), "dialect": dialect}
        }
        return "", step_trace
