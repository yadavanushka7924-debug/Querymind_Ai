"""Pipeline Orchestrator coordinating the 12 steps of QueryMind AI."""
import time
import re
from typing import Dict, Any, List

from pipeline.step01_user_input import process_user_input
from pipeline.step02_nlu import process_nlu
from pipeline.step03_embedding import process_embedding
from pipeline.step04_schema_retrieval import process_schema_retrieval
from pipeline.step05_schema_linking import process_schema_linking
from pipeline.step06_value_mapping import process_value_mapping
from pipeline.step07_sql_generation import process_sql_generation
from pipeline.step08_sql_validation import validate_sql_query
from pipeline.step09_self_correction import process_self_correction
from pipeline.step10_optimization import process_query_optimization
from pipeline.step11_execution import execute_safe_query
from pipeline.step12_result import process_result_and_history

UNSUPPORTED_KEYWORDS = [
    "employee", "salary", "salaries", "payroll", "staff", "worker", "hr", "bonus",
    "weather", "temperature", "forecast", "flight", "airline", "crypto", "doctor",
    "hospital", "patient", "disease", "school", "teacher", "student", "dividend",
    "stock price", "stock market", "shares"
]


def check_unsupported_domain(question: str) -> bool:
    """Check if the question specifically asks for business domains not present in the database."""
    q_lower = question.lower()
    return any(re.search(rf"\b{re.escape(kw)}\b", q_lower) for kw in UNSUPPORTED_KEYWORDS)


