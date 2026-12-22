"""FastAPI Backend Application for QueryMind AI."""
import os
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text

from database import engine, get_db, get_dialect_name, SessionLocal
from models import QueryHistory
from seed import seed_database
from vector_store import index_schema_if_needed, get_all_schema_info, collection
import llm_service
from pipeline.orchestrator import run_pipeline
import chromadb
import tokenizers

print("CHROMADB VERSION:", chromadb.__version__)
print("TOKENIZERS VERSION:", tokenizers.__version__)
print(
    "TOKENIZER HAS enable_truncation:",
    hasattr(tokenizers.Tokenizer, "enable_truncation")
)
# Initialize FastAPI application
app = FastAPI(
    title="QueryMind AI API",
    description="AI-powered Natural Language to SQL Query Generation and Optimization System",
    version="1.0.0"
)

# Enable CORS for local dev and deployed frontend (e.g. Vercel)
raw_origins = os.getenv("CORS_ORIGINS") or os.getenv("FRONTEND_URL") or "*"
allowed_origins = [o.strip().rstrip("/") for o in raw_origins.split(",") if o.strip()]
allow_all = "*" in allowed_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else allowed_origins,
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Ensure database is seeded and ChromaDB schema is indexed on startup."""
    try:
        print("Checking database seeding...")
        seed_database(force=False)
    except Exception as e:
        print(f"Startup warning (seed): {e}")

    try:
        print("Checking ChromaDB schema vector indexing...")
        index_schema_if_needed(force=False)
    except Exception as e:
        print(f"Startup warning (chromadb): {e}")


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str = Field(..., max_length=500, description="Natural language question to query")


class ValidationCheck(BaseModel):
    name: str
    passed: bool
    message: str


class StepTrace(BaseModel):
    name: str
    status: str
    output_summary: str
    duration_ms: float
    details: Optional[Dict[str, Any]] = None


class QueryResponse(BaseModel):
    question: str
    status: str  # success | blocked | failed
    error: Optional[str] = None
    execution_time_ms: float
    columns: List[str] = []
    rows: List[Dict[str, Any]] = []
    row_count: int = 0
    chart: str = "none"
    explanation: str = ""
    validation_checks: List[ValidationCheck] = []
    generated_sql: str = ""
    optimized_sql: str = ""
    optimization_changes: List[str] = []
    query_plan: str = ""
    attempts: int = 1
    nlu: Optional[Dict[str, Any]] = None
    retrieved_schema: Optional[List[str]] = None
    schema_links: Optional[Dict[str, str]] = None
    value_mappings: Optional[Dict[str, Any]] = None
    steps: List[StepTrace] = []


class ColumnMetadata(BaseModel):
    name: str
    type: str
    is_primary: bool
    foreign_key: Optional[str] = None
    description: str = ""


class TableMetadata(BaseModel):
    name: str
    description: str
    row_count: int
    columns: List[ColumnMetadata]


class HealthResponse(BaseModel):
    database_connected: bool
    vector_store_ready: bool
    llm_key_present: bool
    model: str
    dialect: str


class HistoryItemResponse(BaseModel):
    id: int
    question: str
    final_sql: Optional[str] = None
    status: str
    row_count: int
    time_taken_ms: float
    timestamp: str
    chart_type: Optional[str] = None
    explanation: Optional[str] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health", response_model=HealthResponse)
def health_check():
    """Health check: database connection, vector store readiness, and LLM configuration."""
    db_connected = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_connected = True
    except Exception:
        db_connected = False

    vector_ready = False
    try:
        vector_ready = collection.count() > 0
    except Exception:
        vector_ready = False

    llm_present = llm_service.is_llm_ready()

    return HealthResponse(
        database_connected=db_connected,
        vector_store_ready=vector_ready,
        llm_key_present=llm_present,
        model=llm_service.GEMINI_MODEL,
        dialect=get_dialect_name()
    )


def sanitize_for_pydantic(obj: Any) -> Any:
    """Recursively convert numpy types and non-primitive objects to standard Python types."""
    if obj is None:
        return None
    if isinstance(obj, (int, float, str, bool)):
        return obj
    if hasattr(obj, "item"):
        return obj.item()
    if isinstance(obj, dict):
        return {str(k): sanitize_for_pydantic(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_pydantic(x) for x in obj]
    return str(obj)


@app.post("/api/query", response_model=QueryResponse)
def handle_query(req: QueryRequest):
    """Execute the full 12-step pipeline for a natural language question."""
    try:
        raw_result = run_pipeline(req.question)
        result = sanitize_for_pydantic(raw_result)
        return QueryResponse(**result)
    except Exception as e:
        return QueryResponse(
            question=req.question,
            status="failed",
            error=f"Pipeline error: {str(e)}",
            execution_time_ms=0.0,
            columns=[],
            rows=[],
            row_count=0,
            chart="none",
            explanation=f"An unexpected error occurred while processing the request: {str(e)}",
            validation_checks=[],
            generated_sql="",
            optimized_sql="",
            optimization_changes=[],
            query_plan="",
            attempts=1,
            steps=[]
        )


@app.get("/api/schema", response_model=List[TableMetadata])
def get_schema():
    """Retrieve full database schema for the Schema Explorer UI."""
    try:
        return get_all_schema_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to inspect schema: {str(e)}")


@app.get("/api/history", response_model=List[HistoryItemResponse])
def get_history(db: Session = Depends(get_db)):
    """Retrieve all query history records, most recent first."""
    try:
        records = db.query(QueryHistory).order_by(QueryHistory.id.desc()).limit(100).all()
        return [
            HistoryItemResponse(
                id=r.id,
                question=r.question,
                final_sql=r.final_sql,
                status=r.status,
                row_count=r.row_count,
                time_taken_ms=r.time_taken_ms,
                timestamp=r.timestamp.isoformat() if r.timestamp else datetime.utcnow().isoformat(),
                chart_type=r.chart_type,
                explanation=r.explanation,
                error=r.error
            )
            for r in records
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")


@app.get("/api/history/{history_id}", response_model=HistoryItemResponse)
def get_history_item(history_id: int, db: Session = Depends(get_db)):
    """Retrieve a single query history item by ID."""
    item = db.query(QueryHistory).filter(QueryHistory.id == history_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="History record not found.")
    return HistoryItemResponse(
        id=item.id,
        question=item.question,
        final_sql=item.final_sql,
        status=item.status,
        row_count=item.row_count,
        time_taken_ms=item.time_taken_ms,
        timestamp=item.timestamp.isoformat() if item.timestamp else datetime.utcnow().isoformat(),
        chart_type=item.chart_type,
        explanation=item.explanation,
        error=item.error
    )


@app.delete("/api/history/{history_id}")
def delete_history_item(history_id: int, db: Session = Depends(get_db)):
    """Delete a specific query history record."""
    item = db.query(QueryHistory).filter(QueryHistory.id == history_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="History record not found.")
    db.delete(item)
    db.commit()
    return {"message": f"History item {history_id} successfully deleted."}


@app.delete("/api/history")
def clear_all_history(db: Session = Depends(get_db)):
    """Clear all query history records."""
    db.query(QueryHistory).delete()
    db.commit()
    return {"message": "All history records successfully cleared."}
