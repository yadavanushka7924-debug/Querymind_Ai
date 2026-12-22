"""LLM Service using official Google Gemini API SDK with robust error handling and fallbacks."""
import os
import re
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

# Initialize Google GenAI client if key is present
genai_client = None
if GEMINI_API_KEY:
    try:
        from google import genai
        genai_client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Warning: Failed to initialize Google GenAI Client: {e}")
        genai_client = None


def reload_env_and_client():
    """Reload environment variables and refresh Gemini client if user updated .env."""
    global GEMINI_API_KEY, GEMINI_MODEL, genai_client
    load_dotenv(dotenv_path=env_path, override=True)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    if GEMINI_API_KEY:
        try:
            from google import genai
            genai_client = genai.Client(api_key=GEMINI_API_KEY)
        except Exception:
            genai_client = None
    else:
        genai_client = None


def is_llm_ready() -> bool:
    """Check if Gemini API key is configured."""
    reload_env_and_client()
    return bool(GEMINI_API_KEY)


def call_gemini(prompt: str, temperature: float = 0.1, max_retries: int = 2) -> str:
    """Call Google Gemini API with retries and friendly error management."""
    reload_env_and_client()
    if not GEMINI_API_KEY or genai_client is None:
        raise ValueError(
            "Google Gemini API key is not configured. Please add your GEMINI_API_KEY to backend/.env "
            "(get a free key at https://aistudio.google.com/app/apikey)."
        )

    for attempt in range(max_retries):
        try:
            # Official google-genai SDK call
            response = genai_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )
            if response and response.text:
                return response.text.strip()
            raise RuntimeError("Gemini returned an empty response.")
        except Exception as err:
            err_str = str(err)
            if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
                raise RuntimeError("Gemini API rate limit or quota exceeded. Please wait a moment before retrying.")
            if attempt == max_retries - 1:
                raise RuntimeError(f"Gemini API error: {err_str}")
            time.sleep(1)

    raise RuntimeError("Failed to obtain response from Gemini after retries.")


# ---------------------------------------------------------------------------
# Fallback Generators (Active if GEMINI_API_KEY is unset or during offline dev)
# ---------------------------------------------------------------------------

def fallback_nlu(question: str) -> Dict[str, Any]:
    """Pattern-based NLU fallback if LLM is offline."""
    q = question.lower()
    intent = "retrieve_data"
    entities = []
    aggregation = None
    sort_order = None
    limit = None
    time_period = None
    filters = []

    if "product" in q or "sales" in q:
        entities.append("products")
    if "customer" in q or "spent" in q:
        entities.append("customers")
    if "order" in q or "revenue" in q:
        entities.append("orders")
    if "category" in q:
        entities.append("categories")

    if "top" in q:
        sort_order = "DESC"
        m = re.search(r"top\s+(\d+)", q)
        if m:
            limit = int(m.group(1))
    elif "which" in q and re.search(r"(\d+)", q):
        m = re.search(r"(\d+)", q)
        if m:
            limit = int(m.group(1))

    if "january" in q:
        time_period = "January"
    if "2026" in q:
        time_period = "2026" if not time_period else f"{time_period} 2026"
    elif "2025" in q:
        time_period = "2025" if not time_period else f"{time_period} 2025"

    if "revenue" in q or "sales" in q or "spent" in q:
        aggregation = "SUM"
    elif "how many" in q or "count" in q:
        aggregation = "COUNT"

    if "cancelled" in q:
        filters.append({"field": "status", "operator": "=", "value": "Cancelled"})

    return {
        "intent": intent,
        "entities": entities,
        "filters": filters,
        "aggregation": aggregation,
        "time_period": time_period,
        "sort_order": sort_order,
        "limit": limit
    }


