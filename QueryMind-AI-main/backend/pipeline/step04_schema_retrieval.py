"""Step 4: Schema Retrieval (RAG) using ChromaDB."""
import time
from typing import Dict, Any, Tuple
from vector_store import retrieve_schema


def process_schema_retrieval(question: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Retrieve relevant tables, columns and foreign key join paths from ChromaDB vector index."""
    start_time = time.time()
    try:
        schema_info = retrieve_schema(question)
        duration_ms = round((time.time() - start_time) * 1000, 2)
        tables = schema_info.get("table_names", [])
        joins = schema_info.get("join_conditions", [])
        summary = f"Retrieved tables: {', '.join(tables)} ({len(joins)} FK join paths identified)."
        step_trace = {
            "name": "Step 4: Schema Retrieval (RAG)",
            "status": "success",
            "output_summary": summary,
            "duration_ms": duration_ms,
            "details": {
                "tables_count": len(tables),
                "tables": tables,
                "join_conditions": joins,
                "columns_matched": schema_info.get("retrieved_columns", [])
            }
        }
        return schema_info, step_trace
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 4: Schema Retrieval (RAG)",
            "status": "failed",
            "output_summary": f"Schema retrieval failed: {str(e)}",
            "duration_ms": duration_ms,
            "details": {"error": str(e)}
        }
        return {"tables": [], "table_names": [], "join_conditions": []}, step_trace
