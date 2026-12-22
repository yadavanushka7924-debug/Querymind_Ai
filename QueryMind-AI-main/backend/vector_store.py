"""Vector Store & Schema Retrieval (RAG) module using local persistent ChromaDB."""
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
import chromadb
from chromadb.utils import embedding_functions
from sqlalchemy import inspect, text
from database import engine

# Exclude internal or meta tables from schema retrieval
EXCLUDED_TABLES = {"query_history", "sqlite_sequence"}

is_serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
if is_serverless:
    CHROMA_DIR = Path("/tmp/chroma_db")
else:
    CHROMA_DIR = Path(__file__).resolve().parent / "chroma_db"

os.makedirs(CHROMA_DIR, exist_ok=True)

# Built-in local default embedding function (all-MiniLM-L6-v2 ONNX, zero external API key needed)
default_ef = embedding_functions.DefaultEmbeddingFunction()

# Persistent Chroma Client
client = chromadb.PersistentClient(path=str(CHROMA_DIR))
collection = client.get_or_create_collection(
    name="querymind_schema",
    embedding_function=default_ef,
    metadata={"hnsw:space": "cosine"}
)

TABLE_DESCRIPTIONS = {
    "categories": "Product categories and classifications such as Electronics, Fashion, Home, Books, Beauty, Sports.",
    "products": "Product catalogue with product names, category references, prices in INR, and current stock inventory.",
    "customers": "Customer profiles including full names, email addresses, signup dates, Indian cities, and Indian states.",
    "orders": "Customer purchase orders containing order date (years 2025-2026), status (Delivered, Cancelled, Pending, Returned), payment method (UPI, Card, COD, NetBanking), and total amount in INR.",
    "order_items": "Individual line items for each order, linking orders to products with purchased quantity and unit price in INR.",
}

COLUMN_DESCRIPTIONS = {
    "categories.id": "Unique identifier for product category (Primary Key).",
    "categories.name": "Name of the category (e.g., Electronics, Fashion & Apparel, Groceries & Gourmet).",
    "products.id": "Unique identifier for product (Primary Key).",
    "products.name": "Full name / model of the product.",
    "products.category_id": "Foreign key referencing categories.id.",
    "products.price": "Retail price of the product in INR (Indian Rupees).",
    "products.stock": "Current available inventory units in stock.",
    "customers.id": "Unique identifier for customer (Primary Key).",
    "customers.name": "Full name of the customer (Indian first and last name).",
    "customers.email": "Unique customer email address.",
    "customers.city": "City where the customer resides (e.g. Mumbai, Bengaluru, Delhi, Hyderabad).",
    "customers.state": "State where the customer resides (e.g. Maharashtra, Karnataka, Telangana).",
    "customers.signup_date": "Date the customer registered account.",
    "orders.id": "Unique identifier for purchase order (Primary Key).",
    "orders.customer_id": "Foreign key referencing customers.id who placed the order.",
    "orders.order_date": "Date the order was placed (dates in 2025 and 2026).",
    "orders.status": "Order delivery status: Delivered, Cancelled, Pending, Returned.",
    "orders.payment_method": "Payment method used: UPI, Card, COD, NetBanking.",
    "orders.total_amount": "Total final monetary amount of order in INR (sum of item quantity * unit_price).",
    "order_items.id": "Unique identifier for order item row (Primary Key).",
    "order_items.order_id": "Foreign key referencing orders.id.",
    "order_items.product_id": "Foreign key referencing products.id.",
    "order_items.quantity": "Number of units purchased in this order item.",
    "order_items.unit_price": "Price per unit in INR at the time of order.",
}