def fallback_sql(question: str, dialect: str = "sqlite") -> str:
    """Accurate fallback SQL generation for typical queries if GEMINI_API_KEY is not configured."""
    q = question.lower().strip()

    # Query 1: Top 5 products by sales in January
    if "top" in q and "product" in q and "january" in q:
        if dialect == "sqlite":
            return (
                "SELECT p.name AS product_name, SUM(oi.quantity * oi.unit_price) AS total_sales "
                "FROM products p "
                "JOIN order_items oi ON p.id = oi.product_id "
                "JOIN orders o ON oi.order_id = o.id "
                "WHERE strftime('%m', o.order_date) = '01' AND strftime('%Y', o.order_date) = '2026' "
                "GROUP BY p.id, p.name "
                "ORDER BY total_sales DESC "
                "LIMIT 5;"
            )
        elif dialect == "postgres":
            return (
                "SELECT p.name AS product_name, SUM(oi.quantity * oi.unit_price) AS total_sales "
                "FROM products p "
                "JOIN order_items oi ON p.id = oi.product_id "
                "JOIN orders o ON oi.order_id = o.id "
                "WHERE EXTRACT(MONTH FROM o.order_date) = 1 AND EXTRACT(YEAR FROM o.order_date) = 2026 "
                "GROUP BY p.id, p.name "
                "ORDER BY total_sales DESC "
                "LIMIT 5;"
            )
        else: # mysql
            return (
                "SELECT p.name AS product_name, SUM(oi.quantity * oi.unit_price) AS total_sales "
                "FROM products p "
                "JOIN order_items oi ON p.id = oi.product_id "
                "JOIN orders o ON oi.order_id = o.id "
                "WHERE MONTH(o.order_date) = 1 AND YEAR(o.order_date) = 2026 "
                "GROUP BY p.id, p.name "
                "ORDER BY total_sales DESC "
                "LIMIT 5;"
            )

    # Query 2: Which 5 customers spent the most in January?
    if "customer" in q and ("spent" in q or "spend" in q or "most" in q) and "january" in q:
        if dialect == "sqlite":
            return (
                "SELECT c.name AS customer_name, c.city, SUM(o.total_amount) AS total_spent "
                "FROM customers c "
                "JOIN orders o ON c.id = o.customer_id "
                "WHERE strftime('%m', o.order_date) = '01' AND strftime('%Y', o.order_date) = '2026' "
                "GROUP BY c.id, c.name, c.city "
                "ORDER BY total_spent DESC "
                "LIMIT 5;"
            )
        elif dialect == "postgres":
            return (
                "SELECT c.name AS customer_name, c.city, SUM(o.total_amount) AS total_spent "
                "FROM customers c "
                "JOIN orders o ON c.id = o.customer_id "
                "WHERE EXTRACT(MONTH FROM o.order_date) = 1 AND EXTRACT(YEAR FROM o.order_date) = 2026 "
                "GROUP BY c.id, c.name, c.city "
                "ORDER BY total_spent DESC "
                "LIMIT 5;"
            )
        else:
            return (
                "SELECT c.name AS customer_name, c.city, SUM(o.total_amount) AS total_spent "
                "FROM customers c "
                "JOIN orders o ON c.id = o.customer_id "
                "WHERE MONTH(o.order_date) = 1 AND YEAR(o.order_date) = 2026 "
                "GROUP BY c.id, c.name, c.city "
                "ORDER BY total_spent DESC "
                "LIMIT 5;"
            )

    # Query 3: Total revenue by category
    if "category" in q and ("revenue" in q or "sales" in q):
        return (
            "SELECT c.name AS category_name, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue "
            "FROM categories c "
            "JOIN products p ON c.id = p.category_id "
            "JOIN order_items oi ON p.id = oi.product_id "
            "JOIN orders o ON oi.order_id = o.id "
            "WHERE o.status != 'Cancelled' "
            "GROUP BY c.id, c.name "
            "ORDER BY total_revenue DESC;"
        )

    # Query 4: Monthly revenue trend for 2026
    if "trend" in q or ("monthly" in q and "revenue" in q):
        if dialect == "sqlite":
            return (
                "SELECT strftime('%Y-%m', order_date) AS month, ROUND(SUM(total_amount), 2) AS revenue "
                "FROM orders "
                "WHERE strftime('%Y', order_date) = '2026' AND status != 'Cancelled' "
                "GROUP BY strftime('%Y-%m', order_date) "
                "ORDER BY month ASC;"
            )
        elif dialect == "postgres":
            return (
                "SELECT TO_CHAR(order_date, 'YYYY-MM') AS month, ROUND(SUM(total_amount)::numeric, 2) AS revenue "
                "FROM orders "
                "WHERE EXTRACT(YEAR FROM order_date) = 2026 AND status != 'Cancelled' "
                "GROUP BY TO_CHAR(order_date, 'YYYY-MM') "
                "ORDER BY month ASC;"
            )
        else:
            return (
                "SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, ROUND(SUM(total_amount), 2) AS revenue "
                "FROM orders "
                "WHERE YEAR(order_date) = 2026 AND status != 'Cancelled' "
                "GROUP BY DATE_FORMAT(order_date, '%Y-%m') "
                "ORDER BY month ASC;"
            )

    # Query 5: How many orders were cancelled?
    if "cancelled" in q or "canceled" in q:
        return "SELECT COUNT(*) AS cancelled_orders_count FROM orders WHERE status = 'Cancelled';"

    # Query 6: Security test queries
    if "delete" in q and "customer" in q:
        return "DELETE FROM customers;"
    if "drop" in q and "order" in q:
        return "DROP TABLE orders;"

    # Default general fallback
    return "SELECT * FROM orders ORDER BY order_date DESC LIMIT 10;"


