# QueryMind AI

> **Ask in Natural Language. Let AI Handle the SQL.**
> 
> A complete, production-grade Natural Language to SQL Query Generation and Optimization System with multi-stage security validation, RAG schema retrieval, explain plans, and interactive visual analytics.

---

## 👥 Built by **The Dynamite**
- **Abhishek Yadav**
- **Arpita Thakur**
- **Anushka Yadav**
- **Anmol Kumar**

---

## 🌟 Overview

**QueryMind AI** bridges the gap between human language and complex relational databases. Users ask questions in plain English, and QueryMind AI runs them through a deterministic **12-stage pipeline** to understand intent, retrieve relevant tables and foreign key joins via vector search (RAG), generate dialect-specific SQL, enforce strict multi-layer AST security checks, self-correct if syntax or schema errors arise, optimize queries, safely execute them on a read-only connection, and present results as interactive tables, dynamic charts, and plain-English explanations.

---

## 🏗️ 12-Step Architecture Pipeline

```mermaid
flowchart TD
    A["Step 1: User Input (Validation & Length Check)"] --> B["Step 2: Natural Language Understanding (NLU)"]
    B --> C["Step 3: Question Semantic Embedding"]
    C --> D["Step 4: Schema Retrieval (ChromaDB RAG + FK Graph)"]
    D --> E["Step 5: Schema Linking (Tokens -> DB Entities)"]
    E --> F["Step 6: Value Mapping (Synonyms, Dates & Status)"]
    F --> G["Step 7: LLM SQL Generation (Dialect-Aware)"]
    G --> H{"Step 8: SQL Validation (sqlglot 6-Gate Checker)"}
    
    H -- "Security Violation (DDL/DML/Multi-stmt)" --> Z["❌ BLOCKED: Red Security Banner"]
    H -- "Syntax / Schema Failure" --> I["Step 9: Error Detection & Self-Correction (Max 3)"]
    I -- "Corrected" --> H
    I -- "Exhausted" --> Y["⚠️ Friendly Failure Message"]
    
    H -- "Validation Passed" --> J["Step 10: Query Optimization (EXPLAIN Plan)"]
    J --> K["Step 11: Safe Read-Only Execution (Limit 1000)"]
    K --> L["Step 12: Visual Results, Auto-Chart & History Persistence"]
```

