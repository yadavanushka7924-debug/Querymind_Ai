"""Step 3: Question Semantic Vector Embedding."""
import time
from typing import Dict, Any, Tuple, List
from vector_store import get_embedding


def process_embedding(question: str) -> Tuple[List[float], Dict[str, Any]]:
    """Convert question into semantic dense vector embedding."""
    start_time = time.time()
    try:
        raw_embedding = get_embedding(question)
        embedding = [float(x) for x in raw_embedding]
        duration_ms = round((time.time() - start_time) * 1000, 2)
        dim = len(embedding)
        sample = [float(round(float(x), 4)) for x in embedding[:5]]
        step_trace = {
            "name": "Step 3: Question Embedding",
            "status": "success",
            "output_summary": f"Generated {dim}-dim semantic vector. Sample: {sample}...",
            "duration_ms": duration_ms,
            "details": {
                "dimensions": dim,
                "vector_sample": sample,
                "model": "all-MiniLM-L6-v2 (ChromaDB native ONNX)"
            }
        }
        return embedding, step_trace
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 3: Question Embedding",
            "status": "failed",
            "output_summary": f"Embedding generation failed: {str(e)}",
            "duration_ms": duration_ms,
            "details": {"error": str(e)}
        }
        return [], step_trace