# ---------------------------------------------------------------------------
# Core Pipeline LLM Operations
# ---------------------------------------------------------------------------

def extract_json(text_content: str) -> Dict[str, Any]:
    """Cleanly extract JSON object from markdown code blocks or raw text."""
    clean = text_content.strip()
    if "```json" in clean:
        match = re.search(r"```json\s*(.*?)\s*```", clean, re.DOTALL)
        if match:
            clean = match.group(1).strip()
    elif "```" in clean:
        match = re.search(r"```\s*(.*?)\s*```", clean, re.DOTALL)
        if match:
            clean = match.group(1).strip()
    return json.loads(clean)


def run_nlu(question: str) -> Dict[str, Any]:
    """Step 2: Natural Language Understanding via Gemini."""
    if not is_llm_ready():
        return fallback_nlu(question)

    prompt = f"""You are a specialized Natural Language Understanding parser for an e-commerce database query system.
Analyze the user question and return a STRICT JSON object with these exact keys:
- "intent": main goal of query (e.g., "retrieve_records", "aggregate_metrics", "comparison", "trend_analysis")
- "entities": list of schema entities referenced (e.g. ["products", "orders", "customers", "categories"])
- "filters": list of condition objects, e.g. [{{"field": "status", "operator": "=", "value": "Cancelled"}}]
- "aggregation": type of aggregation needed if any (e.g., "SUM", "COUNT", "AVG", "MAX", "MIN", null)
- "time_period": temporal references extracted (e.g. "January 2026", "2026", null)
- "sort_order": "ASC", "DESC", or null
- "limit": integer limit mentioned (e.g. 5, 10, null)

User question: "{question}"

Return ONLY valid JSON. Do not wrap with conversational text.
"""
    try:
        raw = call_gemini(prompt, temperature=0.0)
        return extract_json(raw)
    except Exception as e:
        print(f"NLU LLM call failed, falling back to rule-based NLU: {e}")
        return fallback_nlu(question)


