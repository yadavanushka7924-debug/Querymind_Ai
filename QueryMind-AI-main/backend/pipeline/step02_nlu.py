"""Step 2: Natural Language Understanding (NLU)."""
import time
from typing import Dict, Any, Tuple
from llm_service import run_nlu


def process_nlu(question: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Parse question semantics into structured intent, entities, filters, and aggregations."""
    start_time = time.time()
    try:
        nlu_result = run_nlu(question)
        duration_ms = round((time.time() - start_time) * 1000, 2)
        summary = (
            f"Intent: {nlu_result.get('intent', 'query')} | "
            f"Entities: {', '.join(nlu_result.get('entities', []))} | "
            f"Agg: {nlu_result.get('aggregation') or 'None'}"
        )
        step_trace = {
            "name": "Step 2: Natural Language Understanding",
            "status": "success",
            "output_summary": summary,
            "duration_ms": duration_ms,
            "details": nlu_result
        }
        return nlu_result, step_trace
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 2: Natural Language Understanding",
            "status": "failed",
            "output_summary": f"NLU failed: {str(e)}",
            "duration_ms": duration_ms,
            "details": {"error": str(e)}
        }
        return {"intent": "general_query", "entities": [], "error": str(e)}, step_trace