class SchemaGraph:
    """Graph of tables and foreign key relationships for join inference."""

    def __init__(self):
        self.adj: Dict[str, Dict[str, Dict[str, str]]] = {}
        self.build_graph()

    def build_graph(self):
        inspector = inspect(engine)
        tables = [t for t in inspector.get_table_names() if t not in EXCLUDED_TABLES]
        for t in tables:
            self.adj.setdefault(t, {})

        for t in tables:
            fks = inspector.get_foreign_keys(t)
            for fk in fks:
                ref_table = fk["referred_table"]
                if ref_table in EXCLUDED_TABLES:
                    continue
                constrained_cols = fk["constrained_columns"]
                referred_cols = fk["referred_columns"]
                if constrained_cols and referred_cols:
                    col = constrained_cols[0]
                    ref_col = referred_cols[0]
                    # Edge t -> ref_table
                    self.adj.setdefault(t, {})[ref_table] = {"from_col": col, "to_col": ref_col}
                    # Edge ref_table -> t
                    self.adj.setdefault(ref_table, {})[t] = {"from_col": ref_col, "to_col": col}

    def find_path(self, start: str, goal: str) -> List[str]:
        """BFS to find the shortest foreign-key path between two tables."""
        if start == goal:
            return [start]
        visited = {start}
        queue = [[start]]
        while queue:
            path = queue.pop(0)
            node = path[-1]
            for neighbor in self.adj.get(node, {}):
                if neighbor not in visited:
                    visited.add(neighbor)
                    new_path = list(path) + [neighbor]
                    if neighbor == goal:
                        return new_path
                    queue.append(new_path)
        return [start, goal]

    def expand_tables_with_fks(self, tables: Set[str]) -> Set[str]:
        """Ensure all tables needed to connect the retrieved tables via FK are included."""
        if len(tables) <= 1:
            return set(tables)

        table_list = list(tables)
        connected: Set[str] = set(tables)
        # Connect each table to the first table
        root = table_list[0]
        for other in table_list[1:]:
            path = self.find_path(root, other)
            connected.update(path)
        return connected

    def get_join_conditions(self, tables: Set[str]) -> List[str]:
        """Return human-readable and SQL join conditions between given tables."""
        joins = []
        seen_pairs = set()
        for t in tables:
            for neighbor, conn in self.adj.get(t, {}).items():
                if neighbor in tables:
                    pair_key = tuple(sorted([t, neighbor]))
                    if pair_key not in seen_pairs:
                        seen_pairs.add(pair_key)
                        joins.append(f"{t}.{conn['from_col']} = {neighbor}.{conn['to_col']}")
        return joins


schema_graph = SchemaGraph()


def index_schema_if_needed(force: bool = False):
    """Index tables and columns into ChromaDB with descriptions and sample values."""
    count = collection.count()
    if count > 0 and not force:
        return

    print("Indexing database schema into ChromaDB...")
    # Clear existing
    if count > 0:
        existing_ids = collection.get()["ids"]
        if existing_ids:
            collection.delete(ids=existing_ids)

    inspector = inspect(engine)
    table_names = [t for t in inspector.get_table_names() if t not in EXCLUDED_TABLES]

    documents = []
    metadatas = []
    ids = []

    with engine.connect() as conn:
        for table in table_names:
            columns = inspector.get_columns(table)
            pk_constraint = inspector.get_pk_constraint(table)
            pks = set(pk_constraint.get("constrained_columns", []))
            fks = inspector.get_foreign_keys(table)
            fk_map = {}
            for fk in fks:
                for c, rc in zip(fk["constrained_columns"], fk["referred_columns"]):
                    fk_map[c] = f"{fk['referred_table']}.{rc}"

            col_names = [c["name"] for c in columns]
            desc = TABLE_DESCRIPTIONS.get(table, f"Table {table} in database.")

            # Table document
            table_doc = f"Table: {table}. Description: {desc}. Columns: {', '.join(col_names)}."
            documents.append(table_doc)
            metadatas.append({"type": "table", "table_name": table, "column_name": ""})
            ids.append(f"table__{table}")

            # Column documents
            for col in columns:
                cname = col["name"]
                ctype = str(col["type"])
                key_type = "Primary Key" if cname in pks else (f"Foreign Key to {fk_map[cname]}" if cname in fk_map else "Attribute")
                cdesc = COLUMN_DESCRIPTIONS.get(f"{table}.{cname}", f"Column {cname} of type {ctype} in table {table}.")

                # Fetch 3-5 sample distinct values
                sample_str = ""
                try:
                    res = conn.execute(text(f'SELECT DISTINCT "{cname}" FROM "{table}" WHERE "{cname}" IS NOT NULL LIMIT 4')).fetchall()
                    sample_vals = [str(r[0]) for r in res if str(r[0]).strip()]
                    if sample_vals:
                        sample_str = f" Sample values: {', '.join(sample_vals[:4])}."
                except Exception:
                    sample_str = ""

                col_doc = f"Column: {table}.{cname}. Type: {ctype}. Role: {key_type}. Description: {cdesc}.{sample_str}"
                documents.append(col_doc)
                metadatas.append({"type": "column", "table_name": table, "column_name": cname})
                ids.append(f"col__{table}__{cname}")

    if documents:
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"Successfully indexed {len(documents)} schema documents into ChromaDB.")