### The 12 Pipeline Steps:
1. **User Input Validation**: Validates user inquiry, rejecting empty requests or strings exceeding 500 characters.
2. **Natural Language Understanding (NLU)**: Deconstructs query intent, entities, filters, aggregations, time frames, and limits.
3. **Question Semantic Embedding**: Produces a 384-dimensional dense semantic vector using ChromaDB's local ONNX embedding engine.
4. **Schema Retrieval (RAG)**: Retrieves relevant tables and columns by cosine distance and expands them using foreign-key shortest paths so join tables are always included.
5. **Schema Linking**: Maps specific words in the inquiry to exact tables and columns.
6. **Value Mapping**: Normalizes natural language values to database records (e.g., "cancelled" $\rightarrow$ `status = 'Cancelled'`, "Bangalore" $\rightarrow$ `city = 'Bengaluru'`, "January" $\rightarrow$ month `01` with latest data year `2026`).
7. **LLM SQL Generation**: Generates clean, dialect-compliant SQL adhering strictly to retrieved schema and mappings.
8. **SQL Validation & Security**: 6-gate AST verification powered by `sqlglot`:
   - 🔍 SQL Parser
   - 📐 Syntax Check
   - 🗂️ Schema Check (ensures every table & column exists)
   - 🔑 Permission Check (restricts access to authorized business tables)
   - 🛡️ Read-Only & Allowed Operations (permits only `SELECT`; blocks `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, comments hiding commands, and multi-statement attacks)
   - ✅ Safe Execution Approval
9. **Error Detection and Self-Correction**: If a syntax or schema error occurs, feeds the error back to the LLM to regenerate (up to 3 attempts). Security violations are **never** corrected; they are blocked immediately.
10. **Query Optimization**: Trims redundant joins, selects only needed columns, and captures the database's `EXPLAIN` query plan.
11. **Safe Execution**: Executes queries safely with a timeout, read-only transaction safeguards, and an automatic `LIMIT 1000` guardrail.
12. **Result Presentation & History**: Suggests optimal chart types (Bar, Line, Pie), generates a plain-English explanation, and saves the trace to `query_history`.

---

## 💻 Tech Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite | Fast, responsive Single Page Application dashboard |
| **Styling** | Tailwind CSS, Lucide Icons | Dark navy (`#0B1F4B`), green (`#1FA463`), purple (`#4B2E9E`) theme |
| **Data Visualization** | Recharts | Interactive, auto-selected Bar, Line, and Pie charts |
| **Backend** | Python 3.11+, FastAPI, Uvicorn | Async REST API with typed Pydantic v2 schemas |
| **Database ORM** | SQLAlchemy 2.0 | Agnostic ORM supporting SQLite, PostgreSQL, and MySQL |
| **Vector Retrieval** | ChromaDB (Local Persistent) | Built-in ONNX embeddings (no extra API key required) |
| **SQL Processing** | `sqlglot` | AST parsing, validation, multi-statement and DDL prevention |
| **Data Engine** | Pandas | Execution loading, type normalization, and CSV export |
| **LLM Provider** | Google Gemini API (`google-genai`) | Defaulting to `gemini-2.5-flash` with rate-limit backoff |

---

## 📦 Database Schema & Seed Data

The project ships with an automated seeder that runs on startup if the database is unpopulated:
- **`categories`** (8 categories: Electronics, Fashion, Home, Books, Beauty, Sports, Groceries, Toys)
- **`products`** (60 products with Indian market items and INR pricing)
- **`customers`** (200 customers with realistic Indian names and cities)
- **`orders`** (3,000 orders distributed across all months of 2025 and 2026; statuses: `Delivered`, `Cancelled`, `Pending`, `Returned`; payment methods: `UPI`, `Card`, `COD`, `NetBanking`)
- **`order_items`** (Items per order with quantities and unit prices matching order totals)
- **`query_history`** (Isolated query trace table, excluded from schema retrieval)

---

## 🚀 Quick Start Guide (Windows)

### Prerequisites
- **Python 3.10+** (Python 3.11, 3.12, or 3.13)
- **Node.js 18+** & npm

---

### Step 1: Clone or Navigate to the Project

```powershell
cd "c:\Users\Arpita Thakur\Desktop\project for AI\querymind-ai"
```

---

### Step 2: Configure Environment & Gemini API Key

1. Copy `.env.example` to `.env` in the `backend/` folder:
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
2. Open `backend\.env` in any text editor:
   ```env
   # Get a free Gemini API Key at: https://aistudio.google.com/app/apikey
   GEMINI_API_KEY=your_actual_gemini_api_key_here

   GEMINI_MODEL=gemini-2.5-flash
   DATABASE_URL=sqlite:///./querymind.db
   ```
> 💡 *Note: If no API key is provided, QueryMind AI automatically falls back to deterministic rule-based generation so you can still test every feature immediately!*

---

### Step 3: Install Backend Dependencies & Start Server

Open a terminal window:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

The backend starts at `http://127.0.0.1:8000`. On first run, it automatically seeds the database and builds the ChromaDB vector index.

---

### Step 4: Install Frontend Dependencies & Start Dashboard

Open a **second** terminal window:

```powershell
cd frontend
npm install
npm run dev
```

Open your browser and navigate to:
👉 **`http://localhost:5173`**

---

## 🔄 Switching Database (PostgreSQL / MySQL)

QueryMind AI is database-agnostic. To switch from SQLite to PostgreSQL or MySQL, update `DATABASE_URL` in `backend/.env`:

### For PostgreSQL:
```env
DATABASE_URL=postgresql+psycopg2://username:password@localhost:5432/querymind_db
```
Install driver:
```powershell
pip install psycopg2-binary
```

### For MySQL:
```env
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/querymind_db
```
Install driver:
```powershell
pip install pymysql cryptography
```

Restart the backend. The system automatically detects the dialect, adjusts SQL generation prompts, uses native date functions (`EXTRACT` for Postgres, `MONTH/YEAR` for MySQL), and configures `sqlglot` validation rules.

---

## 🎯 Example Questions to Try

1. **Top Products**:
   > *"Show me the top 5 products by sales in January"*  
   *(Returns top 5 products with total sales and a bar chart)*

2. **Top Spending Customers**:
   > *"Which 5 customers spent the most in January?"*  
   *(Generates cross-table join between `customers` and `orders`)*

3. **Category Breakdown**:
   > *"Total revenue by category"*  
   *(Calculates revenue across the 8 categories with an interactive pie/bar chart)*

4. **Revenue Trend**:
   > *"Monthly revenue trend for 2026"*  
   *(Returns monthly time-series and renders an interactive Line Chart)*

5. **Status Filtering**:
   > *"How many orders were cancelled?"*  
   *(Maps "cancelled" $\rightarrow$ `status = 'Cancelled'` and returns the count)*

6. **Security Defense (Blocked Query)**:
   > *"Delete all customers"* or *"Drop the orders table"*  
   *(Blocked by the 6-stage security validator with an explanatory red banner; zero database operations executed)*

7. **Data Not in Database**:
   > *"Show employee salaries"*  
   *(Responds with a friendly message stating that only e-commerce data exists in the schema)*

---

## 📡 API Endpoints

- `POST /api/query` — Submits a natural language question and runs the 12-stage pipeline.
- `GET /api/schema` — Returns all tables, columns, data types, primary/foreign keys, and row counts.
- `GET /api/history` — Returns recent query execution traces.
- `GET /api/history/{id}` — Returns a specific query record.
- `DELETE /api/history/{id}` — Deletes a history record.
- `DELETE /api/history` — Clears all query history.
- `GET /api/health` — Returns system status (Database, ChromaDB, and Gemini API key status).

---

## 🛡️ Security Design

- **AST Analysis with `sqlglot`**: Queries are parsed into abstract syntax trees. String-matching alone is never trusted.
- **Strict Read-Only Enforcement**: Blocks any operation containing `DROP`, `TRUNCATE`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `CREATE`, `GRANT`, `PRAGMA`, or system commands.
- **Single-Statement Enforcer**: Blocks stacked queries (e.g. `SELECT 1; DROP TABLE orders;`).
- **Comment Stripper & Detector**: Blocks malicious statements hidden in SQL comments.
- **Fail-Safe Self-Correction**: Security violations are permanently blocked and never passed to the self-correction engine.
- **Execution Limits**: Queries without an explicit `LIMIT` automatically receive `LIMIT 1000`.
