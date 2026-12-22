"""Step 9: Error Detection and Self-Correction."""
import time
from typing import Dict, Any, Tuple, List
from llm_service import regenerate_corrected_sql
from pipeline.step08_sql_validation import validate_sql_query
from database import get_dialect_name


def process_self_correction(
    question: str,
    failed_sql: str,
    error_message: str,
    schema_info: Dict[str, Any],
    is_security_violation: bool,
    max_attempts: int = 3
) -> Tuple[str, bool, List[Dict[str, Any]], Dict[str, Any]]:
    """Attempt self-correction of syntactically or structurally invalid SQL queries up to 3 times.

    CRITICAL SECURITY RULE:
    Security violations (DROP, DELETE, UPDATE, INSERT, ALTER, unauthorized tables) are NEVER
    auto-corrected. They remain permanently blocked.
    """
    start_time = time.time()
    dialect = get_dialect_name()
    attempts_history: List[Dict[str, Any]] = []

    # If it is a security violation, do NOT attempt correction
    if is_security_violation:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 9: Error Detection & Self-Correction",
            "status": "skipped",
            "output_summary": "Security violation detected. Self-correction is blocked by security policy.",
            "duration_ms": duration_ms,
            "details": {
                "reason": "Security violation cannot be bypassed via self-correction.",
                "attempts": []
            }
        }
        return failed_sql, False, attempts_history, step_trace

    current_sql = failed_sql
    current_error = error_message
    success = False

    for attempt_idx in range(1, max_attempts + 1):
        attempt_start = time.time()
        corrected_sql = regenerate_corrected_sql(
            question=question,
            failed_sql=current_sql,
            error_message=current_error,
            schema_info=schema_info,
            dialect=dialect
        )

        is_valid, is_sec, checks, err_reason, _ = validate_sql_query(corrected_sql)
        attempt_duration = round((time.time() - attempt_start) * 1000, 2)

        attempt_record = {
            "attempt": attempt_idx,
            "generated_sql": corrected_sql,
            "is_valid": is_valid,
            "error": err_reason if not is_valid else None,
            "duration_ms": attempt_duration
        }
        attempts_history.append(attempt_record)

        if is_valid:
            current_sql = corrected_sql
            success = True
            break
        else:
            current_sql = corrected_sql
            current_error = err_reason
            if is_sec:
                # Discontinue if LLM generated a forbidden query
                break

    duration_ms = round((time.time() - start_time) * 1000, 2)
    step_trace = {
        "name": "Step 9: Error Detection & Self-Correction",
        "status": "success" if success else "failed",
        "output_summary": (
            f"Self-correction {'succeeded' if success else 'failed'} after {len(attempts_history)} attempt(s)."
        ),
        "duration_ms": duration_ms,
        "details": {
            "attempts_used": len(attempts_history),
            "attempts": attempts_history,
            "final_sql": current_sql
        }
    }
    return current_sql, success, attempts_history, step_trace
