"""Step 12: Result Presentation, Chart Selection, Explanation & History Persistence."""
import time
from typing import Dict, Any, Tuple, List, Optional
from database import SessionLocal
from models import QueryHistory


def process_result_and_history(
    question: str,
    final_sql: Optional[str],
    status: str,
    columns: List[str],
    rows: List[Dict[str, Any]],
    row_count: int,
    chart_type: str,
    explanation: str,
    total_pipeline_time_ms: float,
    error: Optional[str] = None
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Assemble final response payload and persist execution record to query_history table."""
    start_time = time.time()

    # Refine chart type if not explicitly set
    suggested_chart = chart_type or "none"
    if suggested_chart == "none" and row_count > 0 and len(columns) >= 2:
        # Check first column and numeric second column
        first_row = rows[0]
        col0 = columns[0].lower()
        col1 = columns[1].lower() if len(columns) > 1 else ""
        val0 = str(first_row.get(columns[0], ""))
        val1 = first_row.get(columns[1]) if len(columns) > 1 else None

        if "month" in col0 or "date" in col0 or (len(val0) == 7 and "-" in val0):
            suggested_chart = "line"
        elif isinstance(val1, (int, float)):
            if row_count <= 6:
                suggested_chart = "pie"
            else:
                suggested_chart = "bar"

    # Persist to QueryHistory table
    history_id = None
    try:
        db = SessionLocal()
        hist = QueryHistory(
            question=question,
            final_sql=final_sql,
            status=status,
            row_count=row_count,
            time_taken_ms=total_pipeline_time_ms,
            chart_type=suggested_chart,
            explanation=explanation,
            error=error
        )
        db.add(hist)
        db.commit()
        db.refresh(hist)
        history_id = hist.id
        db.close()
    except Exception as e:
        print(f"Warning: Failed to persist history: {e}")

    duration_ms = round((time.time() - start_time) * 1000, 2)
    step_trace = {
        "name": "Step 12: Result & History",
        "status": "success",
        "output_summary": f"Result packaged with '{suggested_chart}' chart. Saved to history id={history_id}.",
        "duration_ms": duration_ms,
        "details": {
            "history_id": history_id,
            "chart_type": suggested_chart,
            "explanation": explanation,
            "row_count": row_count
        }
    }

    result_payload = {
        "chart": suggested_chart,
        "explanation": explanation,
        "history_id": history_id
    }
    return result_payload, step_trace