def get_embedding(text_input: str) -> List[float]:
    """Generate semantic embedding for given text using Chroma's default embedding function."""
    embeddings = default_ef([text_input])
    return embeddings[0]


def retrieve_schema(question: str, top_k: int = 8) -> Dict[str, Any]:
    """Retrieve the most relevant tables, columns and join paths for a natural language question."""
    index_schema_if_needed()
    results = collection.query(
        query_texts=[question],
        n_results=min(top_k, max(collection.count(), 1))
    )

    retrieved_tables: Set[str] = set()
    retrieved_columns: List[str] = []

    if results and "metadatas" in results and results["metadatas"]:
        for meta in results["metadatas"][0]:
            tname = meta.get("table_name")
            cname = meta.get("column_name")
            if tname and tname not in EXCLUDED_TABLES:
                retrieved_tables.add(tname)
                if cname:
                    retrieved_columns.append(f"{tname}.{cname}")

    # Fallback if Chroma returned empty
    if not retrieved_tables:
        retrieved_tables = {"orders", "customers", "products"}

    # Foreign key path expansion
    connected_tables = schema_graph.expand_tables_with_fks(retrieved_tables)
    join_conditions = schema_graph.get_join_conditions(connected_tables)

    # Detailed schema summary for prompt
    inspector = inspect(engine)
    tables_detail = []
    for t in sorted(connected_tables):
        cols = inspector.get_columns(t)
        pks = set(inspector.get_pk_constraint(t).get("constrained_columns", []))
        fks = inspector.get_foreign_keys(t)
        fk_map = {}
        for fk in fks:
            for c, rc in zip(fk["constrained_columns"], fk["referred_columns"]):
                fk_map[c] = f"{fk['referred_table']}.{rc}"

        table_cols = []
        for c in cols:
            table_cols.append({
                "name": c["name"],
                "type": str(c["type"]),
                "is_primary": c["name"] in pks,
                "foreign_key": fk_map.get(c["name"]),
                "description": COLUMN_DESCRIPTIONS.get(f"{t}.{c['name']}", "")
            })

        tables_detail.append({
            "table_name": t,
            "description": TABLE_DESCRIPTIONS.get(t, ""),
            "columns": table_cols
        })

    return {
        "tables": tables_detail,
        "table_names": sorted(list(connected_tables)),
        "retrieved_tables": sorted(list(retrieved_tables)),
        "retrieved_columns": retrieved_columns,
        "join_conditions": join_conditions,
    }


def get_all_schema_info() -> List[Dict[str, Any]]:
    """Return complete schema metadata for the Frontend Schema Explorer with row counts."""
    inspector = inspect(engine)
    table_names = [t for t in inspector.get_table_names() if t not in EXCLUDED_TABLES]
    schema_info = []

    with engine.connect() as conn:
        for t in table_names:
            cols = inspector.get_columns(t)
            pks = set(inspector.get_pk_constraint(t).get("constrained_columns", []))
            fks = inspector.get_foreign_keys(t)
            fk_map = {}
            for fk in fks:
                for c, rc in zip(fk["constrained_columns"], fk["referred_columns"]):
                    fk_map[c] = f"{fk['referred_table']}.{rc}"

            # Row count
            row_count = 0
            try:
                res = conn.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar()
                row_count = int(res) if res is not None else 0
            except Exception:
                row_count = 0

            col_list = []
            for c in cols:
                col_list.append({
                    "name": c["name"],
                    "type": str(c["type"]),
                    "is_primary": c["name"] in pks,
                    "foreign_key": fk_map.get(c["name"]),
                    "description": COLUMN_DESCRIPTIONS.get(f"{t}.{c['name']}", "")
                })

            schema_info.append({
                "name": t,
                "description": TABLE_DESCRIPTIONS.get(t, ""),
                "row_count": row_count,
                "columns": col_list
            })

    return schema_info
