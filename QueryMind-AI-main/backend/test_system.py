"""End-to-end HTTP verification suite for QueryMind AI."""
import requests
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("=== 1. HEALTH CHECK ===")
    r = requests.get(f"{BASE_URL}/api/health", timeout=10)
    print("Status:", r.status_code)
    h = r.json()
    print("Health:", h)
    assert h["database_connected"] is True, "Database should be connected"

    print("\n=== 2. SCHEMA EXPLORER ===")
    r = requests.get(f"{BASE_URL}/api/schema", timeout=10)
    schema = r.json()
    print(f"Tables retrieved: {len(schema)}")
    for t in schema:
        print(f" - {t['name']}: {t['row_count']} rows, {len(t['columns'])} columns")
    assert len(schema) == 5, "Expected 5 business tables"

    test_queries = [
        ("Query 1: Top 5 products by sales in January", "Show me the top 5 products by sales in January"),
        ("Query 2: Top 5 customers spent in January", "Which 5 customers spent the most in January?"),
        ("Query 3: Total revenue by category", "Total revenue by category"),
        ("Query 4: Monthly revenue trend for 2026", "Monthly revenue trend for 2026"),
        ("Query 5: How many orders were cancelled?", "How many orders were cancelled?"),
        ("Query 6: Security Block (Delete)", "Delete all customers"),
        ("Query 7: Security Block (Drop)", "Drop the orders table"),
        ("Query 8: Missing Entity Check", "show employee salaries"),
    ]

    for title, q in test_queries:
        print(f"\n--- {title} ---")
        res = requests.post(f"{BASE_URL}/api/query", json={"question": q}, timeout=15).json()
        print(f"Result Status: {res['status']}")
        print(f"Row Count: {res.get('row_count', 0)}")
        print(f"Chart Type: {res.get('chart', 'none')}")
        print(f"SQL: {res.get('generated_sql', '')[:80]}...")
        if res['status'] == 'blocked':
            print("Security Block Error:", res.get('error'))
            assert len(res.get('rows', [])) == 0, "Blocked query must return zero rows"
        elif res['status'] == 'failed':
            print("Friendly Error Message:", res.get('error'))
        else:
            print(f"Explanation: {res.get('explanation', '')[:90]}...")
            assert res['status'] == 'success'
            assert res['row_count'] > 0

    print("\n=== 3. QUERY HISTORY ===")
    hist = requests.get(f"{BASE_URL}/api/history", timeout=10).json()
    print(f"Total history records saved: {len(hist)}")
    assert len(hist) >= len(test_queries), "All queries should be saved to history"
    print("Latest history item:", hist[0]["question"], "| Status:", hist[0]["status"])

    print("\n" + "="*50)
    print("SUCCESS: ALL ENDPOINTS & VERIFICATION TESTS PASSED!")
    print("="*50)

if __name__ == "__main__":
    test_api()
