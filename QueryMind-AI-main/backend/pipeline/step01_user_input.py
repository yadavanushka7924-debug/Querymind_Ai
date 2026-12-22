"""Step 1: User Input Validation."""
import time
from typing import Dict, Any, Tuple


def process_user_input(question: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Validate and sanitize user input question.

    Rejects empty questions or inputs exceeding 500 characters.
    """
    start_time = time.time()
    sanitized = question.strip() if question else ""

    if not sanitized:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 1: User Input Validation",
            "status": "failed",
            "output_summary": "Question cannot be empty.",
            "duration_ms": duration_ms,
            "details": {"error": "Empty question provided."}
        }
        return {"error": "Question cannot be empty. Please enter a valid inquiry."}, step_trace

    if len(sanitized) > 500:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 1: User Input Validation",
            "status": "failed",
            "output_summary": f"Question length ({len(sanitized)}) exceeds maximum 500 characters.",
            "duration_ms": duration_ms,
            "details": {"length": len(sanitized), "max_allowed": 500}
        }
        return {"error": f"Question is too long ({len(sanitized)} chars). Limit is 500 characters."}, step_trace

    duration_ms = round((time.time() - start_time) * 1000, 2)
    step_trace = {
        "name": "Step 1: User Input Validation",
        "status": "success",
        "output_summary": f"Accepted question ({len(sanitized)} chars).",
        "duration_ms": duration_ms,
        "details": {"question": sanitized, "length": len(sanitized)}
    }
    return {"question": sanitized}, step_trace