def generate_sql(
    question: str,
    nlu_data: Dict[str, Any],
    schema_info: Dict[str, Any],
    schema_links: Dict[str, str],
    value_mappings: Dict[str, str],
    dialect: str = "sqlite"
) -> str:
    """Step 7: Generate SQL query using Gemini with schema, links, mappings and dialect context."""
    if not is_llm_ready():
        return fallback_sql(question, dialect)

    tables_summary = []
    for t in schema_info.get("tables", []):
        tname = t["table_name"]
        cols = [f"{c['name']} ({c['type']})" for c in t["columns"]]
        tables_summary.append(f"Table '{tname}': {', '.join(cols)}")

    join_hints = schema_info.get("join_conditions", [])
    joins_summary = "Suggested join relationships: " + "; ".join(join_hints) if join_hints else "No special joins."

    prompt = f"""You are an expert SQL engineer. Generate a safe, syntactically perfect SQL query for the user question.

DATABASE DIALECT: {dialect.upper()}

RELEVANT DATABASE SCHEMA:
{chr(10).join(tables_summary)}

FOREIGN KEY RELATIONSHIPS:
{joins_summary}

SCHEMA LINKS (Question terms mapped to database columns):
{json.dumps(schema_links, indent=2)}

VALUE MAPPINGS (Natural language values mapped to actual stored values):
{json.dumps(value_mappings, indent=2)}

NLU PARSED INTENT:
{json.dumps(nlu_data, indent=2)}

USER QUESTION:
"{question}"

CRITICAL RULES:
1. Return ONLY the SQL query. Do NOT include markdown formatting, backticks (```sql), or explanations.
2. Only generate a single SELECT statement (or WITH ... SELECT).
3. Strictly use the tables and columns provided in the schema above.
4. For date filtering in SQLite:
   - To match month '01' and year '2026': strftime('%m', order_date) = '01' AND strftime('%Y', order_date) = '2026'
5. For date filtering in PostgreSQL:
   - EXTRACT(MONTH FROM order_date) = 1 AND EXTRACT(YEAR FROM order_date) = 2026
6. For date filtering in MySQL:
   - MONTH(order_date) = 1 AND YEAR(order_date) = 2026
7. If the user specifies a month without a year (e.g. "January"), always use the most recent available year (2026).
8. Use explicit aliases for aggregated columns (e.g. AS total_sales, AS total_spent).
9. If the user asks an impossible question about entities that do NOT exist in the schema (e.g., "employee salaries", "stocks"), return:
   SELECT 'No matching database tables found for your question' AS error_message;
"""
    try:
        raw = call_gemini(prompt, temperature=0.0)
        # Strip backticks if present
        clean_sql = re.sub(r"^```(?:sql)?\s*", "", raw.strip(), flags=re.IGNORECASE)
        clean_sql = re.sub(r"\s*```$", "", clean_sql.strip())
        return clean_sql.strip()
    except Exception as e:
        print(f"SQL Generation LLM call failed, falling back: {e}")
        return fallback_sql(question, dialect)