def run_pipeline(question: str) -> Dict[str, Any]:
    """Execute the full 12-step QueryMind AI pipeline for a given user question."""
    pipeline_start = time.time()
    steps_trace: List[Dict[str, Any]] = []

    # Step 1: User Input Validation
    input_data, step1_trace = process_user_input(question)
    steps_trace.append(step1_trace)
    if "error" in input_data:
        total_time = round((time.time() - pipeline_start) * 1000, 2)
        _, step12_trace = process_result_and_history(
            question=question or "(empty)",
            final_sql=None,
            status="failed",
            columns=[],
            rows=[],
            row_count=0,
            chart_type="none",
            explanation=input_data["error"],
            total_pipeline_time_ms=total_time,
            error=input_data["error"]
        )
        steps_trace.append(step12_trace)
        return {
            "question": question,
            "status": "failed",
            "error": input_data["error"],
            "steps": steps_trace,
            "execution_time_ms": total_time,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "chart": "none",
            "explanation": input_data["error"],
            "validation_checks": [],
            "generated_sql": "",
            "optimized_sql": "",
            "optimization_changes": [],
            "query_plan": "",
            "attempts": 0
        }

    clean_question = input_data["question"]

    # Step 2: Natural Language Understanding
    nlu_data, step2_trace = process_nlu(clean_question)
    steps_trace.append(step2_trace)

    # Step 3: Question Semantic Vector Embedding
    _, step3_trace = process_embedding(clean_question)
    steps_trace.append(step3_trace)

    # Step 4: Schema Retrieval (RAG)
    schema_info, step4_trace = process_schema_retrieval(clean_question)
    steps_trace.append(step4_trace)

    # Step 5: Schema Linking
    schema_links, step5_trace = process_schema_linking(clean_question, schema_info)
    steps_trace.append(step5_trace)

    # Step 6: Value Mapping
    value_mappings, step6_trace = process_value_mapping(clean_question)
    steps_trace.append(step6_trace)

    # Check for completely unsupported data inquiries (e.g. employee salaries)
    if check_unsupported_domain(clean_question) and len(schema_links) == 0:
        friendly_msg = (
            f"No matching database tables or columns found for '{clean_question}'. "
            f"The database only contains e-commerce data: categories, products, customers, orders, and order_items."
        )
        total_time = round((time.time() - pipeline_start) * 1000, 2)
        steps_trace.append({
            "name": "Step 7: LLM SQL Generation",
            "status": "failed",
            "output_summary": "Skipped SQL generation: Domain not present in database schema.",
            "duration_ms": 0.0,
            "details": {"unsupported_domain": True}
        })
        steps_trace.append({
            "name": "Step 8: SQL Validation",
            "status": "skipped",
            "output_summary": "Skipped due to missing schema entities.",
            "duration_ms": 0.0,
            "details": {}
        })
        steps_trace.append({
            "name": "Step 9: Error Detection & Self-Correction",
            "status": "skipped",
            "output_summary": "Skipped.",
            "duration_ms": 0.0,
            "details": {}
        })
        steps_trace.append({
            "name": "Step 10: Query Optimization",
            "status": "skipped",
            "output_summary": "Skipped.",
            "duration_ms": 0.0,
            "details": {}
        })
        steps_trace.append({
            "name": "Step 11: Safe Execution",
            "status": "skipped",
            "output_summary": "Skipped.",
            "duration_ms": 0.0,
            "details": {}
        })
        _, step12_trace = process_result_and_history(
            question=clean_question,
            final_sql=None,
            status="failed",
            columns=[],
            rows=[],
            row_count=0,
            chart_type="none",
            explanation=friendly_msg,
            total_pipeline_time_ms=total_time,
            error=friendly_msg
        )
        steps_trace.append(step12_trace)

        return {
            "question": clean_question,
            "status": "failed",
            "error": friendly_msg,
            "steps": steps_trace,
            "execution_time_ms": total_time,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "chart": "none",
            "explanation": friendly_msg,
            "validation_checks": [],
            "generated_sql": "",
            "optimized_sql": "",
            "optimization_changes": [],
            "query_plan": "",
            "attempts": 0,
            "nlu": nlu_data,
            "retrieved_schema": schema_info.get("table_names", []),
            "schema_links": schema_links,
            "value_mappings": value_mappings
        }

    # Step 7: LLM SQL Generation
    generated_sql, step7_trace = process_sql_generation(
        question=clean_question,
        nlu_data=nlu_data,
        schema_info=schema_info,
        schema_links=schema_links,
        value_mappings=value_mappings
    )
    steps_trace.append(step7_trace)

    # Step 8: SQL Validation
    is_valid, is_sec_violation, validation_checks, val_error, step8_trace = validate_sql_query(generated_sql)
    steps_trace.append(step8_trace)

    attempts_count = 1
    final_sql = generated_sql

    # Handle Security Violation: IMMEDIATELY BLOCK
    if is_sec_violation:
        steps_trace.append({
            "name": "Step 9: Error Detection & Self-Correction",
            "status": "skipped",
            "output_summary": "Skipped: Security violations are never self-corrected.",
            "duration_ms": 0.0,
            "details": {"reason": "Security violation policy"}
        })
        steps_trace.append({
            "name": "Step 10: Query Optimization",
            "status": "skipped",
            "output_summary": "Skipped due to security block.",
            "duration_ms": 0.0,
            "details": {}
        })
        steps_trace.append({
            "name": "Step 11: Safe Execution",
            "status": "skipped",
            "output_summary": "Blocked by security gatekeeper.",
            "duration_ms": 0.0,
            "details": {}
        })

        total_time = round((time.time() - pipeline_start) * 1000, 2)
        _, step12_trace = process_result_and_history(
            question=clean_question,
            final_sql=generated_sql,
            status="blocked",
            columns=[],
            rows=[],
            row_count=0,
            chart_type="none",
            explanation=val_error,
            total_pipeline_time_ms=total_time,
            error=val_error
        )
        steps_trace.append(step12_trace)

        return {
            "question": clean_question,
            "status": "blocked",
            "error": val_error,
            "steps": steps_trace,
            "execution_time_ms": total_time,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "chart": "none",
            "explanation": f"Security Alert: {val_error}",
            "validation_checks": validation_checks,
            "generated_sql": generated_sql,
            "optimized_sql": "",
            "optimization_changes": [],
            "query_plan": "",
            "attempts": 1,
            "nlu": nlu_data,
            "retrieved_schema": schema_info.get("table_names", []),
            "schema_links": schema_links,
            "value_mappings": value_mappings
        }

    # Step 9: Error Detection & Self-Correction (if validation failed but not a security violation)
    if not is_valid:
        corrected_sql, correction_ok, attempts_hist, step9_trace = process_self_correction(
            question=clean_question,
            failed_sql=generated_sql,
            error_message=val_error,
            schema_info=schema_info,
            is_security_violation=False,
            max_attempts=3
        )
        steps_trace.append(step9_trace)
        attempts_count += len(attempts_hist)

        if correction_ok:
            final_sql = corrected_sql
            _, _, validation_checks, _, _ = validate_sql_query(final_sql)
        else:
            steps_trace.append({
                "name": "Step 10: Query Optimization",
                "status": "skipped",
                "output_summary": "Skipped due to unresolvable SQL validation error.",
                "duration_ms": 0.0,
                "details": {}
            })
            steps_trace.append({
                "name": "Step 11: Safe Execution",
                "status": "skipped",
                "output_summary": "Execution skipped.",
                "duration_ms": 0.0,
                "details": {}
            })

            friendly_error = (
                f"Unable to generate a valid database query for '{clean_question}'. "
                f"The available database tables are: {', '.join(schema_info.get('table_names', []))}."
            )
            total_time = round((time.time() - pipeline_start) * 1000, 2)
            _, step12_trace = process_result_and_history(
                question=clean_question,
                final_sql=final_sql,
                status="failed",
                columns=[],
                rows=[],
                row_count=0,
                chart_type="none",
                explanation=friendly_error,
                total_pipeline_time_ms=total_time,
                error=val_error
            )
            steps_trace.append(step12_trace)

            return {
                "question": clean_question,
                "status": "failed",
                "error": friendly_error,
                "steps": steps_trace,
                "execution_time_ms": total_time,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "chart": "none",
                "explanation": friendly_error,
                "validation_checks": validation_checks,
                "generated_sql": generated_sql,
                "optimized_sql": "",
                "optimization_changes": [],
                "query_plan": "",
                "attempts": attempts_count,
                "nlu": nlu_data,
                "retrieved_schema": schema_info.get("table_names", []),
                "schema_links": schema_links,
                "value_mappings": value_mappings
            }
    else:
        steps_trace.append({
            "name": "Step 9: Error Detection & Self-Correction",
            "status": "success",
            "output_summary": "Validation passed on attempt 1. No correction needed.",
            "duration_ms": 0.0,
            "details": {"attempts_used": 0}
        })

    # Step 11: Safe Execution
    try:
        columns, rows, row_count, step11_trace = execute_safe_query(final_sql)
        steps_trace.append(step11_trace)
    except Exception as exec_err:
        corrected_sql, correction_ok, attempts_hist, step9_trace = process_self_correction(
            question=clean_question,
            failed_sql=final_sql,
            error_message=str(exec_err),
            schema_info=schema_info,
            is_security_violation=False,
            max_attempts=2
        )
        steps_trace.append(step9_trace)
        attempts_count += len(attempts_hist)
        if correction_ok:
            final_sql = corrected_sql
            columns, rows, row_count, step11_trace = execute_safe_query(final_sql)
            steps_trace.append(step11_trace)
        else:
            total_time = round((time.time() - pipeline_start) * 1000, 2)
            friendly_err = f"Database execution error: {str(exec_err)}"
            _, step12_trace = process_result_and_history(
                question=clean_question,
                final_sql=final_sql,
                status="failed",
                columns=[],
                rows=[],
                row_count=0,
                chart_type="none",
                explanation=friendly_err,
                total_pipeline_time_ms=total_time,
                error=str(exec_err)
            )
            steps_trace.append(step12_trace)
            return {
                "question": clean_question,
                "status": "failed",
                "error": friendly_err,
                "steps": steps_trace,
                "execution_time_ms": total_time,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "chart": "none",
                "explanation": friendly_err,
                "validation_checks": validation_checks,
                "generated_sql": generated_sql,
                "optimized_sql": final_sql,
                "optimization_changes": [],
                "query_plan": "",
                "attempts": attempts_count
            }

    # Step 10: Query Optimization & Query Plan
    optimized_sql, changes, query_plan, opt_meta, step10_trace = process_query_optimization(
        question=clean_question,
        original_sql=final_sql,
        sample_rows=rows[:5],
        row_count=row_count
    )
    steps_trace.append(step10_trace)

    # Step 12: Result, Chart, Explanation & History Persistence
    total_pipeline_time = round((time.time() - pipeline_start) * 1000, 2)
    result_payload, step12_trace = process_result_and_history(
        question=clean_question,
        final_sql=optimized_sql,
        status="success",
        columns=columns,
        rows=rows,
        row_count=row_count,
        chart_type=opt_meta.get("chart_type", "none"),
        explanation=opt_meta.get("explanation", f"Returned {row_count} rows."),
        total_pipeline_time_ms=total_pipeline_time
    )
    steps_trace.append(step12_trace)

    return {
        "question": clean_question,
        "nlu": nlu_data,
        "retrieved_schema": schema_info.get("table_names", []),
        "schema_links": schema_links,
        "value_mappings": value_mappings,
        "generated_sql": generated_sql,
        "optimized_sql": optimized_sql,
        "optimization_changes": changes,
        "query_plan": query_plan,
        "validation_checks": validation_checks,
        "attempts": attempts_count,
        "columns": columns,
        "rows": rows,
        "row_count": row_count,
        "chart": result_payload["chart"],
        "explanation": result_payload["explanation"],
        "execution_time_ms": total_pipeline_time,
        "steps": steps_trace,
        "status": "success",
        "error": None
    }
