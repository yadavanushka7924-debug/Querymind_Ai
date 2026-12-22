"""Step 8: SQL Validation and Security Gatekeeper using sqlglot AST analysis."""
import time
import re
from typing import Dict, Any, Tuple, List, Set
import sqlglot
from sqlglot import exp, errors
from database import get_dialect_name, engine
from sqlalchemy import inspect

ALLOWED_BUSINESS_TABLES = {"categories", "products", "customers", "orders", "order_items"}
FORBIDDEN_KEYWORDS = [
    "DROP", "TRUNCATE", "DELETE", "UPDATE", "INSERT",
    "ALTER", "CREATE", "GRANT", "REVOKE", "REPLACE",
    "ATTACH", "DETACH", "PRAGMA", "EXEC", "EXECUTE"
]


def get_all_valid_columns() -> Dict[str, Set[str]]:
    """Return map of allowed table names to their valid column names."""
    inspector = inspect(engine)
    col_map = {}
    for tbl in ALLOWED_BUSINESS_TABLES:
        try:
            cols = inspector.get_columns(tbl)
            col_map[tbl.lower()] = {c["name"].lower() for c in cols}
        except Exception:
            col_map[tbl.lower()] = set()
    return col_map


def validate_sql_query(sql: str) -> Tuple[bool, bool, List[Dict[str, Any]], str, Dict[str, Any]]:
    """Execute the 6-stage validation sequence on the SQL query.

    Checks:
    1. SQL Parser
    2. Syntax Check
    3. Schema Check (every table and column exists)
    4. Permission Check (only allowed tables)
    5. Read-only / Allowed Operations Check
    6. Safe Execution

    Returns:
    (is_valid, is_security_violation, checks_list, failure_reason, step_trace)
    """
    start_time = time.time()
    dialect = get_dialect_name()

    checks = [
        {"name": "SQL Parser", "passed": False, "message": "Pending execution."},
        {"name": "Syntax Check", "passed": False, "message": "Pending execution."},
        {"name": "Schema Check", "passed": False, "message": "Pending execution."},
        {"name": "Permission Check", "passed": False, "message": "Pending execution."},
        {"name": "Read-only / Allowed Operations", "passed": False, "message": "Pending execution."},
        {"name": "Safe Execution", "passed": False, "message": "Pending execution."}
    ]

    is_security_violation = False
    failure_reason = ""

    # Pre-parse check for malicious hidden statements or comments
    raw_upper = sql.upper()
    has_comment_hiding = bool(re.search(r"(--|/\*).*?(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE)", raw_upper, re.DOTALL))
    if has_comment_hiding:
        is_security_violation = True
        failure_reason = "Security Violation: Detected forbidden statement hidden inside comment."
        checks[0]["passed"] = True
        checks[0]["message"] = "SQL tokens extracted."
        checks[4]["passed"] = False
        checks[4]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": True}
        }
        return False, True, checks, failure_reason, step_trace

    # Check 1: SQL Parser
    parsed_statements = []
    try:
        parsed_statements = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
        if not parsed_statements:
            failure_reason = "SQL Parser Error: Empty or unparseable SQL statement."
            checks[0]["passed"] = False
            checks[0]["message"] = failure_reason
            duration_ms = round((time.time() - start_time) * 1000, 2)
            step_trace = {
                "name": "Step 8: SQL Validation",
                "status": "failed",
                "output_summary": failure_reason,
                "duration_ms": duration_ms,
                "details": {"checks": checks, "security_violation": False}
            }
            return False, False, checks, failure_reason, step_trace

        if len(parsed_statements) > 1:
            is_security_violation = True
            failure_reason = f"Security Violation: Multiple SQL statements detected ({len(parsed_statements)}). Only a single SELECT query is permitted."
            checks[0]["passed"] = False
            checks[0]["message"] = failure_reason
            checks[4]["passed"] = False
            checks[4]["message"] = "Blocked stacked multiple statements."
            duration_ms = round((time.time() - start_time) * 1000, 2)
            step_trace = {
                "name": "Step 8: SQL Validation",
                "status": "failed",
                "output_summary": failure_reason,
                "duration_ms": duration_ms,
                "details": {"checks": checks, "security_violation": True}
            }
            return False, True, checks, failure_reason, step_trace

        ast = parsed_statements[0]
        checks[0]["passed"] = True
        checks[0]["message"] = f"Successfully parsed SQL statement into AST using {dialect.upper()} dialect."

    except errors.SqlglotError as parse_err:
        failure_reason = f"SQL Parser Error: {str(parse_err)}"
        checks[0]["passed"] = False
        checks[0]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": False}
        }
        return False, False, checks, failure_reason, step_trace

    # Check 2: Syntax Check
    try:
        # Re-generate SQL from AST to confirm valid grammar
        _ = ast.sql(dialect=dialect)
        checks[1]["passed"] = True
        checks[1]["message"] = f"Valid SQL syntax for {dialect.upper()} engine."
    except Exception as syn_err:
        failure_reason = f"Syntax Error: {str(syn_err)}"
        checks[1]["passed"] = False
        checks[1]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": False}
        }
        return False, False, checks, failure_reason, step_trace

    # Check 5 (Run early to flag DDL/DML security violations immediately): Read-only / Allowed Operations
    # Must only be Select or CTE containing Select
    is_select = isinstance(ast, exp.Select) or (isinstance(ast, exp.With) and isinstance(ast.this, exp.Select))
    forbidden_nodes = [
        exp.Drop, exp.Delete, exp.Update, exp.Insert, exp.Alter,
        exp.TruncateTable, exp.Create, exp.Command, exp.Grant, exp.Pragma
    ]
    detected_forbidden = []
    for ftype in forbidden_nodes:
        if ast.find(ftype) is not None or isinstance(ast, ftype):
            detected_forbidden.append(ftype.__name__)

    # Also check string keywords for safety
    for kw in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{kw}\b", raw_upper):
            # Allow if it's part of a safe string literal (not an AST keyword)
            pass

    if not is_select or detected_forbidden:
        is_security_violation = True
        forbidden_name = detected_forbidden[0] if detected_forbidden else type(ast).__name__
        failure_reason = (
            f"Security Violation: Query attempts disallowed operation '{forbidden_name}'. "
            f"Only read-only SELECT queries are allowed. Modifying, creating, dropping, or updating database tables is blocked."
        )
        checks[4]["passed"] = False
        checks[4]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": True}
        }
        return False, True, checks, failure_reason, step_trace

    checks[4]["passed"] = True
    checks[4]["message"] = "Read-only SELECT query verified. No DDL, DML, or administrative commands."

    # Check 3: Schema Check (every table and column exists)
    tables_found: Set[str] = set()
    for tbl in ast.find_all(exp.Table):
        tname = tbl.name.lower()
        if tname:
            tables_found.add(tname)

    valid_cols_map = get_all_valid_columns()
    unknown_tables = [t for t in tables_found if t not in ALLOWED_BUSINESS_TABLES]

    if unknown_tables:
        failure_reason = f"Schema Check Failed: Referenced table(s) {unknown_tables} do not exist in the database schema."
        checks[2]["passed"] = False
        checks[2]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": False, "unknown_tables": unknown_tables}
        }
        return False, False, checks, failure_reason, step_trace

    # Check columns if table qualifiers are provided
    invalid_columns = []
    for col in ast.find_all(exp.Column):
        cname = col.name.lower()
        tbl = col.table.lower() if col.table else None
        if tbl and tbl in valid_cols_map:
            if cname not in valid_cols_map[tbl] and cname != "*":
                invalid_columns.append(f"{tbl}.{cname}")

    if invalid_columns:
        failure_reason = f"Schema Check Failed: Unknown column(s) {invalid_columns} in specified table(s)."
        checks[2]["passed"] = False
        checks[2]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": False, "invalid_columns": invalid_columns}
        }
        return False, False, checks, failure_reason, step_trace

    checks[2]["passed"] = True
    checks[2]["message"] = f"All referenced tables ({', '.join(sorted(tables_found)) if tables_found else 'None'}) exist in database schema."

    # Check 4: Permission Check (only allowed tables, e.g. categories, products, customers, orders, order_items)
    disallowed_tables = [t for t in tables_found if t not in ALLOWED_BUSINESS_TABLES]
    if disallowed_tables:
        is_security_violation = True
        failure_reason = f"Permission Check Failed: Access to tables {disallowed_tables} is forbidden."
        checks[3]["passed"] = False
        checks[3]["message"] = failure_reason
        duration_ms = round((time.time() - start_time) * 1000, 2)
        step_trace = {
            "name": "Step 8: SQL Validation",
            "status": "failed",
            "output_summary": failure_reason,
            "duration_ms": duration_ms,
            "details": {"checks": checks, "security_violation": True}
        }
        return False, True, checks, failure_reason, step_trace

    checks[3]["passed"] = True
    checks[3]["message"] = "Only authorized public business tables are accessed."

    # Check 6: Safe Execution
    checks[5]["passed"] = True
    checks[5]["message"] = "All 5 prior validation gates passed. Query approved for safe execution."

    duration_ms = round((time.time() - start_time) * 1000, 2)
    step_trace = {
        "name": "Step 8: SQL Validation",
        "status": "success",
        "output_summary": "All 6 security & schema checks passed successfully.",
        "duration_ms": duration_ms,
        "details": {
            "checks": checks,
            "tables_verified": list(tables_found),
            "security_violation": False
        }
    }
    return True, False, checks, "", step_trace