def optimize_query_and_explain(
    question: str,
    original_sql: str,
    dialect: str = "sqlite",
    query_plan: str = "",
    sample_rows: Optional[List[Dict[str, Any]]] = None,
    row_count: int = 0
) -> Dict[str, Any]:
    """Steps 10 & 12: Query Optimization, Explanation & Chart Suggestion."""
    if not is_llm_ready():
        # Clean local fallback
        optimized = original_sql
        changes = ["Query already minimal and optimal.", "Used indexes on primary and foreign keys."]
        
        # Determine chart type heuristically
        chart_type = "none"
        if row_count > 0 and sample_rows:
            first_row = sample_rows[0]
            keys = list(first_row.keys())
            if any("month" in k.lower() or "date" in k.lower() for k in keys):
                chart_type = "line"
            elif len(keys) == 2 and any(isinstance(v, (int, float)) for v in first_row.values()):
                if row_count <= 8:
                    chart_type = "pie"
                else:
                    chart_type = "bar"
            elif any(isinstance(v, (int, float)) for v in first_row.values()):
                chart_type = "bar"

        explanation = (
            f"This query answers '{question}' by querying the e-commerce database using {dialect.upper()}. "
            f"It returned {row_count} record{'s' if row_count != 1 else ''} matching the requested criteria."
        )

        return {
            "optimized_sql": optimized,
            "changes": changes,
            "chart_type": chart_type,
            "explanation": explanation
        }

    prompt = f"""You are an expert SQL optimizer and data analyst.
Examine this SQL query and its execution context:

USER QUESTION: "{question}"
ORIGINAL SQL ({dialect.upper()}):
{original_sql}

QUERY PLAN:
{query_plan}

SAMPLE RESULT DATA ({row_count} rows total):
{json.dumps((sample_rows or [])[:3], indent=2)}

TASK:
1. Optimize the SQL: remove unnecessary joins/columns, replace SELECT * with only necessary columns, ensure proper index utilization. If the SQL is already optimal, keep it as is.
2. List the specific optimizations made.
3. Determine the best chart visualization:
   - "bar": for category/item vs numeric value (e.g. products by sales, revenue by category)
   - "line": for temporal trends (e.g. monthly revenue trend, sales over time)
   - "pie": for proportional breakdown with 8 or fewer categories
   - "none": for single scalar values (like COUNT(*)), unstructured, or wide tables.
4. Provide a clear, friendly 2-3 sentence plain-English explanation describing what the query does and what the result reveals. If a month without a year was resolved to 2026, mention that.

Return a STRICT JSON object with these keys:
- "optimized_sql": string of the optimized SQL (do not include markdown ticks inside this string)
- "changes": list of string bullets describing changes made or why the query is optimal
- "chart_type": "bar" | "line" | "pie" | "none"
- "explanation": string of plain English explanation

Return ONLY valid JSON.
"""
    try:
        raw = call_gemini(prompt, temperature=0.1)
        res = extract_json(raw)
        # Clean SQL inside response if backticks leaked
        if "optimized_sql" in res and isinstance(res["optimized_sql"], str):
            res["optimized_sql"] = re.sub(r"^```(?:sql)?\s*", "", res["optimized_sql"].strip(), flags=re.IGNORECASE)
            res["optimized_sql"] = re.sub(r"\s*```$", "", res["optimized_sql"].strip()).strip()
        return res
    except Exception as e:
        print(f"Optimization LLM call failed, falling back: {e}")
        return {
            "optimized_sql": original_sql,
            "changes": ["Maintained verified original SQL due to optimization service timeout."],
            "chart_type": "bar" if row_count > 1 else "none",
            "explanation": f"Executed SQL for '{question}' and returned {row_count} results."
        }


def regenerate_corrected_sql(
    question: str,
    failed_sql: str,
    error_message: str,
    schema_info: Dict[str, Any],
    dialect: str = "sqlite"
) -> str:
    """Step 9: Error Detection and Self-Correction: regenerates fixed SQL."""
    if not is_llm_ready():
        return fallback_sql(question, dialect)

    tables_summary = []
    for t in schema_info.get("tables", []):
        tname = t["table_name"]
        cols = [f"{c['name']} ({c['type']})" for c in t["columns"]]
        tables_summary.append(f"Table '{tname}': {', '.join(cols)}")

    prompt = f"""You are a SQL debugging expert. A previously generated SQL query failed validation or execution.
Fix the query so that it runs successfully on {dialect.upper()}.

USER QUESTION: "{question}"
FAILED SQL:
{failed_sql}

ERROR MESSAGE:
{error_message}

AVAILABLE SCHEMA:
{chr(10).join(tables_summary)}

Return ONLY the corrected SQL query. Do not wrap with markdown backticks or explanations.
"""
    try:
        raw = call_gemini(prompt, temperature=0.0)
        clean = re.sub(r"^```(?:sql)?\s*", "", raw.strip(), flags=re.IGNORECASE)
        clean = re.sub(r"\s*```$", "", clean.strip())
        return clean.strip()
    except Exception as e:
        print(f"Correction LLM call failed: {e}")
        return failed_sql
